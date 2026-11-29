#!/usr/bin/env python3
"""Generate the Ace Detective art.

Usage: make_art.py [--style pixel|silhouette] [--preview]

Draws every background, portrait, evidence icon and still at base resolution
(16 greys), saves each one as palette PNGs at scales 2-8 and writes the art
manifests:
  package/app/art/<id>@<s>.png + art.js            shared: courtroom, Ace, judge, stills
  package/app/packs/core/art/<id>@<s>.png + art.js case 1: locations, cast, evidence
It also writes the library cover (package/app/icon.png, docs/images/cover.png)
and the '# Icon:' line of package/scriptlet/acedetective.sh. --preview adds the
labelled contact sheets docs/images/art/sheet-*.png (scale 4). --style
silhouette writes the same files in the fallback style (dark shapes with white
features, 3-grey backgrounds). The output is deterministic. Exits 1 with a
problem list when a check fails. Requires Pillow and Georgia Bold.
"""
import argparse
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import bgs, chars, cover, items, stills  # noqa: E402
from art.pix import SCALES, check_png, write_bytes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "package", "app")
SHARED_DIR = os.path.join(APP, "art")
PACK_ID = "core"
PACK_DIR = os.path.join(APP, "packs", PACK_ID)
PACK_ART = os.path.join(PACK_DIR, "art")
ICON = os.path.join(APP, "icon.png")
SCRIPTLET = os.path.join(ROOT, "package", "scriptlet", "acedetective.sh")
DOCS = os.path.join(ROOT, "docs", "images")
DOC_COVER = os.path.join(DOCS, "cover.png")
SHEETS = os.path.join(DOCS, "art")
FONT = cover.FONT
PREVIEW_SCALE = 4
MIN_SPOT = 8

EXPECTED_PORTRAITS = {
    "ace": ["normal", "confident", "sweat", "point"],
    "judge": ["normal", "surprised", "stern", "sleepy"],
    "student": ["normal", "blush", "happy", "cry"],
    "custodian": ["normal", "smug", "sweat", "breakdown"],
    "director": ["normal", "shush", "angry", "sad"],
    "prosecutor": ["normal", "dramatic", "sweat", "faint"],
}
EXPECTED_ITEMS = ["ev_autopsy", "ev_scarf", "ev_list", "ev_receipt", "ev_blackout", "ev_badgelog",
                  "ev_text", "ev_owl"]
SHOUTS = {
    "st_ace": ("ASSO NELLA MANICA!", "ACE UP MY SLEEVE!"),
    "st_protest": ("PROTESTO!", "I PROTEST!"),
    "st_verdict": ("NON COLPEVOLE", "NOT GUILTY"),
}


def build_all(style):
    """[(id, kind, canvas, shared?)] in a fixed order."""
    out = []
    for name, fn in bgs.SHARED.items():
        out.append((name, "bg", fn(), True))
    for name, fn in bgs.PACK.items():
        out.append((name, "bg", fn(), False))
    for pid, char, expr in chars.portraits():
        out.append((pid, "portrait", chars.build(char, expr, style), char in chars.SHARED))
    for name in items.ITEMS:
        out.append((name, "item", items.build(name, style), False))
    for name in stills.STILLS:
        out.append((name, "still", stills.build(name, style), True))
    if style == "silhouette":
        for _, kind, cv, _ in out:
            if kind == "bg":
                cv.reduce([0, 8, 15])
    return out


def check_all(art):
    problems = []
    ids = [a[0] for a in art]
    if len(set(ids)) != len(ids):
        problems.append("duplicate art ids")
    for char, exprs in EXPECTED_PORTRAITS.items():
        for e in exprs:
            if "p_%s_%s" % (char, e) not in ids:
                problems.append("missing portrait p_%s_%s" % (char, e))
    for name in EXPECTED_ITEMS + list(bgs.SHARED) + list(bgs.PACK) + list(stills.STILLS):
        if name not in ids:
            problems.append("missing art " + name)
    sizes = {"bg": (150, 100), "portrait": (64, 88), "item": (24, 24), "still": (150, 200)}
    for name, kind, cv, _ in art:
        if (cv.w, cv.h) != sizes[kind]:
            problems.append("%s: size %dx%d, expected %dx%d" % ((name, cv.w, cv.h) + sizes[kind]))
        bad = cv.bad_values()
        if bad:
            problems.append("%s: grey values outside the 16 greys: %s" % (name, bad[:8]))
        want = bgs.SPOTS.get(name, [])
        if sorted(cv.spots) != sorted(want):
            problems.append("%s: spots %s, expected %s" % (name, sorted(cv.spots), sorted(want)))
        rects = sorted(cv.spots.items())
        for sname, (x, y, w, h) in rects:
            if w < MIN_SPOT or h < MIN_SPOT:
                problems.append("%s: spot %s is %dx%d, smaller than %d" % (name, sname, w, h, MIN_SPOT))
            if x < 0 or y < 0 or x + w > cv.w or y + h > cv.h:
                problems.append("%s: spot %s %s is outside the canvas" % (name, sname, [x, y, w, h]))
        for i, (a, ra) in enumerate(rects):
            for b, rb in rects[i + 1:]:
                if ra[0] <= rb[0] + rb[2] and rb[0] <= ra[0] + ra[2] and \
                        ra[1] <= rb[1] + rb[3] and rb[1] <= ra[1] + ra[3]:
                    problems.append("%s: spots %s and %s overlap or touch" % (name, a, b))
    return problems


def manifest_item(cv):
    it = {"w": cv.w, "h": cv.h}
    if cv.spots:
        it["spots"] = dict(cv.spots)
    return it


def write_manifest(path, obj):
    text = "ACEDET.addArt(" + json.dumps(obj, sort_keys=True) + ");\n"
    write_bytes(path, text.encode("utf-8"))


def write_art(art):
    problems = []
    keep = {SHARED_DIR: set(), PACK_ART: set()}
    shared_items, pack_items = {}, {}
    n = 0
    for name, kind, cv, shared in art:
        out_dir = SHARED_DIR if shared else PACK_ART
        paths = cv.save_scales(name, out_dir, SCALES)
        for s, p in zip(SCALES, paths):
            keep[out_dir].add(os.path.basename(p))
            problems += check_png(p, cv.w, cv.h, s)
            n += 1
        (shared_items if shared else pack_items)[name] = manifest_item(cv)
    for d, names in keep.items():
        for nm in sorted(os.listdir(d)):
            if nm.endswith(".png") and nm not in names:
                os.remove(os.path.join(d, nm))
                print("removed stale %s" % os.path.join(d, nm))
    write_manifest(os.path.join(SHARED_DIR, "art.js"),
                   {"dir": "art/", "scales": SCALES, "items": shared_items})
    write_manifest(os.path.join(PACK_DIR, "art.js"),
                   {"pack": PACK_ID, "dir": "art/", "scales": SCALES, "items": pack_items})
    return n, len(shared_items), len(pack_items), problems


def write_cover(title):
    img = cover.draw_cover(title)
    data = cover.png_bytes(img)
    for path in (ICON, DOC_COVER):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_bytes(path, data)
    if not cover.write_icon_line(SCRIPTLET, data):
        return ["no '# Icon:' line in " + SCRIPTLET]
    print("wrote %s and %s (%d bytes) and the icon line of %s" % (ICON, DOC_COVER, len(data), SCRIPTLET))
    return []


# ---- contact sheets ----
def font(size):
    return ImageFont.truetype(FONT, size)


def grid(tiles, cols, label_h=34, margin=20, bg=238):
    """tiles: [(label, "L" image)]; returns one "L" image with labels above each tile."""
    tw = max(t[1].size[0] for t in tiles)
    th = max(t[1].size[1] for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("L", (margin + cols * (tw + margin), margin + rows * (th + label_h + margin)), bg)
    d = ImageDraw.Draw(sheet)
    f = font(22)
    for i, (label, im) in enumerate(tiles):
        x = margin + (i % cols) * (tw + margin)
        y = margin + (i // cols) * (th + label_h + margin)
        d.text((x, y + 2), label, font=f, fill=0)
        sheet.paste(im, (x, y + label_h))
        d.rectangle([x - 1, y + label_h - 1, x + im.size[0], y + label_h + im.size[1]], outline=0)
    return sheet


def bg_tile(cv):
    s = PREVIEW_SCALE
    im = cv.preview(s)
    d = ImageDraw.Draw(im)
    f = font(18)
    for name, (x, y, w, h) in sorted(cv.spots.items()):
        box = [x * s, y * s, (x + w) * s - 1, (y + h) * s - 1]
        d.rectangle(box, outline=0, width=3)
        d.rectangle([box[0] + 3, box[1] + 3, box[2] - 3, box[3] - 3], outline=255, width=1)
        tb = d.textbbox((0, 0), name, font=f)
        lx, ly = min(box[0] + 5, im.size[0] - (tb[2] - tb[0]) - 6), box[1] + 5
        d.rectangle([lx - 2, ly - 2, lx + tb[2] - tb[0] + 3, ly + tb[3] + 2], fill=255, outline=0)
        d.text((lx - tb[0], ly), name, font=f, fill=0)
    return im


def shout(im, text):
    """Draws the shout box as the UI shows it: white box, thick black border,
    bold text, rotated by -6 degrees (CSS), centred just above the middle."""
    W_, H_ = im.size
    d0 = ImageDraw.Draw(im)
    size = 60
    while True:
        f = font(size)
        tb = d0.textbbox((0, 0), text, font=f)
        if tb[2] - tb[0] <= W_ - 120 or size <= 20:
            break
        size -= 2
    pad = 18
    bw, bh = tb[2] - tb[0] + 2 * pad, tb[3] - tb[1] + 2 * pad
    box = Image.new("L", (bw, bh), 255)
    d = ImageDraw.Draw(box)
    d.rectangle([0, 0, bw - 1, bh - 1], outline=0, width=8)
    d.text((pad - tb[0], pad - tb[1]), text, font=f, fill=0)
    mask = Image.new("L", (bw, bh), 255)
    box = box.rotate(6, resample=Image.BICUBIC, expand=True, fillcolor=255)
    mask = mask.rotate(6, resample=Image.BICUBIC, expand=True, fillcolor=0)
    im.paste(box, ((W_ - box.size[0]) // 2, H_ * 12 // 25 - box.size[1] // 2), mask)
    return im


def write_sheets(art):
    os.makedirs(SHEETS, exist_ok=True)
    by_id = {a[0]: a for a in art}
    s = PREVIEW_SCALE
    out = []
    bg_ids = list(bgs.SHARED) + list(bgs.PACK)
    sheet = grid([(n, bg_tile(by_id[n][2])) for n in bg_ids], 3)
    out.append(("sheet-backgrounds.png", sheet))
    tiles = []
    for pid, char, expr in chars.portraits():
        tiles.append((pid, by_id[pid][2].preview(s)))
    out.append(("sheet-portraits.png", grid(tiles, 4)))
    tiles = []
    for n in items.ITEMS:
        im = Image.new("L", (240, 120), 238)
        im.paste(by_id[n][2].preview(s), (72, 12))
        tiles.append((n, im))
    out.append(("sheet-items.png", grid(tiles, 4)))
    tiles = []
    for lang in (0, 1):
        for n in ("st_ace", "st_protest", "st_verdict"):
            im = shout(by_id[n][2].preview(s), SHOUTS[n][lang])
            tiles.append(("%s (%s)" % (n, "it" if lang == 0 else "en"), im))
        if lang == 0:
            tiles.append(("st_title", by_id["st_title"][2].preview(s)))
        else:
            tiles.append(("cover.png", Image.open(DOC_COVER).convert("L")))
    out.append(("sheet-stills.png", grid(tiles, 4)))
    paths = []
    for name, im in out:
        path = os.path.join(SHEETS, name)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        write_bytes(path, buf.getvalue())
        paths.append(path)
    return paths


def main(argv):
    ap = argparse.ArgumentParser(description="Generate the Ace Detective art")
    ap.add_argument("--style", choices=["pixel", "silhouette"], default="pixel")
    ap.add_argument("--preview", action="store_true", help="also write docs/images/art/sheet-*.png")
    args = ap.parse_args(argv)
    art = build_all(args.style)
    problems = check_all(art)
    if problems:
        print("make_art: %d problem(s)" % len(problems))
        print("\n".join(problems))
        return 1
    n, n_shared, n_pack, problems = write_art(art)
    by_id = {a[0]: a for a in art}
    problems += write_cover(by_id["st_title"][2])
    sheets = write_sheets(art) if args.preview else []
    if problems:
        print("make_art: %d problem(s)" % len(problems))
        print("\n".join(problems))
        return 1
    print("make_art (%s): %d images x %d scales = %d files (%d shared, %d in pack %s)"
          % (args.style, len(art), len(SCALES), n, n_shared, n_pack, PACK_ID))
    if sheets:
        print("plus %d sheets:" % len(sheets))
        for p in sheets:
            print("  " + p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
