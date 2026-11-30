#!/usr/bin/env python3
"""Ace Detective build tool.

Usage:
  build.py index                      write package/app/generated/index.js from the files present
  build.py builder                    assemble builder/acedetective-builder.html from
                                      tools/builder/builder.html, engine.js, registry.js and the
                                      catalogue (tools/builder/catalog.json + every shared @2 PNG)
  build.py events                     for every events/src/<id>/ (id ev-<name>, equal to the pack.js
                                      id, passing verify_pack.py): write events/<id>-<version>.tar
                                      (deterministic ustar), delete its older tars, and write
                                      events/index.txt (the list launch.sh downloads)
  build.py base [--report DIR]        index + checks (also: the committed builder is up to date,
                                      events/index.txt matches its archives, events pass verify_pack),
                                      then pack package/ into
                                      dist/acedetective_<v>_kindleany.kpkg, write the manual-install
                                      zip dist/acedetective_<v>_manuale.zip, copy the KPM setup
                                      booklet kpm/acedetective_kpm_setup.sh and the builder
                                      (acedetective_builder_<v>.html) into dist/
  build.py pack <packDir> <outDir>    pack a case pack folder as the KPM package acedetective-pack-<id>
                [--author NAME] [--scratch DIR]
  build.py repo [<kpkg>]              add a .kpkg (default: the current version in dist/) to the
                                      KPM repository kpm/ (manifest.json + packages/<id>/artifacts/)

The manual zip is extracted into the Kindle root (the folder that contains
documents/): documents/acedetective_manuale.sh is the package scriptlet header plus
MANUAL_BODY (runs /mnt/us/acedetective/pkg/launch.sh, output in
/mnt/us/acedetective/debug.log), acedetective/pkg/ holds every file of package/
except scriptlet/, acedetective/packs/ is empty.

Temporary files and the kpkg listing go to --scratch / --report, else
$ACEDET_SCRATCH (listing in its reports/ subfolder), else the temp dir.
"""
import argparse
import base64
import builtins
import glob
import hashlib
import io
import json
import os
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import uuid
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "package")
APP = os.path.join(PKG, "app")
DIST = os.path.join(ROOT, "dist")
TOOLS = os.path.join(ROOT, "tools")
KPM_HELPER = os.path.join(TOOLS, "vendor", "kpm-helper.py")
ES5CHECK = os.path.join(TOOLS, "es5check.py")
VERIFY_PACK = os.path.join(TOOLS, "verify_pack.py")
KPM_SETUP = os.path.join(ROOT, "kpm", "acedetective_kpm_setup.sh")
SIZE_WARN = 10 * 1024 * 1024

REQUIRED_MEMBERS = ["manifest.json", "install.sh", "launch.sh", "uninstall.sh", "scriptlet/acedetective.sh",
                    "app/index.html", "app/config.xml", "app/js/engine.js", "app/js/registry.js",
                    "app/js/ui.js", "app/lang/it.js", "app/lang/en.js", "app/art/art.js",
                    "app/art/st_ace@4.png", "app/art/bg_visit@6.png", "app/art/p_ace_normal@10.png",
                    "app/packs/core/pack.js",
                    "app/packs/core/text.it.js", "app/packs/core/text.en.js",
                    "app/packs/story/pack.js",
                    "app/packs/story/text.it.js", "app/packs/story/text.en.js"]
FORBIDDEN_PREFIXES = ["tools/", "content/", "docs/", "builder/", "events/"]
PACK_PREFIX = "ACEDET.addPack("
TEXT_PREFIX = "ACEDET.addPackText("
ART_PREFIX = "ACEDET.addArt("
SUFFIX = ");\n"

BUILDER_SRC = os.path.join(TOOLS, "builder", "builder.html")
BUILDER_CATALOG = os.path.join(TOOLS, "builder", "catalog.json")
BUILDER_OUT = os.path.join(ROOT, "builder", "acedetective-builder.html")
BUILDER_PLACEHOLDERS = ("/*@@ENGINE@@*/", "/*@@REGISTRY@@*/", "/*@@CATALOG@@*/")
# a complete literal src=/href= value, and CSS url(...): only data:, blob: and # may appear
EXT_REF_RX = re.compile(r"""\b(?:src|href)\s*=\s*["']([^"'<>\s+]+)["']""")
CSS_URL_RX = re.compile(r"""url\(\s*["']?([^"')\s]+)""")
LOCAL_REF = ("data:", "blob:", "#")

EVENTS = os.path.join(ROOT, "events")
EVENTS_SRC = os.path.join(EVENTS, "src")
EVENTS_INDEX = os.path.join(EVENTS, "index.txt")
EVENTS_HEADER = "acedet-events 1"
EVENT_ID_RX = re.compile(r"^ev-[a-z0-9_-]+$")
EVENT_LINE_RX = re.compile(r"^([A-Za-z0-9_-]+) ([0-9]+\.[0-9]+\.[0-9]+) ([0-9a-f]{64}) ([A-Za-z0-9._-]+\.tar)$")
EVENT_TEXT_RX = re.compile(r"^text\.[a-z]{2,3}\.js$")
EVENT_MAX_LINES = 20     # launch.sh uses at most 20 event lines
EVENT_MAX_BYTES = 5 * 1024 * 1024
EVENT_MAX_ENTRIES = 400

DIR_RX = re.compile(r"^[A-Za-z0-9_-]+$")
FILE_RX = re.compile(r"^[A-Za-z0-9._-]+$")
ART_FILE_RX = re.compile(r"^[A-Za-z0-9._@-]+$")  # art PNGs are <name>@<scale>.png (launch.sh valid_art)


def build_index(app_dir=APP):
    """Returns the ACEDET_INDEX object for app_dir: lang/*.js, the shared
    art/art.js (if present) and, for every packs/<dir>/ containing pack.js,
    pack.js, its art.js (if present) and its text.*.js files, with kind
    builtin, and the events status none (launch.sh fills it on the device).
    The key order (langs, art, packs, events) is the one launch.sh writes."""
    langs = []
    lang_dir = os.path.join(app_dir, "lang")
    if os.path.isdir(lang_dir):
        for nm in sorted(os.listdir(lang_dir)):
            if nm.endswith(".js") and FILE_RX.match(nm) and os.path.isfile(os.path.join(lang_dir, nm)):
                langs.append("lang/" + nm)
    packs = []
    packs_dir = os.path.join(app_dir, "packs")
    if os.path.isdir(packs_dir):
        for d in sorted(os.listdir(packs_dir)):
            full = os.path.join(packs_dir, d)
            if not (DIR_RX.match(d) and os.path.isdir(full) and os.path.isfile(os.path.join(full, "pack.js"))):
                continue
            texts = sorted(nm for nm in os.listdir(full)
                           if nm.startswith("text.") and nm.endswith(".js") and FILE_RX.match(nm)
                           and os.path.isfile(os.path.join(full, nm)))
            art = ["art.js"] if os.path.isfile(os.path.join(full, "art.js")) else []
            packs.append({"dir": "packs/" + d + "/", "files": ["pack.js"] + art + texts, "kind": "builtin"})
    shared_art = ["art/art.js"] if os.path.isfile(os.path.join(app_dir, "art", "art.js")) else []
    return {"langs": langs, "art": shared_art, "packs": packs, "events": {"status": "none", "fresh": 0}}


def cmd_index(_args):
    index = build_index()
    out_dir = os.path.join(APP, "generated")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "index.js")
    text = "window.ACEDET_INDEX = " + json.dumps(index, ensure_ascii=False) + ";\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote %s" % path)
    print(text.strip())
    return 0


def default_scratch():
    return os.environ.get("ACEDET_SCRATCH") or os.path.join(tempfile.gettempdir(), "acedet-build")


def assemble_builder():
    """The builder HTML: tools/builder/builder.html with its three placeholders
    replaced by engine.js, registry.js and the catalogue (catalog.json plus the
    @2 PNG of every shared art id as a data: URI). LF line ends. Raises
    ValueError when a placeholder is missing or repeated, the catalogue and the
    shared art differ, or the result references anything but data:, blob: or #."""
    def read(path):
        with open(path, encoding="utf-8", newline="") as f:
            return f.read().replace("\r\n", "\n")
    tpl = read(BUILDER_SRC)
    for ph in BUILDER_PLACEHOLDERS:
        if tpl.count(ph) != 1:
            raise ValueError("%s: placeholder %s missing or repeated" % (BUILDER_SRC, ph))
    engine = read(os.path.join(APP, "js", "engine.js"))
    registry = read(os.path.join(APP, "js", "registry.js"))
    for name, code in (("engine.js", engine), ("registry.js", registry)):
        if "</script" in code.lower() or any(ph in code for ph in BUILDER_PLACEHOLDERS):
            raise ValueError("%s cannot be inlined (contains </script or a placeholder)" % name)
    with open(BUILDER_CATALOG, encoding="utf-8") as f:
        cat = json.load(f)
    shared = read_wrapper(os.path.join(APP, "art", "art.js"), ART_PREFIX)
    if sorted(cat.get("art", {})) != sorted(shared["items"]) or cat.get("scales") != shared["scales"]:
        raise ValueError("%s does not match package/app/art/art.js (run make_art.py)" % BUILDER_CATALOG)
    for aid, item in cat["art"].items():
        with open(os.path.join(APP, "art", "%s@2.png" % aid), "rb") as f:
            item["png"] = "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    cat_js = json.dumps(cat, sort_keys=True, ensure_ascii=True).replace("</", "<\\/")
    out = tpl.replace(BUILDER_PLACEHOLDERS[0], engine).replace(BUILDER_PLACEHOLDERS[1], registry) \
        .replace(BUILDER_PLACEHOLDERS[2], cat_js)
    bad = [m.group(1) for rx in (EXT_REF_RX, CSS_URL_RX) for m in rx.finditer(out)
           if not m.group(1).startswith(LOCAL_REF)]
    if bad:
        raise ValueError("builder: external references %s" % ", ".join(sorted(set(bad))[:5]))
    return out


def cmd_builder(_args):
    try:
        html = assemble_builder()
    except (OSError, ValueError) as e:
        print("build.py builder: %s" % e)
        return 1
    os.makedirs(os.path.dirname(BUILDER_OUT), exist_ok=True)
    data = html.encode("utf-8")
    try:
        with open(BUILDER_OUT, "rb") as f:
            same = f.read() == data
    except OSError:
        same = False
    if not same:
        with open(BUILDER_OUT, "wb") as f:
            f.write(data)
    print("OK %s (%d bytes%s)" % (BUILDER_OUT, len(data), ", unchanged" if same else ""))
    return 0


def event_files(src_dir):
    """The files of an event source folder that go into its archive, as sorted
    relative names: pack.js, art.js, text.<lang>.js and art/<name>@<scale>.png
    (the entry shapes launch.sh accepts). Other files are not published."""
    names = []
    for nm in sorted(os.listdir(src_dir)):
        full = os.path.join(src_dir, nm)
        if os.path.isfile(full) and (nm in ("pack.js", "art.js") or EVENT_TEXT_RX.match(nm)):
            names.append(nm)
    art_dir = os.path.join(src_dir, "art")
    if os.path.isdir(art_dir):
        for nm in sorted(os.listdir(art_dir)):
            if nm.endswith(".png") and ART_FILE_RX.match(nm) and os.path.isfile(os.path.join(art_dir, nm)):
                names.append("art/" + nm)
    return sorted(names)


def make_event_tar(src_dir, event_id):
    """The event archive as bytes: an uncompressed ustar archive of
    event_files(src_dir) named <event_id>/<file>, files only, in sorted order,
    mtime 0, uid/gid 0, empty user and group names, mode 0644, so the same
    sources always give the same bytes (and the same sha256)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for rel in event_files(src_dir):
            with open(os.path.join(src_dir, *rel.split("/")), "rb") as f:
                data = f.read()
            info = tarfile.TarInfo("%s/%s" % (event_id, rel))
            info.size = len(data)
            info.mtime = 0
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.type = tarfile.REGTYPE
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def write_if_changed(path, data):
    """Writes bytes to path unless it already holds them; True when written."""
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    except OSError:
        pass
    with open(path, "wb") as f:
        f.write(data)
    return True


def verify_event(src_dir):
    """Runs verify_pack.py on an event source folder against package/app (exit code)."""
    return subprocess.call([sys.executable, "-B", VERIFY_PACK, src_dir, "--app", APP, "--langs", "it,en"])


def cmd_events(_args):
    """Builds events/<id>-<version>.tar for every events/src/<id>/ and writes
    events/index.txt. Fails when an id is not ev-<name>, differs from the
    pack.js id, or the source fails verify_pack.py."""
    if not os.path.isdir(EVENTS_SRC):
        print("build.py events: no %s" % EVENTS_SRC)
        return 1
    lines = []
    for eid in sorted(os.listdir(EVENTS_SRC)):
        src = os.path.join(EVENTS_SRC, eid)
        if not os.path.isdir(src):
            continue
        if not EVENT_ID_RX.match(eid):
            print("build.py events: %s: the folder name must match %s" % (eid, EVENT_ID_RX.pattern))
            return 1
        try:
            pack = read_wrapper(os.path.join(src, "pack.js"), PACK_PREFIX)
        except (OSError, ValueError) as e:
            print("build.py events: %s: %s" % (eid, e))
            return 1
        if pack.get("id") != eid:
            print("build.py events: %s: pack.js id is %r" % (eid, pack.get("id")))
            return 1
        ver = pack.get("version")
        if not (isinstance(ver, list) and len(ver) == 3 and all(isinstance(v, int) and v >= 0 for v in ver)):
            print("build.py events: %s: bad version %r" % (eid, ver))
            return 1
        if verify_event(src) != 0:
            print("build.py events: %s fails verify_pack.py, not published" % eid)
            return 1
        version = ".".join(str(v) for v in ver)
        data = make_event_tar(src, eid)
        n_entries = len(event_files(src))
        if len(data) > EVENT_MAX_BYTES or n_entries > EVENT_MAX_ENTRIES:
            print("build.py events: %s: %d bytes, %d entries (limits %d bytes, %d entries)"
                  % (eid, len(data), n_entries, EVENT_MAX_BYTES, EVENT_MAX_ENTRIES))
            return 1
        name = "%s-%s.tar" % (eid, version)
        path = os.path.join(EVENTS, name)
        written = write_if_changed(path, data)
        old_rx = re.compile(r"^%s-[0-9]+\.[0-9]+\.[0-9]+\.tar$" % re.escape(eid))
        for nm in sorted(os.listdir(EVENTS)):
            if nm != name and old_rx.match(nm):
                os.remove(os.path.join(EVENTS, nm))
                print("removed older %s" % nm)
        digest = hashlib.sha256(data).hexdigest()
        lines.append("%s %s %s %s" % (eid, version, digest, name))
        print("OK %s (%d bytes, %d entries%s)" % (path, len(data), n_entries, "" if written else ", unchanged"))
    if len(lines) > EVENT_MAX_LINES:
        print("warning: %d events; launch.sh only reads the first %d" % (len(lines), EVENT_MAX_LINES))
    text = EVENTS_HEADER + "\n# id version sha256 file\n" + "".join(l + "\n" for l in lines)
    written = write_if_changed(EVENTS_INDEX, text.encode("utf-8"))
    print("OK %s (%d event(s)%s)" % (EVENTS_INDEX, len(lines), "" if written else ", unchanged"))
    return 0


def check_events():
    """build.py base: events/index.txt is well formed, every listed archive exists
    with the listed sha256, and every events/src/<id>/ passes verify_pack.py.
    Returns a problem list."""
    problems = []
    if not os.path.isdir(EVENTS_SRC):
        return problems
    for eid in sorted(os.listdir(EVENTS_SRC)):
        src = os.path.join(EVENTS_SRC, eid)
        if os.path.isdir(src) and verify_event(src) != 0:
            problems.append("events/src/%s fails verify_pack.py" % eid)
    try:
        with open(EVENTS_INDEX, encoding="utf-8", newline="") as f:
            rows = f.read().split("\n")
    except OSError as e:
        return problems + ["events: %s (run build.py events)" % e]
    if rows[0] != EVENTS_HEADER:
        problems.append("events/index.txt: first line is not %r" % EVENTS_HEADER)
    for row in rows[1:]:
        if not row or row.startswith("#"):
            continue
        m = EVENT_LINE_RX.match(row)
        if not m:
            problems.append("events/index.txt: bad line %r" % row)
            continue
        path = os.path.join(EVENTS, m.group(4))
        try:
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            problems.append("events/index.txt lists %s, which is missing (run build.py events)" % m.group(4))
            continue
        if digest != m.group(3):
            problems.append("events/%s: sha256 differs from events/index.txt (run build.py events)" % m.group(4))
    return problems


def read_wrapper(path, prefix):
    """Parses a data file ACEDET.addPack(<json>);\\n (or addPackText, addArt) and returns the JSON."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if not (text.startswith(prefix) and text.endswith(SUFFIX)):
        raise ValueError("%s: not of the form %s<json>%s" % (path, prefix, SUFFIX.strip()))
    return json.loads(text[len(prefix):-len(SUFFIX)])


def kpm_pack(pkg_dir, out_dir):
    """Runs the vendored kpm-helper `package pack <pkg_dir> <out_dir>` in-process.
    kpm-helper opens manifest.json in text mode, which writes CRLF on Windows;
    `open` is replaced in its globals so it writes LF exactly as on Linux. The
    vendored file itself is unchanged."""
    def lf_open(file, mode="r", *a, **kw):
        if "b" not in mode:
            kw.setdefault("encoding", "utf-8")
            if "w" in mode or "a" in mode:
                kw.setdefault("newline", "\n")
        return builtins.open(file, mode, *a, **kw)
    os.makedirs(out_dir, exist_ok=True)
    saved = sys.argv
    sys.argv = [KPM_HELPER, "package", "pack", pkg_dir, out_dir]
    try:
        runpy.run_path(KPM_HELPER, init_globals={"open": lf_open}, run_name="__main__")
    finally:
        sys.argv = saved


def kpkg_name(manifest):
    return "%s_%s_kindleany.kpkg" % (manifest["id"], ".".join(str(v) for v in manifest["version"]))


SCRIPTLET = os.path.join(PKG, "scriptlet", "acedetective.sh")
HEADER_END = "# DontUseFBInk"
MANUAL_SCRIPT = "documents/acedetective_manuale.sh"
MANUAL_BODY = """LOG="/mnt/us/acedetective/debug.log"
mkdir -p /mnt/us/acedetective/packs
{
    echo "=== Ace Detective manual launch $(date) ==="
    echo "user: $(id)"
    echo "sqlite3: $(command -v sqlite3)"
    echo "lipc-set-prop: $(command -v lipc-set-prop)"
    sh /mnt/us/acedetective/pkg/launch.sh
    echo "launch.sh exit code: $?"
} > "$LOG" 2>&1
"""
MANUAL_REQUIRED = [MANUAL_SCRIPT, "acedetective/packs/", "acedetective/pkg/launch.sh",
                   "acedetective/pkg/manifest.json", "acedetective/pkg/app/index.html"]


def manual_zip_name(manifest):
    return "%s_%s_manuale.zip" % (manifest["id"], ".".join(str(v) for v in manifest["version"]))


def scriptlet_header():
    """The lines of package/scriptlet/acedetective.sh up to and including '# DontUseFBInk' (LF)."""
    with open(SCRIPTLET, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    for i, ln in enumerate(lines):
        if ln == HEADER_END:
            return "\n".join(lines[:i + 1]) + "\n"
    raise ValueError("%s: no '%s' line" % (SCRIPTLET, HEADER_END))


def manual_pkg_files():
    """(zip name, path) for every file under package/ except scriptlet/, sorted."""
    out = []
    for dirpath, dirnames, filenames in os.walk(PKG):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for nm in filenames:
            full = os.path.join(dirpath, nm)
            rel = os.path.relpath(full, PKG).replace(os.sep, "/")
            if rel.startswith("scriptlet/"):
                continue
            out.append(("acedetective/pkg/" + rel, full))
    return sorted(out)


def build_manual_zip(manifest):
    """Writes dist/<id>_<version>_manuale.zip and returns its path; raises ValueError
    when the read-back finds a missing entry or a CR in a .sh entry."""
    out = os.path.join(DIST, manual_zip_name(manifest))
    tmp = out + ".tmp"
    script = scriptlet_header() + MANUAL_BODY
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(MANUAL_SCRIPT, script.encode("utf-8"))
        d = zipfile.ZipInfo("acedetective/packs/")
        d.external_attr = (0o40775 << 16) | 0x10
        z.writestr(d, b"")
        for name, full in manual_pkg_files():
            z.write(full, name)
    problems = []
    with zipfile.ZipFile(tmp) as z:
        names = z.namelist()
        for req in MANUAL_REQUIRED:
            if req not in names:
                problems.append("missing zip entry " + req)
        for nm in names:
            if nm.endswith(".sh") and b"\r" in z.read(nm):
                problems.append("CR in zip entry " + nm)
    if problems:
        os.remove(tmp)
        raise ValueError("; ".join(problems))
    os.replace(tmp, out)
    return out


def sh_has_cr(paths):
    bad = []
    for p in paths:
        with open(p, "rb") as f:
            if b"\r" in f.read():
                bad.append(p)
    return bad


def cmd_base(args):
    if cmd_index(args) != 0:
        return 1
    shs = glob.glob(os.path.join(PKG, "**", "*.sh"), recursive=True)
    bad = sh_has_cr(shs)
    if bad:
        print("CR found in: " + ", ".join(bad))
        return 1
    print("no CR in %d .sh files" % len(shs))
    r = subprocess.call([sys.executable, "-B", ES5CHECK, APP])
    if r != 0:
        print("es5check failed")
        return 1
    if os.path.isfile(VERIFY_PACK):
        for pack in ("core", "story"):
            r = subprocess.call([sys.executable, "-B", VERIFY_PACK, os.path.join(APP, "packs", pack),
                                 "--langs", "it,en"])
            if r != 0:
                print("verify_pack failed on packs/%s" % pack)
                return 1
    else:
        print("note: %s not found, pack verification skipped" % VERIFY_PACK)
    n = 0
    try:
        shared_art = os.path.join(APP, "art", "art.js")
        if os.path.isfile(shared_art):
            read_wrapper(shared_art, ART_PREFIX)
            n += 1
        for pack_dir in sorted(glob.glob(os.path.join(APP, "packs", "*"))):
            if not os.path.isdir(pack_dir):
                continue
            read_wrapper(os.path.join(pack_dir, "pack.js"), PACK_PREFIX)
            n += 1
            art = os.path.join(pack_dir, "art.js")
            if os.path.isfile(art):
                read_wrapper(art, ART_PREFIX)
                n += 1
            for t in sorted(glob.glob(os.path.join(pack_dir, "text.*.js"))):
                read_wrapper(t, TEXT_PREFIX)
                n += 1
    except (OSError, ValueError) as e:
        print("data file error: %s" % e)
        return 1
    print("parsed %d pack/art/text data files" % n)
    manifest_path = os.path.join(PKG, "manifest.json")
    with open(manifest_path, "rb") as f:
        before = f.read()
    manifest = json.loads(before.decode("utf-8"))
    version = ".".join(str(v) for v in manifest["version"])
    with open(os.path.join(APP, "js", "ui.js"), encoding="utf-8") as f:
        m = re.search(r"var VERSION = '([0-9.]+)';", f.read())
    if not m or m.group(1) != version:
        print("ui.js VERSION %r does not match manifest.json %s" % (m.group(1) if m else None, version))
        return 1
    print("ui.js VERSION matches manifest.json (%s)" % version)
    problems = check_app_id(manifest)
    if problems:
        print("\n".join(problems))
        return 1
    print("app id com.nardoman.%s matches config.xml and the chromebar appId" % manifest["id"])
    try:
        builder_html = assemble_builder().encode("utf-8")
        with open(BUILDER_OUT, "rb") as f:
            committed = f.read()
    except (OSError, ValueError) as e:
        print("builder: %s (run build.py builder)" % e)
        return 1
    if committed != builder_html:
        print("%s is stale: run build.py builder" % BUILDER_OUT)
        return 1
    print("builder/acedetective-builder.html is up to date")
    problems = check_events()
    if problems:
        print("\n".join(problems))
        return 1
    print("events: index.txt and its archives match, sources pass verify_pack")
    kpm_pack(PKG, DIST)
    with open(manifest_path, "rb") as f:
        after = f.read()
    if after != before:
        with open(manifest_path, "wb") as f:
            f.write(before)
        print("manifest.json was rewritten by kpm-helper with different bytes (restored); "
              "make it identical to kpm-helper's output")
        return 1
    print("manifest.json unchanged by kpm-helper")
    kpkg = os.path.join(DIST, kpkg_name(manifest))
    if not os.path.isfile(kpkg):
        print("missing " + kpkg)
        return 1
    problems = []
    lines = []
    with tarfile.open(kpkg, "r:gz") as tf:
        members = tf.getmembers()
        names = [m.name for m in members]
        for m in members:
            lines.append("%s %10d %s" % ("d" if m.isdir() else "-", m.size, m.name))
            if m.isfile() and m.name.endswith(".sh") and b"\r" in tf.extractfile(m).read():
                problems.append("CR in member " + m.name)
    for req in REQUIRED_MEMBERS:
        if req not in names:
            problems.append("missing member " + req)
    for nm in names:
        for pre in FORBIDDEN_PREFIXES:
            if nm == pre.rstrip("/") or nm.startswith(pre):
                problems.append("forbidden member " + nm)
        if "__pycache__" in nm:
            problems.append("forbidden member " + nm)
    report = args.report or os.path.join(default_scratch(), "reports")
    os.makedirs(report, exist_ok=True)
    listing = os.path.join(report, "kpkg-listing.txt")
    with open(listing, "w", encoding="utf-8", newline="\n") as f:
        f.write(os.path.basename(kpkg) + " (%d bytes, %d members)\n" % (os.path.getsize(kpkg), len(names)))
        f.write("\n".join(lines) + "\n")
    print("listing (%d members) written to %s" % (len(names), listing))
    if problems:
        print("\n".join(problems))
        return 1
    print("OK %s (%d bytes)" % (kpkg, os.path.getsize(kpkg)))
    if os.path.getsize(kpkg) > SIZE_WARN:
        print("warning: %s is larger than %d bytes" % (os.path.basename(kpkg), SIZE_WARN))
    try:
        zpath = build_manual_zip(manifest)
    except (OSError, ValueError) as e:
        print("manual zip error: %s" % e)
        return 1
    with zipfile.ZipFile(zpath) as z:
        n_entries = len(z.namelist())
    print("OK %s (%d bytes, %d entries)" % (zpath, os.path.getsize(zpath), n_entries))
    if copy_setup() != 0:
        return 1
    dst = os.path.join(DIST, "acedetective_builder_%s.html" % version)
    with open(dst, "wb") as f:
        f.write(builder_html)
    print("OK %s (%d bytes)" % (dst, len(builder_html)))
    return 0


def check_app_id(manifest):
    """The app id com.nardoman.<manifest id> must equal the config.xml widget id
    and every chromebar appId in index.html and js/ui.js (at least one)."""
    want = "com.nardoman." + manifest["id"]
    problems = []
    with open(os.path.join(APP, "config.xml"), encoding="utf-8") as f:
        m = re.search(r'<widget id="([^"]+)"', f.read())
    if not m or m.group(1) != want:
        problems.append("config.xml widget id %r is not %s" % (m.group(1) if m else None, want))
    found = 0
    for rel in ("index.html", os.path.join("js", "ui.js")):
        path = os.path.join(APP, rel)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            for v in re.findall(r"appId\s*:\s*['\"]([^'\"]+)['\"]", f.read()):
                found += 1
                if v != want:
                    problems.append("%s appId %r is not %s" % (rel, v, want))
    if not found:
        problems.append("no chromebar appId found in index.html or js/ui.js")
    return problems


def copy_setup():
    """Copies the KPM setup booklet into dist/ (checked for CR)."""
    if not os.path.isfile(KPM_SETUP):
        print("missing %s" % KPM_SETUP)
        return 1
    with open(KPM_SETUP, "rb") as f:
        if b"\r" in f.read():
            print("CR in %s" % KPM_SETUP)
            return 1
    os.makedirs(DIST, exist_ok=True)
    dst = os.path.join(DIST, os.path.basename(KPM_SETUP))
    shutil.copyfile(KPM_SETUP, dst)
    print("OK %s (%d bytes)" % (dst, os.path.getsize(dst)))
    return 0


PACK_INSTALL = """#!/bin/sh
echo "Ace Detective case pack %(id)s installed. Launch Ace Detective to play it."
exit 0
"""
PACK_UNINSTALL = """#!/bin/sh
echo "Ace Detective case pack %(id)s removed."
exit 0
"""
PACK_LAUNCH = """#!/bin/sh
exec /var/local/kmc/bin/kpm launch acedetective
"""


def cmd_pack(args):
    src = os.path.abspath(args.packdir)
    try:
        pack = read_wrapper(os.path.join(src, "pack.js"), PACK_PREFIX)
    except (OSError, ValueError) as e:
        print("pack.js: %s" % e)
        return 1
    pid = pack.get("id")
    if not isinstance(pid, str) or not re.match(r"^[a-z0-9_-]+$", pid):
        print("pack.js: invalid pack id %r" % (pid,))
        return 1
    version = pack.get("version") or [1, 0, 0]
    texts = sorted(nm for nm in os.listdir(src)
                   if nm.startswith("text.") and nm.endswith(".js") and FILE_RX.match(nm))
    name = pid
    for t in texts:
        try:
            j = read_wrapper(os.path.join(src, t), TEXT_PREFIX)
        except (OSError, ValueError) as e:
            print("%s: %s" % (t, e))
            return 1
        if j.get("lang") == "en" and j.get("name"):
            name = j["name"]
    has_art = os.path.isfile(os.path.join(src, "art.js"))
    if has_art:
        try:
            read_wrapper(os.path.join(src, "art.js"), ART_PREFIX)
        except (OSError, ValueError) as e:
            print("art.js: %s" % e)
            return 1
    art_dir = os.path.join(src, "art")
    pngs = sorted(nm for nm in os.listdir(art_dir)
                  if nm.endswith(".png") and ART_FILE_RX.match(nm) and os.path.isfile(os.path.join(art_dir, nm))) \
        if os.path.isdir(art_dir) else []
    manifest = {"manifest_version": 2, "id": "acedetective-pack-" + pid,
                "name": "Ace Detective pack: " + name,
                "author": args.author, "description": "Case pack '%s' for Ace Detective" % pid,
                "version": version, "dependencies": [{"id": "acedetective", "min": [1, 0, 0]}],
                "supported_platforms": None}
    stage = os.path.join(args.scratch or default_scratch(), "stage-" + uuid.uuid4().hex)
    try:
        content = os.path.join(stage, "acedetective-pack", pid)
        os.makedirs(content)
        for nm in ["pack.js"] + (["art.js"] if has_art else []) + texts:
            shutil.copyfile(os.path.join(src, nm), os.path.join(content, nm))
        if pngs:
            os.makedirs(os.path.join(content, "art"))
            for nm in pngs:
                shutil.copyfile(os.path.join(art_dir, nm), os.path.join(content, "art", nm))
        for nm, body in (("install.sh", PACK_INSTALL), ("uninstall.sh", PACK_UNINSTALL),
                         ("launch.sh", PACK_LAUNCH)):
            with open(os.path.join(stage, nm), "w", encoding="utf-8", newline="\n") as f:
                f.write(body % {"id": pid})
        with open(os.path.join(stage, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(manifest, indent=2))
        kpm_pack(stage, os.path.abspath(args.outdir))
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    out = os.path.join(os.path.abspath(args.outdir), kpkg_name(manifest))
    if not os.path.isfile(out):
        print("missing " + out)
        return 1
    print("OK %s (%d bytes)" % (out, os.path.getsize(out)))
    return 0


KPM_REPO = os.path.join(ROOT, "kpm")
REPO_INFO = {"id": "nardoman-acedetective", "name": "Ace Detective",
             "description": "Detective Asso / Ace Detective, a comic courtroom adventure for jailbroken Kindles"}
REPO_URL = "https://raw.githubusercontent.com/nardoman/asso-detective-kindle/main/kpm/manifest.json"


def kpkg_manifest(path):
    with tarfile.open(path, "r:*") as t:
        m = t.extractfile(t.getmember("manifest.json"))
        return json.loads(m.read().decode("utf-8"))


def cmd_repo(args):
    """Add a .kpkg (default: the current version in dist/) to the KPM repository in kpm/.

    KPM fetches the manifest from REPO_URL and resolves each artifact url
    relative to the folder of manifest.json, so kpm/ works from the raw GitHub
    URL without GitHub Pages. Artifacts already in the repository are kept; an
    artifact with the same id and version is replaced."""
    if args.kpkg:
        src = os.path.abspath(args.kpkg)
    else:
        with open(os.path.join(PKG, "manifest.json"), encoding="utf-8") as f:
            src = os.path.join(DIST, kpkg_name(json.load(f)))
    if not os.path.isfile(src):
        print("missing %s (run build.py base first)" % src)
        return 1
    m = kpkg_manifest(src)
    ver = ".".join(str(v) for v in m["version"])
    plat = "-".join(m["supported_platforms"]) if m.get("supported_platforms") else "kindleany"
    rel = "packages/%s/artifacts/%s_%s_%s.kpkg" % (m["id"], m["id"], ver, plat)
    man_path = os.path.join(KPM_REPO, "manifest.json")
    if os.path.isfile(man_path):
        with open(man_path, encoding="utf-8") as f:
            repo = json.load(f)
    else:
        repo = dict(manifest_version=2, packages={}, **REPO_INFO)
    pkg = repo["packages"].setdefault(m["id"], {"artifacts": []})
    pkg["name"], pkg["author"], pkg["description"] = m["name"], m["author"], m["description"]
    arts = [a for a in pkg["artifacts"] if a["version"] != m["version"]]
    arts.append({"url": rel, "version": m["version"], "dependencies": m.get("dependencies", []),
                 "supported_platforms": m.get("supported_platforms")})
    arts.sort(key=lambda a: a["version"])
    pkg["artifacts"] = arts
    dst = os.path.join(KPM_REPO, *rel.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    # every artifact listed must exist, with a forward-slash relative url
    for pid, p in repo["packages"].items():
        for a in p["artifacts"]:
            if "\\" in a["url"] or a["url"].startswith("/"):
                print("bad url %s" % a["url"])
                return 1
            f = os.path.join(KPM_REPO, *a["url"].split("/"))
            if not os.path.isfile(f) or kpkg_manifest(f)["version"] != a["version"]:
                print("artifact %s missing or with a different version" % a["url"])
                return 1
    with open(man_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(repo))
    base = REPO_URL.rsplit("/", 1)[0]
    print("OK %s: %s %s" % (man_path, m["id"], ver))
    print("   add-repo URL: %s" % REPO_URL)
    print("   artifact URL: %s/%s" % (base, rel))
    # the setup booklet goes into dist/ too, to be attached to the release
    return copy_setup()


def main(argv):
    ap = argparse.ArgumentParser(description="Ace Detective build tool")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("index", help="write package/app/generated/index.js")
    sub.add_parser("builder", help="assemble builder/acedetective-builder.html")
    sub.add_parser("events", help="build events/<id>-<version>.tar and events/index.txt from events/src/")
    b = sub.add_parser("base", help="check and pack the Ace Detective package into dist/")
    b.add_argument("--report", default=None, help="folder for kpkg-listing.txt")
    p = sub.add_parser("pack", help="pack a case pack folder as a KPM package")
    p.add_argument("packdir")
    p.add_argument("outdir")
    p.add_argument("--author", default="nardoman")
    p.add_argument("--scratch", default=None)
    r = sub.add_parser("repo", help="add a .kpkg to the KPM repository in kpm/")
    r.add_argument("kpkg", nargs="?", default=None, help="default: dist/acedetective_<current version>_kindleany.kpkg")
    args = ap.parse_args(argv)
    if args.cmd == "repo":
        return cmd_repo(args)
    if args.cmd == "index":
        return cmd_index(args)
    if args.cmd == "builder":
        return cmd_builder(args)
    if args.cmd == "events":
        return cmd_events(args)
    if args.cmd == "base":
        return cmd_base(args)
    if args.cmd == "pack":
        return cmd_pack(args)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
