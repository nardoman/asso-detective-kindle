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
    card(cv, [(10, 146), (48, 140), (56, 182), (18, 188)])
    s = chars.CHARS["ace"]
    # the arm, from the right of the picture down to the desk
    cv.poly([(150, 112), (150, 150), (114, 176), (102, 144)], fill=s["suit"], outline=K)
    cv.line([(150, 131), (110, 162)], 4)                  # sleeve crease
    slam_hand(cv, 38, 148, s["skin"])
    cv.poly([(98, 142), (106, 138), (114, 174), (106, 178)], fill=W, outline=K)   # shirt cuff
    # impact marks around the hand and the card
    for (x0, y0, x1, y1) in ((20, 136, 14, 126), (36, 132, 34, 120), (56, 132, 60, 122),
                             (8, 192, 0, 198), (64, 186, 74, 194), (88, 186, 96, 196)):
        cv.line([(x0, y0), (x1, y1)], K, width=2)
    return cv


def slam_hand(cv, x, y, sk):
    """A right hand palm down, fingers spread to the left over the card, the
    thumb tucked along the top; (x, y) is the top-left of the finger area."""
    sh = sk - 4                                              # shading
    hi = min(W, sk + 1)                                      # highlight
    tips = (6, 0, 3, 10)                                     # index, middle, ring, little
    for i in range(3, -1, -1):
        y0 = y + 7 * i
        tx = x + tips[i]
        cv.rect(tx + 4, y0, 32 - tips[i], 8, fill=sk, outline=K)
        cv.ellipse(tx, y0, tx + 7, y0 + 7, fill=sk, outline=K)
        cv.rect(tx + 4, y0 + 1, 3, 6, fill=sk)               # joins the round tip to the finger
        cv.line([(tx + 2, y0 + 6), (x + 35, y0 + 6)], sh)     # underside shade
        cv.line([(tx + 3, y0 + 2), (x + 30, y0 + 2)], hi)     # top highlight
        cv.line([(tx + 2, y0 + 3), (tx + 2, y0 + 4)], sh)     # fingertip
        cv.line([(x + 20, y0 + 3), (x + 20, y0 + 5)], sh)     # middle joint crease
    # thumb, along the top edge, pointing left
    cv.poly([(x + 48, y + 3), (x + 28, y - 7), (x + 19, y - 6), (x + 20, y - 1), (x + 36, y + 7)], fill=sk, outline=K)
    cv.line([(x + 22, y - 4), (x + 34, y + 1)], hi)
    cv.line([(x + 21, y - 2), (x + 36, y + 5)], sh)
    # back of the hand: fills over the finger roots, outlined on its free edges
    pts = [(x + 33, y + 1), (x + 62, y - 3), (x + 68, y + 28), (x + 33, y + 27)]
    cv.poly(pts, fill=sk)
    cv.line([(x + 46, y + 2), (x + 62, y - 3)], K)
    cv.line([(x + 33, y + 27), (x + 68, y + 28)], K)
    cv.line([(x + 34, y + 25), (x + 66, y + 26)], sh)
    cv.line([(x + 34, y + 26), (x + 66, y + 27)], sh)
    for i in range(4):                                       # knuckles
        cv.line([(x + 33, y + 7 * i + 2), (x + 34, y + 7 * i + 5)], sh)
        cv.px(x + 36, y + 7 * i + 3, hi)
    cv.line([(x + 42, y + 5), (x + 56, y + 2)], sh)           # tendons
    cv.line([(x + 42, y + 12), (x + 58, y + 11)], sh)
    cv.line([(x + 42, y + 19), (x + 58, y + 19)], sh)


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
