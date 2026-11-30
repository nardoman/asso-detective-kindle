"""Pixel canvas for the Ace Detective art generator.

A Canvas is a Pillow "L" image at base resolution plus an "L" mask (255 =
opaque). Colours are grey indices 0..15 and are stored as index * 17, so every
pixel is one of the 16 e-ink greys 0x00, 0x11, ..., 0xFF. Pillow's ImageDraw
does not antialias on "L" images, so shapes are pixel-exact. Coordinates are
inclusive pixel boxes unless a function says (x, y, w, h).
"""
import io
import os
import time

from PIL import Image, ImageChops, ImageDraw

GREYS = [i * 17 for i in range(16)]
TRANSPARENT = 16
SCALES = [2, 3, 4, 5, 6, 7, 8, 9, 10]
K, W = 0, 15


def v(c):
    if not isinstance(c, int) or not 0 <= c <= 15:
        raise ValueError("grey index out of range: %r" % (c,))
    return c * 17


class Rng:
    """Small deterministic LCG, so the art never depends on Python's random."""

    def __init__(self, seed):
        self.s = (seed * 2654435761 + 12345) & 0xFFFFFFFF

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s >> 8

    def randint(self, a, b):
        return a + self.next() % (b - a + 1)


class Canvas:
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.transparent = bg is None
        self.img = Image.new("L", (w, h), 255 if bg is None else v(bg))
        self.mask = Image.new("L", (w, h), 0 if bg is None else 255)
        self.d = ImageDraw.Draw(self.img)
        self.m = ImageDraw.Draw(self.mask)
        self.spots = {}
        self.face = None  # (x, y, rows, palette) of the expression stamp, for silhouettes

    # ---- primitives (colours are grey indices; None = not drawn) ----
    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), v(c))
            self.mask.putpixel((x, y), 255)

    def rect(self, x, y, w, h, fill=None, outline=None):
        """Rectangle at (x, y) of size w x h."""
        if w <= 0 or h <= 0:
            return
        box = [x, y, x + w - 1, y + h - 1]
        self.d.rectangle(box, fill=None if fill is None else v(fill),
                         outline=None if outline is None else v(outline))
        self.m.rectangle(box, fill=255 if fill is not None else None,
                         outline=255 if outline is not None else None)

    def line(self, pts, c, width=1):
        self.d.line(pts, fill=v(c), width=width)
        self.m.line(pts, fill=255, width=width)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None):
        box = [x0, y0, x1, y1]
        self.d.ellipse(box, fill=None if fill is None else v(fill),
                       outline=None if outline is None else v(outline))
        self.m.ellipse(box, fill=255 if fill is not None else None,
                       outline=255 if outline is not None else None)

    def poly(self, pts, fill=None, outline=None):
        self.d.polygon(pts, fill=None if fill is None else v(fill),
                       outline=None if outline is None else v(outline))
        self.m.polygon(pts, fill=255 if fill is not None else None,
                       outline=255 if outline is not None else None)

    def pattern_fill(self, x, y, w, h, rows, only_opaque=False):
        """Tiles the pattern rows (lists of grey indices) over (x, y, w, h)."""
        ph, pw = len(rows), len(rows[0])
        for j in range(max(0, y), min(self.h, y + h)):
            for i in range(max(0, x), min(self.w, x + w)):
                if only_opaque and self.mask.getpixel((i, j)) == 0:
                    continue
                self.px(i, j, rows[(j - y) % ph][(i - x) % pw])

    def stamp(self, x, y, rows, palette, mirror=False):
        """Draws ASCII art: each char maps through palette to a grey index;
        '.' and ' ' are skipped. mirror flips the rows horizontally."""
        width = len(rows[0])
        for r in rows:
            if len(r) != width:
                raise ValueError("stamp rows of different widths: %r" % (rows,))
        for j, r in enumerate(rows):
            if mirror:
                r = r[::-1]
            for i, ch in enumerate(r):
                if ch in ". ":
                    continue
                if ch not in palette:
                    raise ValueError("stamp char %r not in palette" % ch)
                c = palette[ch]
                if c is not None:
                    self.px(x + i, y + j, c)

    def mirror(self):
        """Copies the left half onto the right half, mirrored (symmetric sprites)."""
        half = self.w // 2
        for im in (self.img, self.mask):
            left = im.crop((0, 0, half, self.h)).transpose(Image.FLIP_LEFT_RIGHT)
            im.paste(left, (self.w - half, 0))

    def outline(self, c=K):
        """Adds a 1 px outline of grey c around the opaque area (4-neighbour)."""
        grown = Image.new("L", (self.w, self.h), 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = Image.new("L", (self.w, self.h), 0)
            shifted.paste(self.mask, (dx, dy))
            grown = ImageChops.lighter(grown, shifted)
        ring = ImageChops.subtract(grown, self.mask)
        self.img.paste(v(c), mask=ring)
        self.mask = ImageChops.lighter(self.mask, grown)
        self.m = ImageDraw.Draw(self.mask)

    def paste(self, other, x, y):
        """Draws another canvas onto this one at (x, y), through its mask."""
        self.img.paste(other.img, (x, y), other.mask)
        self.mask.paste(255, (x, y, x + other.w, y + other.h), other.mask)

    def scaled(self, k):
        """A new canvas k times larger (nearest neighbour)."""
        c = Canvas(self.w * k, self.h * k)
        c.transparent = self.transparent
        c.img = self.img.resize((self.w * k, self.h * k), Image.NEAREST)
        c.mask = self.mask.resize((self.w * k, self.h * k), Image.NEAREST)
        c.d = ImageDraw.Draw(c.img)
        c.m = ImageDraw.Draw(c.mask)
        return c

    def pattern_inside(self, rows, keep=(K,)):
        """Re-colours every opaque pixel whose grey is not in keep with the tiled
        pattern rows (used to stripe or texture a shape drawn alone on a sprite)."""
        kept = set(v(c) for c in keep)
        ph, pw = len(rows), len(rows[0])
        for j in range(self.h):
            for i in range(self.w):
                if self.mask.getpixel((i, j)) and self.img.getpixel((i, j)) not in kept:
                    self.img.putpixel((i, j), v(rows[j % ph][i % pw]))

    def spot(self, name, x, y, w, h):
        """Records a hotspot rectangle (base pixels) drawn by the caller."""
        if name in self.spots:
            raise ValueError("spot %s recorded twice" % name)
        self.spots[name] = [x, y, w, h]

    # ---- styles and output ----
    def reduce(self, levels):
        """Maps every grey to the nearest of the given grey indices."""
        vals = [v(c) for c in levels]
        lut = [min(vals, key=lambda q: (abs(q - p), q)) for p in range(256)]
        self.img = self.img.point(lut)
        self.d = ImageDraw.Draw(self.img)

    def bad_values(self):
        """Grey values present in the image that are not one of the 16 greys."""
        hist = self.img.histogram()
        return [p for p in range(256) if hist[p] and p % 17]

    def to_p(self):
        idx = self.img.point(lambda p: p // 17)
        if self.transparent:
            idx = Image.composite(idx, Image.new("L", idx.size, TRANSPARENT), self.mask)
        p = Image.frombytes("P", idx.size, idx.tobytes())
        pal = []
        for g in GREYS:
            pal += [g, g, g]
        if self.transparent:
            pal += [255, 255, 255]  # transparent index 16; white, so it is still a valid grey
        p.putpalette(pal)
        return p

    def save_scales(self, name, out_dir, scales=SCALES):
        """Writes <out_dir>/<name>@<s>.png for every scale; returns the paths."""
        p = self.to_p()
        os.makedirs(out_dir, exist_ok=True)
        paths = []
        for s in scales:
            im = p.resize((self.w * s, self.h * s), Image.NEAREST)
            path = os.path.join(out_dir, "%s@%d.png" % (name, s))
            buf = io.BytesIO()
            if self.transparent:
                im.save(buf, "PNG", optimize=True, transparency=TRANSPARENT)
            else:
                im.save(buf, "PNG", optimize=True)
            write_bytes(path, buf.getvalue())
            paths.append(path)
        return paths

    def preview(self, s, bg=14):
        """An "L" image of the canvas at scale s, transparent pixels shown as grey bg."""
        im = Image.new("L", (self.w, self.h), v(bg))
        im.paste(self.img, (0, 0), self.mask)
        return im.resize((self.w * s, self.h * s), Image.NEAREST)


def write_bytes(path, data):
    """Writes data to path unless the file already holds exactly these bytes.
    On Windows a freshly written file can be locked for a moment by a scanner
    or indexer, so a PermissionError is retried for up to about 5 seconds."""
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    except OSError:
        pass
    for attempt in range(50):
        try:
            with open(path, "wb") as f:
                f.write(data)
            return True
        except PermissionError:
            if attempt == 49:
                raise
            time.sleep(0.1)


def check_png(path, w, h, s):
    """Problems with a saved art PNG: size, mode and palette entries in use."""
    out = []
    with Image.open(path) as im:
        im.load()
        if im.size != (w * s, h * s):
            out.append("%s: size %s, expected %dx%d" % (path, im.size, w * s, h * s))
        if im.mode != "P":
            out.append("%s: mode %s, expected P" % (path, im.mode))
            return out
        pal = im.getpalette() or []
        hist = im.histogram()
        for i, n in enumerate(hist):
            if not n:
                continue
            rgb = pal[3 * i:3 * i + 3]
            if len(rgb) != 3 or rgb[0] != rgb[1] or rgb[1] != rgb[2] or rgb[0] not in GREYS:
                out.append("%s: palette entry %d = %r is not one of the 16 greys" % (path, i, rgb))
    return out
