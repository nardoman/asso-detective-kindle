#!/usr/bin/env python3
"""End-to-end test of the case builder (builder/acedetective-builder.html) in
headless Chrome (tools/cdp.py), at 1280x900 with a fresh profile and a
download folder.

Usage: e2e_builder.py [--docs] [--scratch DIR]

Checks, each printed as a PASS/FAIL line:
  static       no <select> in the file or the DOM, every resource URL is
               file:, data: or blob:, no console errors (also re-checked at the end)
  tab memory   open Prove, reload: Prove is still the active tab
  section      a collapsed section stays collapsed after a reload
  build        pack bt built through the UI only (tools/walkthrough_builder.json:
               click, type, upload, drag, expect, shot), with a custom character
               from an uploaded 220x280 colour face on flat green (Rimuovi sfondo,
               Contorno) and an uploaded 600x400 background; Verifica shows 0 problems
  export       Esporta pacchetto downloads acedet-pack-bt-<v>.zip
  verify_pack  the extracted zip passes verify_pack.py --app package/app --langs it,en
  install      package/launch.sh (Git sh, ACEDET_NO_LAUNCH=1) installs it from a USB folder
  play it/en   (t) the game plays tools/walkthrough_bt.json to the end screen with check G
  roundtrip zip   import the exported zip, export again: JSON deep-equal, PNG size and pixels equal
  roundtrip core  import package/app/packs/core files, export: pack and text JSON equal the originals
  roundtrip json  export the builder JSON, import it in a fresh profile: the stored project is equal
With --docs: docs/images/builder/<n>-<tab>.png for the nine tabs and
10-converter.png (the converter with the uploaded portrait). Exits 1 on any FAIL.
"""
import argparse
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from cdp import Chrome, file_url  # noqa: E402
import build  # noqa: E402
import e2e_ui  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ROOT = os.path.dirname(TOOLS)
BUILDER = os.path.join(ROOT, "builder", "acedetective-builder.html")
APP_DIR = os.path.join(ROOT, "package", "app")
CORE = os.path.join(APP_DIR, "packs", "core")
DOCS = os.path.join(ROOT, "docs", "images", "builder")
TABS = ["pack", "chars", "evidence", "locations", "scripts", "trial", "images", "check", "data"]
WRAP_RX = re.compile(r"^ACEDET\.(addPack|addPackText|addArt)\((.*)\);\n$", re.S)
RESOURCES = r"""(function(){var r=performance.getEntriesByType('resource'),o=[],i;
  for(i=0;i<r.length;i++)if(!/^(file|data|blob):/.test(r[i].name))o.push(r[i].name);return o;})()"""


class Fail(Exception):
    pass


def default_scratch():
    return os.environ.get("ACEDET_SCRATCH") or os.path.join(tempfile.gettempdir(), "acedet-e2eb")


def make_images(d):
    """The uploads: a 220x280 colour face on flat green and a 600x400 colour bakery."""
    os.makedirs(d, exist_ok=True)
    face = Image.new("RGB", (220, 280), (40, 170, 60))
    g = ImageDraw.Draw(face)
    g.rectangle([70, 20, 150, 70], fill=(250, 250, 250))                 # chef hat
    g.ellipse([60, 45, 160, 85], fill=(250, 250, 250))
    g.ellipse([55, 80, 165, 230], fill=(235, 190, 150))                  # face
    g.ellipse([52, 78, 168, 120], fill=(80, 45, 20))                     # hair
    g.ellipse([82, 135, 100, 153], fill=(20, 20, 20))                    # eyes
    g.ellipse([120, 135, 138, 153], fill=(20, 20, 20))
    g.ellipse([100, 160, 120, 185], fill=(210, 150, 110))                # nose
    g.arc([85, 175, 135, 210], 20, 160, fill=(170, 30, 30), width=5)     # smile
    g.rectangle([40, 228, 180, 280], fill=(240, 240, 240))               # apron
    bakery = Image.new("RGB", (600, 400), (230, 200, 150))
    g = ImageDraw.Draw(bakery)
    for y in range(0, 400, 40):
        g.line([0, y, 600, y], fill=(200, 160, 110), width=3)            # tiles
    g.rectangle([80, 80, 240, 240], fill=(60, 50, 50))                   # oven
    g.rectangle([100, 140, 220, 220], fill=(230, 110, 30))               # fire
    g.ellipse([120, 120, 200, 160], fill=(190, 130, 60))                 # loaf
    g.rectangle([300, 260, 600, 400], fill=(130, 80, 40))                # counter
    for x in (330, 420, 510):
        g.ellipse([x, 220, x + 70, 265], fill=(200, 140, 70))            # loaves
    g.rectangle([320, 40, 560, 160], fill=(120, 170, 220))               # window
    paths = {"face": os.path.join(d, "face.png"), "bakery": os.path.join(d, "bakery.png")}
    face.save(paths["face"])
    bakery.save(paths["bakery"])
    return paths


class Builder:
    """Drives one builder page."""

    def __init__(self, c, dl, shots, docs, files):
        self.c, self.dl, self.shots, self.docs, self.files = c, dl, shots, docs, files
        self.errs = []

    def ev(self, js):
        return self.c.eval(js)

    def collect(self):
        """Moves console errors and exceptions from the CDP event list into self.errs."""
        keep = []
        for e in self.c.events:
            m, p = e.get("method"), e.get("params", {})
            if m == "Runtime.exceptionThrown":
                d = p.get("exceptionDetails", {})
                self.errs.append("exception: %s" % ((d.get("exception") or {}).get("description") or d.get("text")))
            elif m == "Runtime.consoleAPICalled" and p.get("type") == "error":
                self.errs.append("console.error: %s" % " ".join(str(a.get("value", a.get("description"))) for a in p.get("args", [])))
            elif m == "Log.entryAdded" and p.get("entry", {}).get("level") == "error":
                self.errs.append("log: %s" % p["entry"].get("text"))
            else:
                keep.append(e)
        self.c.events = keep[-200:]
        return self.errs

    def wait(self, js, what, timeout=20):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.ev(js):
                return
            time.sleep(0.05)
        raise Fail("timeout waiting for " + what)

    def open(self):
        self.c.viewport(1280, 900)
        self.c.navigate(file_url(BUILDER))
        self.wait("!!(window.ACEB && document.getElementById('aceb-tab-pack'))", "the builder")

    def reload(self):
        self.collect()
        self.c.reload()
        self.wait("!!(window.ACEB && document.getElementById('aceb-tab-pack'))", "the builder after reload")

    def exists(self, sel):
        return self.ev("!!document.querySelector(%s)" % json.dumps(sel))

    def center(self, sel):
        r = self.ev("""(function(){var e=document.querySelector(%s);if(!e)return null;e.scrollIntoView({block:'center'});
          var r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.left,r.top];})()""" % json.dumps(sel))
        if r is None:
            raise Fail("no element " + sel)
        return r

    def click(self, sel):
        self.wait("!!document.querySelector(%s)" % json.dumps(sel), sel, 10)
        x, y = self.center(sel)[:2]
        self.c.click(x, y)
        time.sleep(0.03)
        self.collect()

    def type(self, sel, text):
        self.wait("!!document.querySelector(%s)" % json.dumps(sel), sel, 10)
        self.ev("""(function(){var e=document.querySelector(%s);e.scrollIntoView({block:'center'});e.focus();e.select();return true;})()"""
                % json.dumps(sel))
        self.c.type_text(text)
        got = self.ev("(function(){var e=document.querySelector(%s);var v=e.value;e.blur();return v;})()" % json.dumps(sel))
        if got != text:
            raise Fail("typed %r into %s, value is %r" % (text, sel, got))
        self.collect()

    def upload(self, sel, key):
        self.wait("!!document.querySelector(%s)" % json.dumps(sel), sel, 10)
        self.c.set_file_input(sel, [self.files[key]])

    def drag(self, sel, x0, y0, x1, y1):
        r = self.center(sel)
        self.c.drag(r[2] + x0 * 4 + 2, r[3] + y0 * 4 + 2, r[2] + x1 * 4 + 2, r[3] + y1 * 4 + 2)
        time.sleep(0.05)

    def expect(self, sel, text=None):
        if text is None:
            self.wait("!!document.querySelector(%s)" % json.dumps(sel), sel)
        else:
            self.wait("(function(){var e=document.querySelector(%s);return !!e&&e.textContent.indexOf(%s)>=0;})()"
                      % (json.dumps(sel), json.dumps(text)), "%s containing %r" % (sel, text))

    def shot(self, name):
        time.sleep(0.2)
        path = os.path.join(self.shots, name + ".png")
        self.c.screenshot(path)
        if self.docs:
            os.makedirs(DOCS, exist_ok=True)
            shutil.copyfile(path, os.path.join(DOCS, name + ".png"))

    def messages(self):
        return self.ev("(function(){var a=document.querySelectorAll('.aceb-msg.aceb-err'),o=[],i;for(i=0;i<a.length;i++)o.push(a[i].textContent);return o;})()")

    def play(self, walk):
        for i, st in enumerate(walk):
            verb, args = st[0], st[1:]
            try:
                if verb == "shot":
                    self.shot("10-" + args[0])
                else:
                    getattr(self, verb)(*args)
            except (Fail, RuntimeError) as e:
                raise Fail("step %d %s: %s (messages %r)" % (i, json.dumps(st, ensure_ascii=False), e, self.messages()))
            if self.errs:
                raise Fail("step %d %s: %s" % (i, json.dumps(st, ensure_ascii=False), "; ".join(self.errs)))

    def download(self, sel, prefix, ext, out):
        """Clicks sel and moves the downloaded <prefix>*<ext> to out."""
        for p in glob.glob(os.path.join(self.dl, "*")):
            os.remove(p)
        self.click(sel)
        deadline = time.time() + 60
        while time.time() < deadline:
            got = [p for p in glob.glob(os.path.join(self.dl, prefix + "*" + ext))]
            if got and not glob.glob(os.path.join(self.dl, "*.crdownload")):
                time.sleep(0.3)
                shutil.move(got[0], out)
                return out
            time.sleep(0.1)
        raise Fail("no download %s*%s (messages %r)" % (prefix, ext, self.messages()))

    def confirm_import(self):
        self.expect("#aceb-impok")
        self.click("#aceb-impok")
        self.expect("#aceb-impok.aceb-armed")
        self.click("#aceb-impok")
        self.wait("!document.getElementById('aceb-impok')", "the import to apply")

    def export_pack(self, out):
        self.click("#aceb-tab-check")
        self.expect("#aceb-problems")
        err = self.ev("document.getElementById('aceb-problems').getAttribute('data-err')")
        if err != "0":
            raise Fail("Verifica shows %s errors: %r" % (err, self.ev(
                "(function(){var a=document.querySelectorAll('.aceb-prob.aceb-err'),o=[],i;for(i=0;i<a.length&&i<8;i++)o.push(a[i].textContent);return o;})()")))
        return self.download("#aceb-export", "acedet-pack-", ".zip", out)


def read_pack_zip(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def wrapper_json(data):
    m = WRAP_RX.match(data.decode("utf-8"))
    if not m:
        raise Fail("not a data wrapper")
    return json.loads(m.group(2))


def pixels(data):
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    px = bytearray(im.tobytes())
    for i in range(0, len(px), 4):
        if px[i + 3] == 0:
            px[i:i + 3] = b"\0\0\0"     # the colour of a transparent pixel does not matter
    return im.size, bytes(px)


def compare_zips(a, b):
    za, zb = read_pack_zip(a), read_pack_zip(b)
    problems = []
    if sorted(za) != sorted(zb):
        problems.append("entries differ: %s" % sorted(set(za) ^ set(zb))[:6])
    for n in sorted(set(za) & set(zb)):
        if n.endswith(".js"):
            if wrapper_json(za[n]) != wrapper_json(zb[n]):
                problems.append("%s: JSON differs" % n)
        elif n.endswith(".png"):
            sa, pa = pixels(za[n])
            sb, pb = pixels(zb[n])
            if sa != sb or pa != pb:
                problems.append("%s: size %s vs %s or pixels differ" % (n, sa, sb))
    return problems


def main():
    ap = argparse.ArgumentParser(description="End-to-end test of the case builder in headless Chrome.")
    ap.add_argument("--docs", action="store_true", help="write docs/images/builder/*.png")
    ap.add_argument("--scratch", default=None)
    a = ap.parse_args()
    scratch = os.path.abspath(a.scratch or default_scratch())
    shutil.rmtree(scratch, ignore_errors=True)
    dl, shots, got, usb = (os.path.join(scratch, x) for x in ("downloads", "shots", "got", "usb"))
    for d in (dl, shots, got, usb):
        os.makedirs(d, exist_ok=True)
    e2e_ui.SCRATCH = scratch
    files = make_images(os.path.join(scratch, "images"))
    with open(os.path.join(TOOLS, "walkthrough_builder.json"), encoding="utf-8") as f:
        walk = json.load(f)
    with open(os.path.join(TOOLS, "walkthrough_bt.json"), encoding="utf-8") as f:
        walk_bt = json.load(f)
    if a.docs:
        for p in glob.glob(os.path.join(DOCS, "*.png")):
            os.remove(p)
    results = []
    state = {}
    t0 = time.time()

    def rec(name, fn, needs=()):
        miss = [n for n in needs if n not in state]
        if miss:
            results.append((name, "FAIL", "not run: needs %s" % ", ".join(miss)))
            return
        try:
            fn()
            results.append((name, "PASS", ""))
            state[name] = True
        except (Fail, e2e_ui.Fail, RuntimeError, OSError, AssertionError, KeyError, ValueError) as e:
            results.append((name, "FAIL", str(e)))
        print("%s %s" % (results[-1][1], name))
        sys.stdout.flush()

    with open(BUILDER, encoding="utf-8") as f:
        src = f.read()
    try:
        with Chrome(scratch) as c:
            c.send("Log.enable")
            c.set_downloads(dl)
            b = Builder(c, dl, shots, a.docs, files)

            def static():
                b.open()
                time.sleep(0.3)
                if re.search(r"<select\b", src, re.I):
                    raise Fail("<select in the builder file")
                n = b.ev("document.querySelectorAll('select').length")
                if n:
                    raise Fail("%d <select> elements in the DOM" % n)
                bad = b.ev(RESOURCES)
                if bad:
                    raise Fail("external resources %r" % bad)
                if b.collect():
                    raise Fail("; ".join(b.errs))
            rec("static", static)

            def tab_memory():
                b.click("#aceb-tab-evidence")
                b.reload()
                if not b.exists("#aceb-tab-evidence.aceb-sel"):
                    raise Fail("after reload the active tab is %r" % b.ev("document.querySelector('.aceb-tab.aceb-sel').id"))
            rec("tab memory", tab_memory, ["static"])

            def section():
                b.click("#aceb-tab-pack")
                b.click("#aceb-sec-stories .aceb-sech")
                if b.exists("#aceb-sec-stories .aceb-secb"):
                    raise Fail("the section did not collapse")
                b.reload()
                if b.exists("#aceb-sec-stories .aceb-secb") or not b.exists("#aceb-sec-stories"):
                    raise Fail("the collapsed section is open after reload")
                b.click("#aceb-sec-stories .aceb-sech")
                if not b.exists("#aceb-sec-stories .aceb-secb"):
                    raise Fail("the section did not reopen")
            rec("section memory", section, ["static"])

            def build_bt():
                b.play(walk)
                if b.ev("document.getElementById('aceb-problems').getAttribute('data-n')") != "0":
                    raise Fail("Verifica is not empty")
            rec("build pack bt through the UI, Verifica 0 problems", build_bt, ["static"])
            ok_build = "build pack bt through the UI, Verifica 0 problems"

            def docs():
                for i, tab in enumerate(TABS, 1):
                    b.click("#aceb-tab-" + tab)
                    b.ev("window.scrollTo(0,0);true")
                    b.shot("%d-%s" % (i, tab))
            if a.docs:
                rec("docs screenshots", docs, [ok_build])

            def export():
                state["zip1"] = b.export_pack(os.path.join(got, "bt-1.zip"))
                with zipfile.ZipFile(state["zip1"]) as z:
                    names = z.namelist()
                    for i in z.infolist():
                        if i.compress_type != zipfile.ZIP_STORED or i.date_time != (1980, 1, 1, 0, 0, 0):
                            raise Fail("%s: method %d date %r" % (i.filename, i.compress_type, i.date_time))
                    if names != sorted(names):
                        raise Fail("entries not sorted")
                    z.extractall(usb)
                for req in ("bt/pack.js", "bt/text.it.js", "bt/text.en.js", "bt/art.js", "bt/art/p_baker_normal@2.png",
                            "bt/art/bg_bakery@10.png"):
                    if req not in names:
                        raise Fail("missing %s in the zip" % req)
                b.click("#aceb-tab-data")
                state["json"] = b.download("#aceb-expjson", "acedet-builder-", ".json", os.path.join(got, "bt.json"))
            rec("export zip and builder JSON", export, [ok_build])

            def verify():
                r = subprocess.run([sys.executable, "-B", os.path.join(TOOLS, "verify_pack.py"), os.path.join(usb, "bt"),
                                    "--app", APP_DIR, "--langs", "it,en"], capture_output=True, text=True,
                                   stdin=subprocess.DEVNULL, encoding="utf-8")
                tail = (r.stdout + r.stderr).strip().splitlines()[-12:]
                print("  " + "\n  ".join(tail))
                if r.returncode != 0 or "verify_pack: OK" not in r.stdout:
                    raise Fail("verify_pack: %s" % " | ".join(tail))
            rec("verify_pack on the export", verify, ["export zip and builder JSON"])

            def rt_zip():
                b.click("#aceb-tab-data")
                b.upload("input[data-up=zip]", "zip1")
                b.confirm_import()
                z2 = b.export_pack(os.path.join(got, "bt-2.zip"))
                p = compare_zips(state["zip1"], z2)
                if p:
                    raise Fail("; ".join(p[:6]))
            b.files["zip1"] = os.path.join(got, "bt-1.zip")
            rec("roundtrip zip: import the export, export again, equal", rt_zip, ["export zip and builder JSON"])

            def rt_core():
                b.click("#aceb-tab-data")
                b.c.set_file_input("input[data-up=packfiles][data-f=files]",
                                   [os.path.join(CORE, n) for n in ("pack.js", "text.it.js", "text.en.js")])
                b.confirm_import()
                zc = b.export_pack(os.path.join(got, "core.zip"))
                z = read_pack_zip(zc)
                probs = []
                for n, prefix in (("pack.js", build.PACK_PREFIX), ("text.it.js", build.TEXT_PREFIX), ("text.en.js", build.TEXT_PREFIX)):
                    want = build.read_wrapper(os.path.join(CORE, n), prefix)
                    if wrapper_json(z.get("core/" + n, b"")) != want:
                        probs.append("core/%s differs" % n)
                if sorted(z) != ["core/pack.js", "core/text.en.js", "core/text.it.js"]:
                    probs.append("entries %r" % sorted(z))
                if probs:
                    raise Fail("; ".join(probs))
            rec("roundtrip core: import packs/core, export, equal", rt_core, ["static"])

            if b.collect():
                results.append(("no console errors in the builder session", "FAIL", "; ".join(b.errs)))
            else:
                results.append(("no console errors in the builder session", "PASS", ""))

            def rt_json():
                with Chrome(scratch) as c2:
                    c2.send("Log.enable")
                    b2 = Builder(c2, dl, shots, False, {"json": state["json"]})
                    b2.open()
                    b2.click("#aceb-tab-data")
                    b2.upload("input[data-up=json]", "json")
                    b2.confirm_import()
                    with open(state["json"], encoding="utf-8") as f:
                        want = json.load(f)
                    deadline = time.time() + 10
                    stored = None
                    while time.time() < deadline:
                        raw = b2.ev("localStorage.getItem('aceb.v1.project')")
                        stored = json.loads(raw) if raw else None
                        if stored == want:
                            break
                        time.sleep(0.2)
                    if stored != want:
                        raise Fail("the stored project differs from the exported builder JSON")
                    if b2.collect():
                        raise Fail("; ".join(b2.errs))
            rec("roundtrip json: builder JSON into a fresh profile, equal", rt_json, ["export zip and builder JSON"])

            def install():
                state["url"] = e2e_ui.launch_target("bt", usb=[os.path.join(usb, "bt")])
                idx = os.path.join(os.path.dirname(state["url"]), "generated", "index.js")
                with open(idx, encoding="utf-8") as f:
                    if "packs-ext/usb-bt/" not in f.read():
                        raise Fail("index.js does not list packs-ext/usb-bt/")
            rec("launch.sh installs the export from a USB folder", install, ["verify_pack on the export"])

            for lang in ("it", "en"):
                def play(lang=lang):
                    cfg = {"name": "bt", "w": 600, "h": 800, "dpr": 1, "lang": lang, "full": True, "scene_h": 600, "docs": False}
                    w = {"name": "bt", "file": "walkthrough_bt.json", "pack": "bt", "case": "b1", "url": "bt", "auto": ""}
                    r = e2e_ui.Run(c, cfg, w, state["url"], shots, False)
                    r.load_fresh()
                    res = {}
                    e2e_ui.play(r, walk_bt, res)
                    if r.screen() != "end":
                        raise Fail("the walk ended on %s" % r.screen())
                rec("(t) the game plays bt to the end in %s with check G" % lang.upper(), play,
                    ["launch.sh installs the export from a USB folder"])
    except RuntimeError as e:
        results.append(("Chrome", "FAIL", str(e)))
    print("")
    nf = 0
    for name, st, detail in results:
        nf += st != "PASS"
        print("%-5s %s" % (st, name))
        if detail:
            print("      %s" % detail)
    print("")
    print("e2e_builder: %d PASS, %d FAIL in %d s" % (len(results) - nf, nf, time.time() - t0))
    return 1 if nf else 0


if __name__ == "__main__":
    sys.exit(main())
