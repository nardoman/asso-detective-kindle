"""Library cover / app icon: st_title at scale 4 with the two titles in Georgia
Bold, drawn on a 3x supersample, downscaled with LANCZOS and quantized to 16
greys (the logic of Deduko's make_icon.py)."""
import base64
import io

from PIL import Image, ImageDraw, ImageFont

from .pix import write_bytes

W, H = 600, 800          # library cover, portrait like a book
SS = 3                   # drawn 3x larger, then downscaled for smooth text edges
FONT = r"C:\Windows\Fonts\georgiab.ttf"
GREYS = 16
TITLE_IT = "DETECTIVE ASSO"
TITLE_EN = "ACE DETECTIVE"


def fit_font(d, text, max_w, size):
    while size > 10:
        font = ImageFont.truetype(FONT, size)
        tb = d.textbbox((0, 0), text, font=font)
        if tb[2] - tb[0] <= max_w:
            return font, tb
        size -= 2
    font = ImageFont.truetype(FONT, size)
    return font, d.textbbox((0, 0), text, font=font)


def centered(d, text, cy, max_w, size, fill):
    font, tb = fit_font(d, text, max_w, size)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    d.text(((W * SS - tw) // 2 - tb[0], cy - th // 2 - tb[1]), text, font=font, fill=fill)


def draw_cover(title_canvas):
    """title_canvas: the st_title Canvas (150x200). Returns a 600x800 "L" image."""
    k = W // title_canvas.w * SS
    img = title_canvas.img.resize((title_canvas.w * k, title_canvas.h * k), Image.NEAREST)
    d = ImageDraw.Draw(img)
    s = lambda v: int(round(v * SS))
    # top banner with the Italian title
    d.rectangle([s(30), s(22), W * SS - s(30), s(122)], fill=255, outline=0, width=s(6))
    d.rectangle([s(42), s(34), W * SS - s(42), s(110)], outline=0, width=s(2))
    centered(d, TITLE_IT, s(72), s(480), s(64), 0)
    # bottom title in white on the dark bench band
    centered(d, TITLE_EN, s(744), s(520), s(60), 255)
    # double frame
    d.rectangle([s(6), s(6), W * SS - s(6), H * SS - s(6)], outline=0, width=s(6))
    img = img.resize((W, H), Image.LANCZOS)
    step = 255.0 / (GREYS - 1)
    return img.point(lambda v: int(round(round(v / step) * step)))


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def write_icon_line(scriptlet, data):
    """Rewrites the '# Icon:' line of the scriptlet with the PNG as a data URL (LF)."""
    b64 = base64.b64encode(data).decode("ascii")
    with open(scriptlet, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    found = False
    for i, line in enumerate(lines):
        if line.startswith("# Icon:"):
            lines[i] = "# Icon: data:image/png;base64," + b64
            found = True
    if not found:
        return False
    write_bytes(scriptlet, "\n".join(lines).encode("utf-8"))
    return True
