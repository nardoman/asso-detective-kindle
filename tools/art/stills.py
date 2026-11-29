"""Full-screen stills (150x200, opaque): the big moments and the title art.
The shout text is not part of the art; the UI draws it over the still."""
import math

from . import chars
from .pix import Canvas, K, W

SW, SH = 150, 200


def burst(cv, cx, cy, n, c1, c2, lines=None):
    """Radial wedges around (cx, cy), alternating greys c1/c2, with optional thin
    black speed lines between them."""
    R = 400
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        p0 = (cx + int(round(R * math.cos(a0))), cy + int(round(R * math.sin(a0))))
        p1 = (cx + int(round(R * math.cos(a1))), cy + int(round(R * math.sin(a1))))
        cv.poly([(cx, cy), p0, p1], fill=c1 if k % 2 else c2)
    if lines is not None:
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            r0 = 34 + (k * 7) % 23
            cv.line([(cx + int(round(r0 * math.cos(a))), cy + int(round(r0 * math.sin(a)))),
                     (cx + int(round(R * math.cos(a))), cy + int(round(R * math.sin(a))))], lines)


def portrait(char, expr, style, k=2):
    cv = chars.build_expr(char, expr, style)
    return cv.scaled(k) if k > 1 else cv


def card(cv, pts, big=True):
    """An ace of spades lying at the quadrilateral pts (A top left, clockwise)."""
    cv.poly(pts, fill=W, outline=K)
    (ax, ay), (bx, by), (qx, qy), (dx, dy) = pts
    mx, my = (ax + bx + qx + dx) // 4, (ay + by + qy + dy) // 4
    cv.stamp(ax + 4, ay + 3, [".k.", "k.k", "kkk", "k.k"], {"k": K})
    spade = [
        ".....k.....",
        "....kkk....",
        "...kkkkk...",
        "..kkkkkkk..",
        ".kkkkkkkkk.",
        "kkkkkkkkkkk",
        "kkkkkkkkkkk",
        ".kkk.k.kkk.",
        ".....k.....",
        "....kkk....",
    ]
    cv.stamp(mx - 5, my - 5, spade, {"k": K})


def st_ace(style="pixel"):
    cv = Canvas(SW, SH, W)
    burst(cv, 66, 160, 36, 13, W, lines=K)
    cv.paste(portrait("ace", {"brows": "angry", "eyes": "open", "mouth": "shout"}, style), 2, -22)
    # the desk, seen from above, and the card slammed on it
    cv.rect(0, 136, SW, 54, fill=7, outline=K)
    cv.pattern_fill(1, 137, SW - 2, 52, [[7, 7, 7, 7, 7, 6], [7, 7, 7, 7, 7, 6]])
    cv.rect(0, 190, SW, 10, fill=4, outline=K)
    card(cv, [(14, 146), (52, 140), (60, 182), (22, 188)])
    # the hand, palm down on the right half of the card, arm from the top right
    s = chars.CHARS["ace"]
    cv.poly([(150, 96), (150, 128), (104, 168), (88, 146)], fill=s["suit"], outline=K)
    cv.rect(92, 150, 8, 18, fill=W, outline=K)            # shirt cuff
    for k in range(4):                                    # fingers, side by side, pointing left
        cv.rect(46 + (k % 2), 146 + 6 * k, 24, 6, fill=s["skin"], outline=K)
    cv.ellipse(60, 142, 98, 174, fill=s["skin"], outline=K)
    cv.poly([(66, 144), (58, 132), (52, 134), (60, 148)], fill=s["skin"], outline=K)   # thumb
    # impact marks
    for (x0, y0, x1, y1) in ((24, 132, 18, 124), (40, 128, 38, 118), (104, 140, 112, 132),
                             (22, 190, 12, 196), (108, 182, 118, 188)):
        cv.line([(x0, y0), (x1, y1)], K, width=2)
    return cv


def st_protest(style="pixel"):
    cv = Canvas(SW, SH, W)
    burst(cv, 26, 168, 32, 12, W, lines=K)
    s = chars.CHARS["prosecutor"]
    cv.poly([(75, 100), (0, 200), (150, 200)], fill=1, outline=K)          # cape spread wide
    cv.poly([(75, 100), (10, 200), (28, 200)], fill=8, outline=K)
    cv.poly([(75, 100), (140, 200), (122, 200)], fill=8, outline=K)
    cv.paste(portrait("prosecutor", {"brows": "angry", "eyes": "open", "mouth": "shout"}, style), 22, -8)
    # the pointing arm, towards the bottom left
    cv.poly([(110, 150), (124, 172), (60, 186), (52, 168)], fill=s["suit"], outline=K)
    cv.rect(46, 164, 10, 22, fill=W, outline=K)
    cv.ellipse(26, 164, 50, 188, fill=s["skin"], outline=K)
    cv.rect(6, 168, 24, 7, fill=s["skin"], outline=K)                      # index finger
    cv.line([(30, 180), (44, 180)], K)
    return cv


def st_verdict(style="pixel"):
    cv = Canvas(SW, SH, 13)
    burst(cv, 75, 70, 24, 12, 14)
    # scales of justice
    cv.rect(72, 22, 7, 108, fill=10, outline=K)
    cv.ellipse(68, 14, 82, 28, fill=12, outline=K)
    cv.rect(20, 36, 110, 6, fill=10, outline=K)
    for px in (28, 122):
        cv.line([(px, 42), (px - 14, 84)], K)
        cv.line([(px, 42), (px + 14, 84)], K)
        cv.poly([(px - 18, 84), (px + 18, 84), (px + 12, 94), (px - 12, 94)], fill=10, outline=K)
    cv.poly([(56, 130), (94, 130), (104, 144), (46, 144)], fill=8, outline=K)
    # gavel striking its block
    cv.rect(46, 180, 58, 12, fill=4, outline=K)
    cv.rect(50, 176, 50, 5, fill=6, outline=K)
    cv.line([(84, 160), (146, 128)], 5, width=6)
    cv.line([(84, 160), (146, 128)], K, width=1)
    cv.rect(44, 150, 44, 22, fill=4, outline=K)
    cv.rect(50, 150, 6, 22, fill=8, outline=K)
    cv.rect(76, 150, 6, 22, fill=8, outline=K)
    for (x0, y0, x1, y1) in ((36, 176, 24, 170), (36, 186, 22, 190), (112, 178, 126, 172),
                             (112, 188, 128, 192)):
        cv.line([(x0, y0), (x1, y1)], K, width=2)
    return cv


def st_title(style="pixel"):
    cv = Canvas(SW, SH, W)
    burst(cv, 75, 110, 28, 13, W)
    # a fan of three cards behind Ace, the ace of spades in the middle
    cv.poly([(28, 52), (64, 40), (80, 92), (44, 104)], fill=14, outline=K)
    cv.poly([(86, 40), (122, 52), (106, 104), (70, 92)], fill=14, outline=K)
    card(cv, [(54, 34), (96, 34), (96, 92), (54, 92)])
    # magnifying glass and gavel
    cv.line([(118, 150), (138, 176)], 3, width=6)
    cv.ellipse(98, 118, 128, 148, fill=12, outline=K)
    cv.ellipse(102, 122, 124, 144, fill=14, outline=K)
    cv.line([(106, 128), (110, 124)], W, width=2)
    cv.line([(31, 136), (24, 170)], 4, width=4)             # gavel
    cv.rect(16, 122, 31, 15, fill=3, outline=K)
    cv.rect(19, 122, 4, 15, fill=7, outline=K)
    cv.rect(40, 122, 4, 15, fill=7, outline=K)
    cv.paste(portrait("ace", {"brows": ("flat", "high"), "eyes": "half", "mouth": "grin"}, style, 1), 43, 84)
    cv.rect(0, 172, SW, 28, fill=2, outline=K)            # bench edge: room for the second title
    cv.line([(0, 174), (SW - 1, 174)], 6)
    return cv


STILLS = {
    "st_ace": st_ace,
    "st_protest": st_protest,
    "st_verdict": st_verdict,
    "st_title": st_title,
}


def build(name, style="pixel"):
    cv = STILLS[name](style)
    if style == "silhouette":
        cv.reduce([0, 8, 15])
    return cv
