#!/usr/bin/env python3
"""Checks the built Ace Detective packages and runs launch.sh on the PC with Git sh.

Usage: test_launch.py [--scratch DIR]

Run after `build.py base`. It:
  1. extracts dist/acedetective_<v>_manuale.zip into <scratch>/kindle-root (fresh)
     and checks its entries: documents/acedetective_manuale.sh, the empty
     acedetective/packs/ folder and acedetective/pkg/<every file of package/
     except scriptlet/>, each byte-identical to its source; no CR in any .sh;
     the scriptlet is the header of package/scriptlet/acedetective.sh plus
     build.MANUAL_BODY;
  2. runs `sh -n` on the extracted scriptlet and on the package .sh files;
  3. adds a USB fixture pack (acedetective/packs/fixture/ with pack.js,
     text.en.js, art.js, art/x@2.png and an invalid-named art/bad name.png);
  4. runs `sh launch.sh` from the extracted acedetective/pkg and from package/
     with ACEDET_TARGET, ACEDET_USB_PACKS, ACEDET_KPM_PACKAGES set to scratch
     folders and ACEDET_NO_LAUNCH=1, and checks the copied app, the copied
     fixture pack (kind usb), a KPM-package fixture
     (<packages>/kfix/acedetective-pack/kpack/, kind kpm, first run only) and
     generated/index.js (kind per pack, events status none);
  5. checks that the kpkg's manifest.json has the version of package/manifest.json;
  6. runs the events step of launch.sh against a local fake HTTP server
     (127.0.0.1, random port) serving the fixture event ev-fixture built with
     build.make_event_tar, routes normal, /slow/ (never answers in time),
     /badsha/ (wrong digest in the index) and /evil/ (an ev-fixture/../x.js entry):
     1 normal -> ok, fresh 1, cached with .version 1.0.0, listed as kind event
     before the USB pack; 2 same cache, server stopped -> cached, still listed;
     3 same cache, server up -> ok, fresh 0, no archive request; 4 ACEDET_WIFI=off
     -> offline, no request, at most 1 s slower than the url=off run; 5 /slow/
     -> timeout under 14 s; 6 /badsha/ and 7 /evil/ -> ok, fresh 0, nothing
     cached, the reason in the output; 8 events.conf url=off -> off, no request;
     9 an invalid URL in events.conf -> error, no request. Git sh must have
     curl, tar and sha256sum.
The launch runs of steps 4 pass ACEDET_EVENTS_URL=off (events status off).
The scratch folder is --scratch, else $ACEDET_SCRATCH, else %TEMP%/acedet-launch.
Prints 'test_launch: OK' and exits 0, or prints the problems and exits 1.
"""
import argparse
import hashlib
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zipfile

from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build  # noqa: E402

ROOT = os.path.dirname(TOOLS)
PKG = os.path.join(ROOT, "package")
DIST = os.path.join(ROOT, "dist")
SH = r"C:\Program Files\Git\bin\sh.exe"
PKG_SH = ["install.sh", "launch.sh", "uninstall.sh", "scriptlet/acedetective.sh"]
FIXTURE_FILES = {
    "pack.js": 'ACEDET.addPack({"format": 1, "id": "fixture", "version": [1, 0, 0], "cases": []});\n',
    "text.en.js": 'ACEDET.addPackText({"format": 1, "pack": "fixture", "lang": "en", "name": "Fixture", "cases": {}});\n',
    "art.js": 'ACEDET.addArt({"dir": "art/", "items": {"x": {"h": 1, "w": 1}}, "pack": "fixture", "scales": [2]});\n',
}
FIXTURE_ENTRY = '{"dir": "packs-ext/usb-fixture/", "files": ["pack.js", "art.js", "text.en.js"], "kind": "usb"}'
KPM_PKG, KPM_PACK = "kfix", "kpack"
KPM_FILES = {
    "pack.js": 'ACEDET.addPack({"format": 1, "id": "kfixture", "version": [1, 0, 0], "cases": []});\n',
    "text.en.js": 'ACEDET.addPackText({"format": 1, "pack": "kfixture", "lang": "en", "name": "KPM fixture", "cases": {}});\n',
}
KPM_ENTRY = '{"dir": "packs-ext/kpm-kfix-kpack/", "files": ["pack.js", "text.en.js"], "kind": "kpm"}'
EVENTS_ENTRY = '"events": {"status": "off", "fresh": 0}'


def msys(path):
    """C:\\Users\\x -> /c/Users/x (Git sh path form)."""
    p = os.path.abspath(path).replace("\\", "/")
    if len(p) > 1 and p[1] == ":":
        p = "/" + p[0].lower() + p[2:]
    return p


def read(path):
    with open(path, "rb") as f:
        return f.read()


def check_zip(zpath, root, problems):
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        z.extractall(root)
    expected = {build.MANUAL_SCRIPT: None, "acedetective/packs/": None}
    for name, full in build.manual_pkg_files():
        expected[name] = full
    if len(names) != len(set(names)):
        problems.append("duplicate zip entries")
    got = set(names)
    for nm in sorted(set(expected) - got):
        problems.append("missing zip entry " + nm)
    for nm in sorted(got - set(expected)):
        problems.append("unexpected zip entry " + nm)
    for nm, src in sorted(expected.items()):
        if nm not in got:
            continue
        dst = os.path.join(root, *nm.rstrip("/").split("/"))
        if nm.endswith("/"):
            if not os.path.isdir(dst) or os.listdir(dst):
                problems.append(nm + " is not an empty folder")
            continue
        data = read(dst)
        if nm.endswith(".sh") and b"\r" in data:
            problems.append("CR in " + nm)
        if src is not None and data != read(src):
            problems.append(nm + " differs from " + src)
    script = os.path.join(root, "documents", "acedetective_manuale.sh")
    if os.path.isfile(script):
        text = read(script).decode("utf-8")
        header = build.scriptlet_header()
        if not text.startswith(header):
            problems.append("scriptlet header differs from package/scriptlet/acedetective.sh")
        elif text[len(header):] != build.MANUAL_BODY:
            problems.append("scriptlet body differs from build.MANUAL_BODY")
    return script


def make_fixture(usb):
    """Writes the USB fixture pack <usb>/fixture/ (with art and a bad-named PNG)."""
    d = os.path.join(usb, "fixture")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, "art"))
    for name, text in FIXTURE_FILES.items():
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    img = Image.new("L", (2, 2), 136)
    img.save(os.path.join(d, "art", "x@2.png"))
    img.save(os.path.join(d, "art", "bad name.png"))


def make_kpm_fixture(kpmp):
    """Writes the KPM-package fixture <kpmp>/kfix/acedetective-pack/kpack/."""
    shutil.rmtree(kpmp, ignore_errors=True)
    d = os.path.join(kpmp, KPM_PKG, "acedetective-pack", KPM_PACK)
    os.makedirs(d)
    for name, text in KPM_FILES.items():
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


def sh_n(path, problems):
    r = subprocess.run([SH, "-n", msys(path)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        problems.append("sh -n %s: exit %d %s" % (path, r.returncode, (r.stderr or "").strip()))


def run_launch(pkg_dir, target, usb, kpmp, problems):
    shutil.rmtree(target, ignore_errors=True)
    os.makedirs(kpmp, exist_ok=True)
    env = dict(os.environ)
    env.update({"ACEDET_TARGET": msys(target), "ACEDET_USB_PACKS": msys(usb),
                "ACEDET_KPM_PACKAGES": msys(kpmp), "ACEDET_NO_LAUNCH": "1",
                "ACEDET_EVENTS_URL": "off", "ACEDET_EVENTS_CACHE": msys(target + "-events")})
    r = subprocess.run([SH, "launch.sh"], cwd=pkg_dir, env=env, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    where = "launch.sh in " + pkg_dir
    if r.returncode != 0:
        problems.append("%s: exit %d\n%s%s" % (where, r.returncode, r.stdout, r.stderr))
        return None
    if not os.path.isfile(os.path.join(target, "index.html")):
        problems.append(where + ": no index.html in the target")
    idx = os.path.join(target, "generated", "index.js")
    if not os.path.isfile(idx):
        problems.append(where + ": no generated/index.js")
        return None
    text = read(idx).decode("utf-8")
    for s in ('"lang/en.js"', '"lang/it.js"', '"art/art.js"', '"packs/core/"', '"art.js"', '"kind": "builtin"', EVENTS_ENTRY):
        if s not in text:
            problems.append("%s: generated/index.js lacks %s" % (where, s))
    print("%s: exit 0, %s" % (where, text.strip()))
    return text


def check_fixture(target, text, problems):
    ext = os.path.join(target, "packs-ext", "usb-fixture")
    for name in FIXTURE_FILES:
        if not os.path.isfile(os.path.join(ext, name)):
            problems.append("fixture: %s not copied" % name)
    if not os.path.isfile(os.path.join(ext, "art", "x@2.png")):
        problems.append("fixture: packs-ext/usb-fixture/art/x@2.png not copied")
    if os.path.exists(os.path.join(ext, "art", "bad name.png")):
        problems.append("fixture: 'bad name.png' was copied")
    if text is not None and FIXTURE_ENTRY not in text:
        problems.append("fixture: generated/index.js lacks " + FIXTURE_ENTRY)
    print("USB fixture pack checked in %s" % target)


def check_kpm_fixture(target, text, problems):
    ext = os.path.join(target, "packs-ext", "kpm-%s-%s" % (KPM_PKG, KPM_PACK))
    for name in KPM_FILES:
        if not os.path.isfile(os.path.join(ext, name)):
            problems.append("KPM fixture: %s not copied to %s" % (name, ext))
    if text is not None and KPM_ENTRY not in text:
        problems.append("KPM fixture: generated/index.js lacks " + KPM_ENTRY)
    print("KPM-package fixture pack checked in %s" % target)


# ---- events (step 6) ----
EV_ID, EV_VER = "ev-fixture", "1.0.0"
EV_TAR = "%s-%s.tar" % (EV_ID, EV_VER)
EV_FILES = {
    "pack.js": 'ACEDET.addPack({"format": 1, "id": "ev-fixture", "version": [1, 0, 0], "cases": []});\n',
    "text.en.js": 'ACEDET.addPackText({"format": 1, "pack": "ev-fixture", "lang": "en", "name": "Event fixture", "cases": {}});\n',
}
EV_ENTRY = '{"dir": "packs-ext/evt-ev-fixture/", "files": ["pack.js", "text.en.js"], "kind": "event"}'
EV_STATUS_RX = re.compile(r'"events": \{"status": "([a-z]+)", "fresh": ([0-9]+)\}')
SLOW_SECS = 30


def evil_tar():
    """A tar whose names pass a naive prefix check but climb out of the event folder."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for name, text in (("%s/pack.js" % EV_ID, EV_FILES["pack.js"]), ("%s/../x.js" % EV_ID, "x = 1;\n")):
            data = text.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def index_txt(digest):
    return ("acedet-events 1\n# id version sha256 file\n%s %s %s %s\n" % (EV_ID, EV_VER, digest, EV_TAR)).encode()


class FakeServer:
    """The event server: /events/index.txt and /events/<tar> under the prefixes
    '' (normal), /slow (waits SLOW_SECS before giving up), /badsha (index with a
    wrong digest) and /evil (a ../ entry with a matching digest). Every request
    path is recorded in self.log."""

    def __init__(self, routes, port=0):
        self.log = []
        self.stop = threading.Event()
        srv = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                srv.log.append(self.path)
                if self.path.startswith("/slow/"):
                    srv.stop.wait(SLOW_SECS)
                    return
                body = routes.get(self.path)
                if body is None:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, prefix=""):
        return "http://127.0.0.1:%d%s/events/index.txt" % (self.port, prefix)

    def close(self):
        self.stop.set()
        self.httpd.shutdown()
        self.httpd.server_close()


def ev_routes(src):
    data = build.make_event_tar(src, EV_ID)
    evil = evil_tar()
    return {
        "/events/index.txt": index_txt(hashlib.sha256(data).hexdigest()),
        "/events/" + EV_TAR: data,
        "/badsha/events/index.txt": index_txt("0" * 64),
        "/badsha/events/" + EV_TAR: data,
        "/evil/events/index.txt": index_txt(hashlib.sha256(evil).hexdigest()),
        "/evil/events/" + EV_TAR: evil,
    }


def sh_tools(problems):
    r = subprocess.run([SH, "-c", "for t in curl tar sha256sum; do command -v $t >/dev/null || echo $t; done"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    missing = (r.stdout or "").split()
    if r.returncode != 0 or missing:
        problems.append("Git sh lacks %s: the events tests need curl, tar and sha256sum in %s"
                        % (", ".join(missing) or "its tools", SH))
        return False
    return True


def run_events(name, base, usb, kpmp, env_extra, problems, url=None, conf=None):
    """Runs launch.sh into <base>/<name>/target with the cache <base>/cache (kept
    between runs; the caller clears it). Returns (status, fresh, index text, output, seconds)."""
    work = os.path.join(base, name)
    shutil.rmtree(work, ignore_errors=True)
    tmp = os.path.join(work, "tmp")
    os.makedirs(tmp)
    target = os.path.join(work, "target")
    env = {k: v for k, v in os.environ.items()
           if k.upper() not in ("ACEDET_EVENTS_URL", "ACEDET_EVENTS_CONF", "ACEDET_WIFI", "ACEDET_EVENTS_BUDGET",
                                "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    env.update({"ACEDET_TARGET": msys(target), "ACEDET_USB_PACKS": msys(usb), "ACEDET_KPM_PACKAGES": msys(kpmp),
                "ACEDET_NO_LAUNCH": "1", "ACEDET_EVENTS_CACHE": msys(os.path.join(base, "cache")),
                "ACEDET_EVENTS_CONF": msys(os.path.join(work, "events.conf")), "ACEDET_SCRATCH": msys(tmp),
                "ACEDET_WIFI": "on", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
    if url is not None:
        env["ACEDET_EVENTS_URL"] = url
    if conf is not None:
        with open(os.path.join(work, "events.conf"), "w", encoding="utf-8", newline="\n") as f:
            f.write(conf)
    env.update(env_extra)
    t0 = time.monotonic()
    r = subprocess.run([SH, "launch.sh"], cwd=PKG, env=env, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    secs = time.monotonic() - t0
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        problems.append("events %s: launch.sh exit %d\n%s" % (name, r.returncode, out))
        return None, None, "", out, secs
    if os.listdir(tmp):
        problems.append("events %s: the scratch folder was not cleaned: %s" % (name, os.listdir(tmp)))
    try:
        text = read(os.path.join(target, "generated", "index.js")).decode("utf-8")
    except OSError:
        problems.append("events %s: no generated/index.js" % name)
        return None, None, "", out, secs
    m = EV_STATUS_RX.search(text)
    if not m:
        problems.append("events %s: no events object in generated/index.js" % name)
        return None, None, text, out, secs
    return m.group(1), int(m.group(2)), text, out, secs


def run_event_cases(scratch, usb, kpmp, problems):
    """The nine event cases of step 6. Returns the number of cases run."""
    if not sh_tools(problems):
        return 0
    base = os.path.join(scratch, "events")
    shutil.rmtree(base, ignore_errors=True)
    src = os.path.join(base, "src", EV_ID)
    os.makedirs(src)
    for name, text in EV_FILES.items():
        with open(os.path.join(src, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    routes = ev_routes(src)
    cache = os.path.join(base, "cache")
    cached = os.path.join(cache, EV_ID)
    usb_entry = '"packs-ext/usb-fixture/"'

    def clear_cache():
        shutil.rmtree(cache, ignore_errors=True)

    def expect(case, got, status, fresh, text, out, secs, listed=None, max_secs=None, reqs=None, log=None,
               reason=None):
        p0 = len(problems)
        if got[0] != status or got[1] != fresh:
            problems.append("events %s: status %s fresh %s, expected %s %d" % (case, got[0], got[1], status, fresh))
        if listed is True and EV_ENTRY not in text:
            problems.append("events %s: generated/index.js lacks %s" % (case, EV_ENTRY))
        if listed is False and "evt-" in text:
            problems.append("events %s: an evt- pack is listed" % case)
        if max_secs is not None and secs >= max_secs:
            problems.append("events %s: took %.1f s, limit %.1f s" % (case, secs, max_secs))
        if reqs is not None and log is not None and log != reqs:
            problems.append("events %s: requests %s, expected %s" % (case, log, reqs))
        if reason and reason not in out:
            problems.append("events %s: the output does not say %r:\n%s" % (case, reason, out))
        print("events %s: status %s, fresh %s, %.1f s, requests %s: %s"
              % (case, got[0], got[1], secs, log if log is not None else "-", "PASS" if len(problems) == p0 else "FAIL"))

    srv = FakeServer(routes)
    try:
        # 8 first: the url=off run is the reference time for case 4
        clear_cache()
        st, fr, text, out, ref = run_events("8-off", base, usb, kpmp, {}, problems, conf="url=off\n")
        expect("8 url=off in events.conf", (st, fr), "off", 0, text, out, ref, listed=False, reqs=[], log=list(srv.log))
        del srv.log[:]
        # 1 normal
        clear_cache()
        st, fr, text, out, secs = run_events("1-normal", base, usb, kpmp, {}, problems, url=srv.url())
        expect("1 normal", (st, fr), "ok", 1, text, out, secs, listed=True,
               reqs=["/events/index.txt", "/events/" + EV_TAR], log=list(srv.log))
        try:
            ver = read(os.path.join(cached, ".version")).decode("utf-8").strip()
        except OSError:
            ver = None
        if ver != EV_VER:
            problems.append("events 1 normal: cache .version is %r, expected %s" % (ver, EV_VER))
        if EV_ENTRY in text and usb_entry in text and text.index(EV_ENTRY) > text.index(usb_entry):
            problems.append("events 1 normal: the event is listed after the USB pack")
        url1 = srv.url()
    finally:
        srv.close()
    # 2 same cache, server stopped
    st, fr, text, out, secs = run_events("2-server-down", base, usb, kpmp, {}, problems, url=url1)
    expect("2 server down", (st, fr), "cached", 0, text, out, secs, listed=True)
    srv = FakeServer(routes)
    try:
        # 3 same cache, server up, version unchanged
        st, fr, text, out, secs = run_events("3-unchanged", base, usb, kpmp, {}, problems, url=srv.url())
        expect("3 unchanged", (st, fr), "ok", 0, text, out, secs, listed=True,
               reqs=["/events/index.txt"], log=list(srv.log))
        del srv.log[:]
        # 4 Wi-Fi off
        clear_cache()
        st, fr, text, out, secs = run_events("4-wifi-off", base, usb, kpmp, {"ACEDET_WIFI": "off"}, problems,
                                             url=srv.url())
        expect("4 Wi-Fi off", (st, fr), "offline", 0, text, out, secs, listed=False, max_secs=ref + 1.0,
               reqs=[], log=list(srv.log))
        del srv.log[:]
        # 5 a server that never answers in time
        clear_cache()
        st, fr, text, out, secs = run_events("5-slow", base, usb, kpmp, {}, problems, url=srv.url("/slow"))
        expect("5 slow server", (st, fr), "timeout", 0, text, out, secs, listed=False, max_secs=14.0)
        del srv.log[:]
        # 6 wrong digest, 7 a ../ entry
        for case, prefix, reason in (("6 bad sha256", "/badsha", "sha256 mismatch"),
                                     ("7 evil archive", "/evil", "bad entry")):
            clear_cache()
            st, fr, text, out, secs = run_events(case.split()[0] + "-" + prefix[1:], base, usb, kpmp, {}, problems,
                                                 url=srv.url(prefix))
            expect(case, (st, fr), "ok", 0, text, out, secs, listed=False,
                   reqs=[prefix + "/events/index.txt", prefix + "/events/" + EV_TAR], log=list(srv.log),
                   reason=reason)
            if os.path.exists(cached) or os.path.exists(cached + ".new"):
                problems.append("events %s: something was cached" % case)
            if os.path.exists(os.path.join(cache, "x.js")) or os.path.exists(os.path.join(base, "x.js")):
                problems.append("events %s: x.js escaped the archive" % case)
            del srv.log[:]
        # 9 an invalid URL in events.conf
        clear_cache()
        st, fr, text, out, secs = run_events("9-bad-url", base, usb, kpmp, {}, problems,
                                             conf="url=%s;reboot\n" % srv.url())
        expect("9 invalid URL", (st, fr), "error", 0, text, out, secs, listed=False, reqs=[], log=list(srv.log),
               reason="invalid URL")
    finally:
        srv.close()
    return 9


def main(argv):
    ap = argparse.ArgumentParser(description="Check the Ace Detective packages and run launch.sh")
    ap.add_argument("--scratch", default=None)
    args = ap.parse_args(argv)
    scratch = os.path.abspath(args.scratch or os.environ.get("ACEDET_SCRATCH")
                              or os.path.join(tempfile.gettempdir(), "acedet-launch"))
    os.makedirs(scratch, exist_ok=True)
    problems = []
    manifest = json.loads(read(os.path.join(PKG, "manifest.json")).decode("utf-8"))
    zpath = os.path.join(DIST, build.manual_zip_name(manifest))
    kpkg = os.path.join(DIST, build.kpkg_name(manifest))
    for p in (zpath, kpkg):
        if not os.path.isfile(p):
            print("missing %s (run build.py base first)" % p)
            return 1
    if not os.path.isfile(SH):
        print("missing " + SH)
        return 1
    root = os.path.join(scratch, "kindle-root")
    script = check_zip(zpath, root, problems)
    print("zip %s checked" % os.path.basename(zpath))
    if os.path.isfile(script):
        sh_n(script, problems)
    for s in PKG_SH:
        sh_n(os.path.join(PKG, *s.split("/")), problems)
    print("sh -n done on %d scripts" % (len(PKG_SH) + 1))
    usb = os.path.join(root, "acedetective", "packs")
    make_fixture(usb)
    nokpm = os.path.join(scratch, "no-kpm")
    kpmp = os.path.join(scratch, "kpm-packages")
    make_kpm_fixture(kpmp)
    tzip = os.path.join(scratch, "target-zip")
    text = run_launch(os.path.join(root, "acedetective", "pkg"), tzip, usb, kpmp, problems)
    check_fixture(tzip, text, problems)
    check_kpm_fixture(tzip, text, problems)
    run_launch(PKG, os.path.join(scratch, "target-pkg"), usb, nokpm, problems)
    with tarfile.open(kpkg, "r:gz") as tf:
        m = None
        for mem in tf.getmembers():
            if mem.name in ("manifest.json", "./manifest.json"):
                m = json.loads(tf.extractfile(mem).read().decode("utf-8"))
        if m is None:
            problems.append("no manifest.json in " + kpkg)
        elif m.get("version") != manifest["version"]:
            problems.append("kpkg version %r != %r" % (m.get("version"), manifest["version"]))
        else:
            print("kpkg %s: version %s" % (os.path.basename(kpkg), m["version"]))
    n = run_event_cases(scratch, usb, nokpm, problems)
    print("events: %d case(s) run" % n)
    if problems:
        print("\n".join(problems))
        print("test_launch: FAILED")
        return 1
    print("test_launch: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
