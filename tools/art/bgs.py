"""Backgrounds (150x100, opaque). Every hotspot is recorded with cv.spot() by the
same code that draws the object, so the tap areas and the art cannot drift apart."""
from .pix import Canvas, K, W, Rng

BW, BH = 150, 100

WOOD = [[6, 6, 6, 5], [6, 6, 6, 5], [6, 6, 7, 5], [6, 6, 6, 5]]
DARK_WOOD = [[4, 4, 4, 3], [4, 4, 5, 3], [4, 4, 4, 3], [4, 4, 4, 3]]
PANEL = [[8, 8, 8, 8, 8, 8, 8, 6], [8, 9, 8, 8, 8, 8, 8, 6]]
TILES = [[9] * 11 + [7], [9] * 11 + [7], [9] * 11 + [7], [9] * 11 + [7], [9] * 11 + [7],
         [7] * 12]
MARBLE = [[11] * 8 + [9] * 8] * 8 + [[9] * 8 + [11] * 8] * 8
CARPET = [[5, 6], [6, 5]]
CORK = [[8, 9], [9, 8]]
STONE = [[12] * 15 + [10]] * 7 + [[10] * 16] + [[12] * 7 + [10] + [12] * 8] * 7 + [[10] * 16]
STRIPES = [[12, 12, 12, 12, 11, 11]]


def floor(cv, y, pattern):
    cv.pattern_fill(0, y, BW, BH - y, pattern)
    cv.line([(0, y), (BW - 1, y)], K)


def books(cv, x, y, w, h, seed, skip=None):
    """A row of books standing on a shelf from (x, y) to (x+w, y+h); skip = (x0, x1)
    leaves an empty gap (dark back wall)."""
    r = Rng(seed)
    i = x
    while i < x + w:
        bw = r.randint(2, 4)
        if i + bw > x + w:
            bw = x + w - i
        if skip and skip[0] <= i < skip[1]:
            i += 1
            continue
        bh = h - r.randint(0, 3)
        c = r.randint(2, 11)
        cv.rect(i, y + h - bh, bw, bh, fill=c, outline=K)
        if bw >= 3 and bh > 6:
            cv.line([(i + 1, y + h - bh + 2), (i + bw - 2, y + h - bh + 2)], min(15, c + 4))
        i += bw


def bookshelf(cv, x, y, w, rows, row_h, seed, gaps=None, owl=None):
    gaps = gaps or {}
    cv.rect(x, y, w, rows * row_h + 3, fill=3, outline=K)
    for k in range(rows):
        ry = y + 2 + k * row_h
        cv.rect(x + 2, ry, w - 4, row_h - 2, fill=1)
        stop = owl[1] if owl and owl[0] == k else None
        bw = (stop - (x + 2)) if stop else w - 4
        books(cv, x + 2, ry, bw, row_h - 2, seed + k, gaps.get(k))
        cv.rect(x, ry + row_h - 2, w, 2, fill=5, outline=K)


def owl_bookend(cv, x, y):
    """A small bronze owl, 9x12, standing at (x, y) (top left)."""
    cv.stamp(x, y, [
        ".k.....k.",
        "kmk...kmk",
        "kmmkkkmmk",
        "kwwmmmwwk",
        "kwkmmmkwk",
        "kwwmlmwwk",
        "kmmmlmmmk",
        "kmmlllmmk",
        "kmmlllmmk",
        ".kmmmmmk.",
        "kkkkkkkkk",
        "kdddddddk",
    ], {"k": K, "m": 10, "w": W, "l": 13, "d": 6})


def clock(cv, x, y, r):
    cv.ellipse(x - r, y - r, x + r, y + r, fill=W, outline=K)
    cv.ellipse(x - r + 1, y - r + 1, x + r - 1, y + r - 1, outline=5)
    for dx, dy in ((0, -r + 2), (r - 2, 0), (0, r - 2), (-r + 2, 0)):
        cv.px(x + dx, y + dy, K)
    cv.line([(x, y), (x, y - r + 3)], K)
    cv.line([(x, y), (x + r - 4, y + 2)], K)


def window(cv, x, y, w, h, night=False):
    cv.rect(x, y, w, h, fill=4, outline=K)
    sky = 3 if night else 13
    cv.rect(x + 2, y + 2, w - 4, h - 4, fill=sky, outline=K)
    cv.line([(x + w // 2, y + 2), (x + w // 2, y + h - 3)], 4, width=2)
    cv.line([(x + 2, y + h // 2), (x + w - 3, y + h // 2)], 4, width=2)
    for k in range(3):
        cv.line([(x + 4 + 3 * k, y + h // 2 - 3), (x + 7 + 3 * k, y + 4)], W if not night else 6)


def chair(cv, x, y, c=4):
    """A chair seen from the front, 18 wide, 30 tall, top left at (x, y)."""
    cv.rect(x + 1, y, 16, 14, fill=c, outline=K)           # backrest
    cv.rect(x + 3, y + 2, 12, 10, fill=c + 2, outline=K)
    cv.rect(x, y + 14, 18, 5, fill=c + 1, outline=K)       # seat
    cv.rect(x + 1, y + 19, 3, 11, fill=c, outline=K)       # legs
    cv.rect(x + 14, y + 19, 3, 11, fill=c, outline=K)


def court_wall(cv, top_pattern, bench_c, bench_top):
    cv.pattern_fill(0, 0, BW, 72, top_pattern)
    cv.rect(0, 0, BW, 6, fill=4, outline=K)                # cornice
    for x in range(10, BW, 30):                            # pilasters
        cv.rect(x, 6, 8, 66, fill=9, outline=K)
        cv.line([(x + 2, 8), (x + 2, 70)], 11)
    floor(cv, 72, DARK_WOOD)


def bench(cv, x, y, w, h, c, top):
    cv.rect(x, y, w, h, fill=c, outline=K)
    cv.rect(x - 2, y - 4, w + 4, 5, fill=top, outline=K)
    for px in range(x + 6, x + w - 10, 22):
        cv.rect(px, y + 5, 16, h - 9, fill=c + 1, outline=K)


def papers(cv, x, y, n):
    for k in range(n):
        cv.rect(x + k * 2, y - k * 2, 14, 4, fill=W, outline=K)


# ---- the courtroom ----
def court_defense():
    cv = Canvas(BW, BH, 8)
    court_wall(cv, PANEL, 5, 9)
    window(cv, 104, 14, 34, 40)
    bench(cv, 0, 76, 120, 24, 5, 9)
    papers(cv, 20, 74, 3)
    cv.rect(80, 66, 18, 8, fill=2, outline=K)              # case file
    cv.line([(82, 68), (95, 68)], 6)
    return cv


def court_prosecution():
    cv = Canvas(BW, BH, 7)
    court_wall(cv, [[6, 6, 6, 6, 6, 6, 6, 4], [6, 7, 6, 6, 6, 6, 6, 4]], 3, 7)
    window(cv, 12, 14, 34, 40)
    bench(cv, 30, 76, 120, 24, 3, 7)
    for k in range(4):                                     # stacked law books
        cv.rect(104 - k, 70 - 5 * k, 26, 5, fill=2 + 2 * k, outline=K)
    papers(cv, 50, 74, 2)
    return cv


def court_witness():
    cv = Canvas(BW, BH, 10)
    cv.pattern_fill(0, 0, BW, 66, STONE)
    cv.rect(0, 0, BW, 6, fill=4, outline=K)
    for x in (8, 126):                                     # columns
        cv.rect(x, 6, 16, 60, fill=12, outline=K)
        for k in range(3):
            cv.line([(x + 4 + 4 * k, 8), (x + 4 + 4 * k, 64)], 10)
        cv.rect(x - 2, 6, 20, 4, fill=13, outline=K)
    floor(cv, 66, MARBLE)
    # witness stand: a lectern with a little railing
    cv.rect(44, 70, 62, 30, fill=4, outline=K)
    cv.rect(42, 66, 66, 5, fill=7, outline=K)
    cv.rect(52, 76, 46, 18, fill=5, outline=K)
    cv.rect(70, 80, 10, 10, fill=3, outline=K)
    return cv


def court_judge():
    cv = Canvas(BW, BH, 9)
    cv.pattern_fill(0, 0, BW, 62, PANEL)
    for x0 in (0, 124):                                    # curtains
        cv.rect(x0, 0, 26, 62, fill=3, outline=K)
        for k in range(1, 4):
            cv.line([(x0 + 6 * k, 2), (x0 + 6 * k, 60)], 1)
    # emblem: scales in a circle
    cv.ellipse(57, 4, 93, 40, fill=12, outline=K)
    cv.ellipse(60, 7, 90, 37, outline=8)
    cv.line([(75, 11), (75, 34)], K, width=2)
    cv.line([(63, 17), (87, 17)], K, width=2)
    for px in (63, 87):
        cv.line([(px, 17), (px - 4, 26)], K)
        cv.line([(px, 17), (px + 4, 26)], K)
        cv.rect(px - 5, 26, 11, 2, fill=K)
    cv.rect(70, 34, 11, 3, fill=K)
    floor(cv, 62, DARK_WOOD)
    bench(cv, 10, 66, 130, 34, 4, 8)
    cv.rect(62, 58, 6, 6, fill=3, outline=K)              # gavel block
    cv.line([(70, 54), (84, 62)], 4, width=2)
    cv.rect(66, 50, 8, 6, fill=3, outline=K)
    return cv


# ---- case 1 locations ----
def bg_visit():
    cv = Canvas(BW, BH, 11)
    cv.pattern_fill(0, 0, BW, 60, [[11, 11, 11, 11, 11, 11, 11, 10]])
    floor(cv, 60, TILES)
    # clock
    clock(cv, 15, 13, 9)
    cv.spot("clock", 5, 3, 21, 21)
    # glass partition with a sad face drawn on it from the inside
    cv.rect(30, 8, 92, 56, fill=4, outline=K)
    cv.rect(34, 12, 84, 50, fill=13, outline=K)
    for k in range(3):
        cv.line([(90 + 6 * k, 14), (110 + 6 * k, 34)], W)
    cv.line([(76, 12), (76, 61)], 4, width=2)
    cv.ellipse(42, 20, 62, 40, outline=3)
    cv.ellipse(43, 21, 61, 39, outline=3)
    cv.rect(48, 26, 2, 3, fill=3)
    cv.rect(55, 26, 2, 3, fill=3)
    cv.line([(47, 36), (49, 34), (55, 34), (57, 36)], 3)
    cv.spot("glass", 39, 17, 27, 27)
    # counter with the visitor's telephone
    cv.rect(0, 62, 124, 6, fill=9, outline=K)
    cv.pattern_fill(1, 68, 122, 31, WOOD)
    cv.rect(0, 68, 124, 32, outline=K)
    cv.rect(96, 52, 6, 10, fill=2, outline=K)
    cv.line([(99, 62), (99, 66), (106, 66)], K)
    # the guard's empty chair, with his cap on the seat
    chair(cv, 128, 58, 4)
    cv.poly([(130, 70), (132, 66), (142, 66), (144, 70)], fill=1, outline=K)
    cv.spot("guard_chair", 126, 52, 22, 38)
    return cv


def bg_manuscripts():
    cv = Canvas(BW, BH, 10)
    cv.pattern_fill(0, 0, BW, 66, [[10, 10, 10, 10, 10, 9]])
    floor(cv, 66, WOOD)
    # left shelf, with three missing books in the third row
    bookshelf(cv, 1, 4, 40, 4, 16, seed=11, gaps={2: (16, 30)})
    cv.rect(16, 39, 14, 13, fill=8, outline=12)            # the bare, dust-free slot
    cv.line([(18, 41), (18, 50)], 10)
    cv.spot("shelf_gap", 15, 39, 16, 14)
    # right shelf, with a lonely owl bookend in the second row
    bookshelf(cv, 109, 4, 40, 4, 16, seed=23, owl=(1, 134))
    owl_bookend(cv, 136, 23)
    cv.spot("shelf_owl", 134, 21, 13, 16)
    # window on the courtyard
    window(cv, 58, 6, 34, 30)
    cv.spot("window", 56, 4, 38, 34)
    # desk with the drawer
    cv.rect(62, 46, 42, 4, fill=4, outline=K)
    cv.rect(64, 50, 38, 14, fill=5, outline=K)
    cv.rect(82, 52, 18, 9, fill=6, outline=K)
    cv.rect(89, 55, 4, 2, fill=12, outline=K)
    cv.spot("drawer", 80, 50, 22, 13)
    papers(cv, 66, 45, 2)
    # chair with the long red scarf draped over it
    chair(cv, 43, 44, 4)
    sc = Canvas(BW, BH)
    sc.poly([(44, 46), (60, 46), (60, 50), (44, 50)], fill=7, outline=K)
    sc.poly([(46, 50), (51, 50), (50, 76), (45, 78)], fill=7, outline=K)
    sc.poly([(54, 50), (59, 50), (62, 70), (57, 72)], fill=7, outline=K)
    sc.pattern_inside([[7], [7], [5], [5]])
    cv.paste(sc, 0, 0)
    cv.spot("chair", 41, 40, 23, 40)
    # chalk outline on the floor
    cv.line([(84, 78), (92, 74), (100, 76), (106, 72), (112, 75), (108, 80), (114, 86), (108, 92),
             (100, 88), (92, 94), (86, 90), (78, 92), (74, 86), (80, 82), (84, 78)], W)
    cv.ellipse(70, 74, 80, 82, outline=W)
    cv.spot("outline", 68, 70, 50, 27)
    # police tape across the bottom left corner
    for k in range(0, 44, 6):
        cv.line([(k, 96 - k // 3), (k + 4, 95 - (k + 4) // 3)], 14 if (k // 6) % 2 else K, width=3)
    return cv


def bg_booth():
    cv = Canvas(BW, BH, 9)
    cv.pattern_fill(0, 0, BW, 64, [[9, 9, 9, 9, 9, 9, 8]])
    floor(cv, 64, [[7, 7, 7, 7, 6, 6, 6, 6]] * 4 + [[6, 6, 6, 6, 7, 7, 7, 7]] * 4)
    # noticeboard with pinned sheets (one with a lightning bolt: the blackout)
    cv.rect(6, 8, 34, 28, fill=8, outline=K)
    cv.pattern_fill(8, 10, 30, 24, CORK)
    cv.rect(10, 12, 10, 12, fill=W, outline=K)
    cv.rect(23, 13, 12, 10, fill=14, outline=K)
    cv.poly([(29, 14), (26, 19), (29, 19), (27, 23), (32, 17), (29, 17), (31, 14)], fill=K)
    cv.rect(14, 26, 14, 6, fill=13, outline=K)
    for x, y in ((14, 12), (28, 13), (20, 26)):
        cv.px(x, y, K)
    cv.spot("noticeboard", 4, 6, 38, 32)
    # key board: hooks and keys, one with a tag
    cv.rect(82, 8, 24, 22, fill=5, outline=K)
    for k in range(5):
        x = 85 + 4 * k
        cv.px(x, 11, W)
        cv.line([(x, 12), (x, 16 + (k % 2) * 3)], 12)
        cv.rect(x - 1, 16 + (k % 2) * 3, 3, 3, fill=12, outline=K)
    cv.line([(89, 21), (89, 24)], W)
    cv.rect(86, 24, 8, 4, fill=W, outline=K)
    cv.spot("keys", 80, 6, 28, 26)
    # desk with the terminal, the torch on its charger and the thermos
    cv.rect(44, 56, 96, 5, fill=6, outline=K)
    cv.rect(46, 61, 4, 26, fill=5, outline=K)
    cv.rect(134, 61, 4, 26, fill=5, outline=K)
    cv.rect(50, 30, 26, 22, fill=11, outline=K)           # CRT
    cv.rect(53, 33, 20, 15, fill=2, outline=K)
    for y in (36, 39, 42):
        cv.line([(55, y), (55 + (y * 7) % 13, y)], 9)
    cv.rect(58, 52, 10, 4, fill=10, outline=K)
    cv.rect(52, 53, 22, 3, fill=12, outline=K)            # keyboard
    cv.spot("terminal", 48, 28, 30, 29)
    cv.rect(86, 50, 18, 6, fill=3, outline=K)              # charger
    cv.px(100, 52, W)
    cv.rect(88, 44, 12, 6, fill=8, outline=K)              # torch
    cv.rect(84, 42, 5, 10, fill=10, outline=K)
    cv.rect(82, 44, 3, 6, fill=W, outline=K)
    cv.spot("torch", 80, 40, 26, 16)
    cv.rect(116, 36, 9, 20, fill=6, outline=K)             # thermos
    cv.rect(115, 33, 11, 4, fill=3, outline=K)
    cv.line([(117, 44), (123, 44)], 9)
    cv.rect(128, 50, 6, 6, fill=W, outline=K)              # empty cup
    cv.spot("thermos", 112, 31, 24, 25)
    # stool
    cv.rect(16, 66, 18, 4, fill=4, outline=K)
    cv.rect(18, 70, 3, 16, fill=3, outline=K)
    cv.rect(29, 70, 3, 16, fill=3, outline=K)
    return cv


def bg_entrance():
    cv = Canvas(BW, BH, 12)
    cv.pattern_fill(0, 0, BW, 66, STONE)
    floor(cv, 66, MARBLE)
    # revolving door
    cv.rect(56, 8, 38, 58, fill=3, outline=K)
    cv.rect(58, 12, 34, 54, fill=13, outline=K)
    cv.line([(75, 12), (75, 65)], 3, width=3)
    cv.line([(62, 20), (70, 40)], W)
    cv.line([(80, 18), (88, 38)], W)
    cv.rect(54, 6, 42, 5, fill=2, outline=K)
    cv.spot("door", 53, 4, 44, 62)
    # book-return box with its slot and a book pictogram
    cv.rect(10, 42, 28, 34, fill=5, outline=K)
    cv.rect(8, 38, 32, 5, fill=6, outline=K)
    cv.rect(14, 47, 20, 3, fill=K)
    cv.rect(18, 56, 12, 9, fill=W, outline=K)
    cv.line([(24, 56), (24, 64)], K)
    cv.rect(26, 68, 4, 3, fill=12, outline=K)              # lock
    cv.rect(12, 76, 4, 6, fill=3, outline=K)
    cv.rect(32, 76, 4, 6, fill=3, outline=K)
    cv.spot("return_box", 6, 36, 36, 47)
    # security camera in the top right corner
    cv.rect(140, 4, 6, 4, fill=4, outline=K)
    cv.poly([(124, 8), (140, 6), (142, 12), (126, 15)], fill=10, outline=K)
    cv.rect(123, 9, 3, 5, fill=2, outline=K)
    cv.spot("camera", 120, 2, 28, 16)
    # "silence" posters: a finger on the lips, a crossed-out speaker, an exclamation mark
    cv.rect(104, 24, 18, 24, fill=W, outline=K)
    cv.ellipse(108, 28, 118, 40, fill=13, outline=K)
    cv.line([(113, 30), (113, 42)], K, width=2)
    cv.rect(126, 22, 18, 24, fill=14, outline=K)
    cv.poly([(130, 30), (134, 30), (138, 26), (138, 40), (134, 36), (130, 36)], fill=K)
    cv.line([(129, 25), (142, 42)], K, width=2)
    cv.rect(110, 50, 30, 10, fill=W, outline=K)
    for x in range(113, 138, 5):
        cv.rect(x, 52, 2, 4, fill=K)
        cv.px(x, 57, K)
    cv.spot("posters", 102, 20, 44, 42)
    return cv


def bg_office():
    cv = Canvas(BW, BH, 12)
    cv.pattern_fill(0, 0, BW, 62, STRIPES)
    floor(cv, 62, CARPET)
    # big framed sign: "SHH!" in block letters
    cv.rect(50, 6, 50, 20, fill=4, outline=K)
    cv.rect(52, 8, 46, 16, fill=W, outline=K)
    letters = [
        "kkkk.k..k.k..k.kk",
        "k....k..k.k..k.kk",
        "kkkk.kkkk.kkkk.kk",
        "...k.k..k.k..k...",
        "kkkk.k..k.k..k.kk",
    ]
    big = []
    for r in letters:
        row = "".join(ch * 2 for ch in r)
        big += [row, row]
    cv.stamp(58, 11, big, {"k": K})
    cv.spot("sign", 48, 4, 54, 24)
    # potted plant in the corner
    cv.rect(12, 66, 14, 14, fill=5, outline=K)
    cv.rect(10, 63, 18, 4, fill=6, outline=K)
    for (x0, y0, x1, y1) in ((18, 63, 10, 40), (19, 63, 19, 34), (20, 63, 28, 40), (18, 63, 8, 52),
                             (20, 63, 30, 52)):
        cv.line([(x0, y0), (x1, y1)], 3, width=2)
        cv.ellipse(x1 - 3, y1 - 3, x1 + 3, y1 + 3, fill=6, outline=K)
    cv.spot("plant", 4, 30, 28, 51)
    # desk with the phone
    cv.rect(40, 60, 80, 5, fill=4, outline=K)
    cv.pattern_fill(42, 65, 76, 25, DARK_WOOD)
    cv.rect(42, 65, 76, 25, outline=K)
    cv.rect(72, 70, 16, 10, fill=3, outline=K)
    cv.rect(96, 52, 18, 8, fill=2, outline=K)              # phone
    cv.rect(94, 47, 22, 5, fill=1, outline=K)
    cv.rect(102, 54, 6, 4, fill=9, outline=K)
    cv.spot("phone", 92, 44, 26, 17)
    papers(cv, 50, 59, 2)
    # bookcase
    bookshelf(cv, 124, 10, 25, 3, 16, seed=41)
    return cv


SHARED = {
    "court_defense": court_defense,
    "court_prosecution": court_prosecution,
    "court_witness": court_witness,
    "court_judge": court_judge,
    "bg_visit": bg_visit,
    "bg_manuscripts": bg_manuscripts,
    "bg_booth": bg_booth,
    "bg_entrance": bg_entrance,
    "bg_office": bg_office,
}
SPOTS = {
    "bg_visit": ["glass", "guard_chair", "clock"],
    "bg_manuscripts": ["chair", "drawer", "shelf_gap", "shelf_owl", "window", "outline"],
    "bg_booth": ["noticeboard", "terminal", "keys", "torch", "thermos"],
    "bg_entrance": ["return_box", "camera", "posters", "door"],
    "bg_office": ["sign", "plant", "phone"],
}
