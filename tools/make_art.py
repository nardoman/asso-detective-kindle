#!/usr/bin/env python3
"""Generate the Ace Detective art.

Usage: make_art.py [--style pixel|silhouette] [--preview | --before-after]

Draws every background, portrait, evidence icon and still at base resolution
(16 greys), saves each one as palette PNGs at scales 2-10 and writes the shared
art manifest: package/app/art/<id>@<s>.png + art.js (every built-in image), and
the sample event's own art: events/src/ev-cake/art/<id>@<s>.png + events/src/ev-cake/art.js.
It also writes the library cover (package/app/icon.png, docs/images/cover.png)
and the '# Icon:' line of package/scriptlet/acedetective.sh, and the builder
catalogue tools/builder/catalog.json (scales, the ready-made cast from
chars.CAST, every shared art item). --preview adds the
labelled contact sheets docs/images/art/sheet-*.png (scale 4; sheet-hotspots.png
outlines every hotspot, which the game never shows; the portrait sheet is split
into sheet-portraits-1.png, -2.png, ... when taller than 4000 px) and
director-expressions.png (scale 6). --before-after writes only docs/images/art/director-before-after.png
(the v1.0 director from git next to the current one; not deterministic across
checkouts, so it is not part of --preview). --style silhouette writes the same
files in the fallback style (dark shapes with white features, 3-grey
backgrounds). The output is deterministic. Exits 1 with a problem list when a
check fails. Requires Pillow and Georgia Bold.
"""
import argparse
import glob
import io
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import bgs, chars, cover, items, stills  # noqa: E402
from art.pix import SCALES, check_png, write_bytes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "package", "app")
SHARED_DIR = os.path.join(APP, "art")
ICON = os.path.join(APP, "icon.png")
SCRIPTLET = os.path.join(ROOT, "package", "scriptlet", "acedetective.sh")
DOCS = os.path.join(ROOT, "docs", "images")
DOC_COVER = os.path.join(DOCS, "cover.png")
SHEETS = os.path.join(DOCS, "art")
FONT = cover.FONT
PREVIEW_SCALE = 4
MIN_SPOT = 8
MAX_SPOT_Y = 80          # the text box may cover the bottom 15 rows (30 when the bar wraps)
EXPR_SCALE = 6
BEFORE_AFTER_REV = "0aec2ff"
CATALOG = os.path.join(ROOT, "tools", "builder", "catalog.json")
TEXT_PACKS = ("core", "story")   # packs whose text chars names must equal chars.CAST
EVENT_ID = "ev-cake"             # the sample event: its pack art goes to events/src/ev-cake/art/
EVENT_DIR = os.path.join(ROOT, "events", "src", EVENT_ID)
EVENT_ART = os.path.join(EVENT_DIR, "art")

EXPECTED_PORTRAITS = {
    "ace": ["normal", "confident", "sweat", "point"],
    "judge": ["normal", "surprised", "stern", "sleepy"],
    "student": ["normal", "blush", "happy", "cry"],
    "custodian": ["normal", "smug", "sweat", "breakdown"],
    "director": ["normal", "shush", "angry", "sad"],
    "prosecutor": ["normal", "dramatic", "sweat", "faint"],
    "singer": ["normal", "nervous", "sing", "happy"],
    "tenor": ["normal", "proud", "sweat", "shock"],
    "stagemanager": ["normal", "stressed", "laugh", "angry"],
    "prompter": ["normal", "smug", "sweat", "breakdown"],
}
EXPECTED_ITEMS = ["ev_autopsy", "ev_scarf", "ev_list", "ev_receipt", "ev_blackout", "ev_badgelog",
                  "ev_text", "ev_owl",
                  "ev_report", "ev_sheet", "ev_selfie", "ev_intercom", "ev_trapdoor", "ev_button",
                  "ev_letter", "ev_promptbook"]
MAX_SHEET_H = 4000       # taller portrait sheets are split into sheet-portraits-1.png, -2.png, ...
SHOUTS = {
    "st_ace": ("ASSO NELLA MANICA!", "ACE UP MY SLEEVE!"),
    "st_protest": ("PROTESTO!", "I PROTEST!"),
    "st_verdict": ("NON COLPEVOLE", "NOT GUILTY"),
}


def build_all(style):
    """[(id, kind, canvas)] in a fixed order."""
    out = []
    for name, fn in bgs.SHARED.items():
        out.append((name, "bg", fn()))
    for pid, char, expr in chars.portraits():
        out.append((pid, "portrait", chars.build(char, expr, style)))
    for name in items.ITEMS:
        out.append((name, "item", items.build(name, style)))
    for name in stills.STILLS:
        out.append((name, "still", stills.build(name, style)))
    if style == "silhouette":
        for _, kind, cv in out:
            if kind == "bg":
                cv.reduce([0, 8, 15])
    return out


def build_event(style):
    """[(id, kind, canvas)] of the sample event's pack art."""
    out = [(name, "bg", fn()) for name, fn in bgs.EVENT.items()]
    out += [(name, "item", items.build(name, style)) for name in items.EVENT_ITEMS]
    if style == "silhouette":
        for _, kind, cv in out:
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
    for name in EXPECTED_ITEMS + list(bgs.SHARED) + list(stills.STILLS):
        if name not in ids:
            problems.append("missing art " + name)
    sizes = {"bg": (150, 100), "portrait": (64, 88), "item": (24, 24), "still": (150, 200)}
    for name, kind, cv in art:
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
            if y > MAX_SPOT_Y:
                problems.append("%s: spot %s starts at row %d, below row %d (the text box may cover it)"
                                % (name, sname, y, MAX_SPOT_Y))
        for i, (a, ra) in enumerate(rects):
            for b, rb in rects[i + 1:]:
                if ra[0] <= rb[0] + rb[2] and rb[0] <= ra[0] + ra[2] and \
                        ra[1] <= rb[1] + rb[3] and rb[1] <= ra[1] + ra[3]:
                    problems.append("%s: spots %s and %s overlap or touch" % (name, a, b))
    for char in chars.DISTINCT:
        problems += check_distinct(char)
    problems += check_cast()
    return problems


def check_cast():
    """Every portrait character has a CAST entry, and every CAST name equals the
    chars name the built-in packs' text files give it."""
    problems = []
    for char in chars.CHARS:
        if char not in chars.CAST:
            problems.append("character %s has portraits but no CAST entry in chars.py" % char)
    for char in chars.CAST:
        if char not in chars.CHARS:
            problems.append("CAST entry %s has no portraits" % char)
    for pack in TEXT_PACKS:
        for path in sorted(glob.glob(os.path.join(APP, "packs", pack, "text.*.js"))):
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
            pre, suf = "ACEDET.addPackText(", ");\n"
            if not (text.startswith(pre) and text.endswith(suf)):
                problems.append("%s: not a text data file" % path)
                continue
            data = json.loads(text[len(pre):-len(suf)])
            lang = data.get("lang")
            for cid, c in sorted((data.get("cases") or {}).items()):
                for char, name in sorted((c.get("chars") or {}).items()):
                    cast = chars.CAST.get(char)
                    if cast and cast["names"].get(lang) != name:
                        problems.append("CAST %s name %s is %r, packs/%s/%s case %s says %r"
                                        % (char, lang, cast["names"].get(lang), pack,
                                           os.path.basename(path), cid, name))
    return problems


def write_catalog(art):
    """tools/builder/catalog.json: the scales, the ready-made cast and every shared art item."""
    kinds = {"bg": "bg", "portrait": "portrait", "item": "icon", "still": "still"}
    cat = {"scales": SCALES, "chars": {}, "art": {}}
    for char, c in chars.CAST.items():
        cat["chars"][char] = {"role": c["role"], "seat": c["seat"], "names": dict(c["names"]),
                              "x": list(chars.CHARS[char]["expr"])}
    for name, kind, cv in art:
        it = {"kind": kinds[kind], "w": cv.w, "h": cv.h}
        if cv.spots:
            it["spots"] = {k: list(v) for k, v in cv.spots.items()}
        cat["art"][name] = it
    text = json.dumps(cat, sort_keys=True) + "\n"
    os.makedirs(os.path.dirname(CATALOG), exist_ok=True)
    write_bytes(CATALOG, text.encode("utf-8"))
    return CATALOG


def check_distinct(char):
    """The expressions of char must use pairwise different eye and mouth stamps."""
    problems = []
    exprs = chars.CHARS[char]["expr"]
    for part in ("eyes", "mouth"):
        seen = {}
        for e, spec in exprs.items():
            if spec[part] in seen:
                problems.append("p_%s: expressions %s and %s share the %s stamp %r"
                                % (char, seen[spec[part]], e, part, spec[part]))
            else:
                seen[spec[part]] = e
    return problems


def manifest_item(cv):
    it = {"w": cv.w, "h": cv.h}
    if cv.spots:
        it["spots"] = dict(cv.spots)
    return it


def write_manifest(path, obj):
    text = "ACEDET.addArt(" + json.dumps(obj, sort_keys=True) + ");\n"
    write_bytes(path, text.encode("utf-8"))


def write_art(art, out_dir=SHARED_DIR, pack=None):
    """Writes every scale of art into out_dir, removes stale PNGs there and
    writes out_dir/art.js (with "pack" when it is a pack's own art)."""
    problems = []
    keep = set()
    items_ = {}
    n = 0
    os.makedirs(out_dir, exist_ok=True)
    for name, kind, cv in art:
        paths = cv.save_scales(name, out_dir, SCALES)
        for s, p in zip(SCALES, paths):
            keep.add(os.path.basename(p))
            problems += check_png(p, cv.w, cv.h, s)
            n += 1
        items_[name] = manifest_item(cv)
    for nm in sorted(os.listdir(out_dir)):
        if nm.endswith(".png") and nm not in keep:
            os.remove(os.path.join(out_dir, nm))
            print("removed stale %s" % os.path.join(out_dir, nm))
    manifest = {"dir": "art/", "scales": SCALES, "items": items_}
    if pack:
        manifest["pack"] = pack
        path = os.path.join(os.path.dirname(out_dir), "art.js")
    else:
        path = os.path.join(out_dir, "art.js")
    write_manifest(path, manifest)
    return n, problems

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
    bg_ids = list(bgs.SHARED)
    out.append(("sheet-backgrounds.png", grid([(n, by_id[n][2].preview(s)) for n in bg_ids], 3)))
    spot_ids = [n for n in bg_ids if by_id[n][2].spots]
    out.append(("sheet-hotspots.png", grid([(n, bg_tile(by_id[n][2])) for n in spot_ids], 3)))
    tiles = [(e, by_id["p_director_" + e][2].preview(EXPR_SCALE)) for e in EXPECTED_PORTRAITS["director"]]
    out.append(("director-expressions.png", grid(tiles, 4)))
    by_char = {}
    for pid, char, expr in chars.portraits():
        by_char.setdefault(char, []).append((pid, by_id[pid][2].preview(s)))
    whole = grid([t for c in by_char for t in by_char[c]], 4)
    stale = []
    if whole.size[1] <= MAX_SHEET_H:
        out.append(("sheet-portraits.png", whole))
        stale.append("sheet-portraits-*.png")
    else:
        # one character per row; split into the fewest sheets that each fit
        names = list(by_char)
        n = 1
        while True:
            per = (len(names) + n - 1) // n
            parts = [names[i:i + per] for i in range(0, len(names), per)]
            sheets_ = [grid([t for c in p for t in by_char[c]], 4) for p in parts]
            if all(im.size[1] <= MAX_SHEET_H for im in sheets_) or per == 1:
                break
            n += 1
        for i, im in enumerate(sheets_):
            out.append(("sheet-portraits-%d.png" % (i + 1), im))
        stale.append("sheet-portraits.png")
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
    written = set(name for name, _ in out)
    for pattern in stale:
        for path in glob.glob(os.path.join(SHEETS, pattern)):
            if os.path.basename(path) not in written:
                os.remove(path)
                print("removed stale %s" % path)
    paths = []
    for name, im in out:
        path = os.path.join(SHEETS, name)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        write_bytes(path, buf.getvalue())
        paths.append(path)
    return paths


def write_before_after(art):
    """docs/images/art/director-before-after.png: row 1 the v1.0 director portraits
    (read from git at BEFORE_AFTER_REV), row 2 the current ones, at EXPR_SCALE."""
    by_id = {a[0]: a for a in art}
    tiles, after = [], []
    for e in EXPECTED_PORTRAITS["director"]:
        rel = "package/app/packs/core/art/p_director_%s@%d.png" % (e, EXPR_SCALE)
        r = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (BEFORE_AFTER_REV, rel)],
                           stdin=subprocess.DEVNULL, capture_output=True)
        if r.returncode != 0:
            return None, ["git show %s:%s failed: %s" % (BEFORE_AFTER_REV, rel, r.stderr.decode("utf-8", "replace").strip())]
        old = Image.open(io.BytesIO(r.stdout)).convert("RGBA")
        bg = Image.new("RGBA", old.size, (238, 238, 238, 255))
        bg.alpha_composite(old)
        tiles.append(("%s (v1.0)" % e, bg.convert("L")))
        after.append(("%s (v1.1)" % e, by_id["p_director_" + e][2].preview(EXPR_SCALE)))
    os.makedirs(SHEETS, exist_ok=True)
    path = os.path.join(SHEETS, "director-before-after.png")
    buf = io.BytesIO()
    grid(tiles + after, 4).save(buf, "PNG", optimize=True)
    write_bytes(path, buf.getvalue())
    return path, []


def main(argv):
    ap = argparse.ArgumentParser(description="Generate the Ace Detective art")
    ap.add_argument("--style", choices=["pixel", "silhouette"], default="pixel")
    ap.add_argument("--preview", action="store_true", help="also write docs/images/art/sheet-*.png")
    ap.add_argument("--before-after", action="store_true",
                    help="only write docs/images/art/director-before-after.png (v1.0 from git %s)"
                    % BEFORE_AFTER_REV)
    args = ap.parse_args(argv)
    art = build_all(args.style)
    if args.before_after:
        path, problems = write_before_after(art)
        if problems:
            print("make_art: %d problem(s)" % len(problems))
            print("\n".join(problems))
            return 1
        print("wrote " + path)
        return 0
    event_art = build_event(args.style)
    problems = check_all(art + event_art)
    if problems:
        print("make_art: %d problem(s)" % len(problems))
        print("\n".join(problems))
        return 1
    n, problems = write_art(art)
    n_ev, ev_problems = write_art(event_art, EVENT_ART, EVENT_ID)
    problems += ev_problems
    catalog = write_catalog(art)
    by_id = {a[0]: a for a in art}
    problems += write_cover(by_id["st_title"][2])
    sheets = write_sheets(art) if args.preview else []
    if problems:
        print("make_art: %d problem(s)" % len(problems))
        print("\n".join(problems))
        return 1
    print("make_art (%s): %d images x %d scales = %d files in %s"
          % (args.style, len(art), len(SCALES), n, SHARED_DIR))
    print("make_art (%s): event %s: %d images x %d scales = %d files in %s"
          % (args.style, EVENT_ID, len(event_art), len(SCALES), n_ev, EVENT_ART))
    print("wrote %s (%d characters)" % (catalog, len(chars.CAST)))
    if sheets:
        print("plus %d sheets:" % len(sheets))
        for p in sheets:
            print("  " + p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
