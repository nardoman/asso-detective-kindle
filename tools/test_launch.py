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
  5. checks that the kpkg's manifest.json has the version of package/manifest.json.
The scratch folder is --scratch, else $ACEDET_SCRATCH, else %TEMP%/acedet-launch.
Prints 'test_launch: OK' and exits 0, or prints the problems and exits 1.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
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
    if problems:
        print("\n".join(problems))
        print("test_launch: FAILED")
        return 1
    print("test_launch: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
