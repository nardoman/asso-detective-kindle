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


# ---- the opera story locations ----
BRICK = [[4, 4, 4, 4, 4, 4, 4, 2]] * 3 + [[2] * 8] + [[4, 4, 4, 2, 4, 4, 4, 4]] * 3 + [[2] * 8]
WALLPAPER = [[10, 10, 10, 10, 10, 10], [10, 10, 11, 10, 10, 10], [10, 11, 12, 11, 10, 10],
             [10, 10, 11, 10, 10, 10], [10, 10, 10, 10, 10, 10], [10, 10, 10, 10, 10, 9]]


def bg_dressing():
    cv = Canvas(BW, BH, 10)
    cv.pattern_fill(0, 0, BW, 64, WALLPAPER)
    floor(cv, 64, WOOD)
    # make-up mirror ringed with bulbs
    cv.rect(6, 6, 34, 34, fill=4, outline=K)
    cv.rect(9, 9, 28, 28, fill=13, outline=K)
    for k in range(3):
        cv.line([(12 + 6 * k, 34), (22 + 6 * k, 12)], W)
    for x in range(8, 38, 7):
        cv.rect(x, 3, 3, 3, fill=W, outline=K)
    for y in range(10, 38, 8):
        cv.rect(3, y, 3, 3, fill=W, outline=K)
        cv.rect(40, y, 3, 3, fill=W, outline=K)
    cv.spot("mirror", 2, 2, 42, 40)
    # chair in front of the mirror, the forgotten sheet music on the seat
    chair(cv, 12, 50, 4)
    cv.rect(13, 59, 15, 6, fill=W, outline=K)
    for y in (61, 63):
        cv.line([(14, y), (26, y)], 9)
    cv.rect(17, 60, 2, 3, fill=K)
    cv.rect(22, 61, 2, 3, fill=K)
    cv.spot("chair", 10, 47, 22, 35)
    # poster of tonight's opera: a magpie
    cv.rect(52, 4, 28, 20, fill=W, outline=K)
    cv.stamp(58, 7, ["...kk.....", "..kkkk....", ".kkwkkk...", "kkkkkkkkkk", "...kkkkk..",
                     "....kk.k..", "....k..k.."], {"k": K, "w": W})
    cv.line([(55, 19), (77, 19)], 6)
    cv.line([(58, 21), (74, 21)], 9)
    # small round table with the open velvet case, empty
    cv.ellipse(50, 46, 82, 52, fill=5, outline=K)
    cv.rect(64, 52, 4, 14, fill=4, outline=K)
    cv.rect(58, 64, 16, 3, fill=4, outline=K)
    cv.poly([(54, 39), (57, 30), (75, 30), (78, 39)], fill=3, outline=K)              # open lid
    cv.rect(57, 32, 18, 5, fill=1)
    cv.rect(54, 39, 24, 9, fill=3, outline=K)
    cv.rect(56, 41, 20, 5, fill=1, outline=K)
    cv.line([(58, 43), (73, 43)], 5)                                                  # baton-shaped hollow
    cv.spot("case", 50, 28, 34, 26)
    # desk with the letter, an inkpot and the coffee cup
    cv.rect(90, 50, 56, 5, fill=6, outline=K)
    cv.pattern_fill(92, 55, 52, 20, DARK_WOOD)
    cv.rect(92, 55, 52, 20, outline=K)
    cv.rect(108, 59, 20, 6, fill=5, outline=K)
    cv.rect(116, 61, 4, 2, fill=12)
    cv.rect(96, 44, 18, 6, fill=W, outline=K)                                         # the letter
    for x in range(98, 112, 3):
        cv.line([(x, 46), (x + 1, 46)], 6)
    cv.line([(98, 48), (106, 48)], 6)
    cv.rect(116, 45, 5, 5, fill=1, outline=K)                                         # inkpot and quill
    cv.line([(119, 45), (124, 36)], 8)
    cv.rect(124, 44, 6, 6, fill=W, outline=K)                                         # coffee cup
    cv.px(130, 46, K)
    cv.spot("desk", 90, 40, 40, 30)
    # metronome at the end of the desk, still ticking
    cv.poly([(134, 50), (138, 30), (142, 30), (146, 50)], fill=5, outline=K)
    cv.rect(135, 46, 11, 4, fill=3, outline=K)
    cv.line([(140, 46), (144, 32)], K)
    cv.rect(141, 37, 3, 3, fill=12, outline=K)
    cv.spot("metronome", 132, 26, 16, 26)
    # the rug, with a suspicious lump in the middle
    cv.ellipse(36, 74, 116, 94, fill=7, outline=K)
    cv.ellipse(42, 77, 110, 91, outline=5)
    cv.ellipse(50, 80, 102, 88, outline=9)
    cv.ellipse(68, 79, 86, 86, fill=9, outline=K)
    cv.line([(70, 82), (84, 82)], 11)
    for x in range(40, 114, 6):
        cv.px(x, 95, 5)
    cv.spot("rug", 34, 72, 84, 24)
    return cv


def bg_backstage():
    cv = Canvas(BW, BH, 3)
    cv.pattern_fill(0, 0, BW, 66, BRICK)
    floor(cv, 66, WOOD)
    # the fly ropes on their pin rail, one with a sandbag
    for x in (6, 12, 18, 24, 30):
        cv.line([(x, 0), (x, 58)], 12, width=2)
    cv.rect(2, 40, 32, 4, fill=6, outline=K)
    for x in (5, 11, 17, 23, 29):
        cv.rect(x, 37, 3, 10, fill=8, outline=K)
    cv.rect(20, 50, 12, 12, fill=9, outline=K)
    cv.stamp(22, 54, ["k.k.kkk", "kk..k..", "k.k.k.k", "k.k.kkk"], {"k": K})
    cv.spot("ropes", 2, 2, 32, 62)
    # the stage manager's desk with the intercom
    cv.rect(44, 56, 46, 4, fill=6, outline=K)
    cv.rect(46, 60, 4, 24, fill=5, outline=K)
    cv.rect(84, 60, 4, 24, fill=5, outline=K)
    cv.rect(54, 40, 26, 16, fill=11, outline=K)
    for y in (43, 46, 49, 52):
        cv.line([(57, y), (66, y)], 4)
    cv.ellipse(70, 43, 76, 49, fill=2, outline=K)                                     # talk button
    cv.rect(69, 51, 3, 3, fill=W, outline=K)
    cv.rect(74, 51, 3, 3, fill=W, outline=K)
    cv.line([(58, 40), (56, 34), (60, 32)], K, width=2)                               # gooseneck mic
    cv.spot("intercom", 50, 30, 34, 28)
    # the thunder sheet, hanging
    cv.line([(100, 0), (100, 8)], 12)
    cv.line([(116, 0), (116, 8)], 12)
    cv.rect(96, 8, 24, 46, fill=10, outline=K)
    for y in range(14, 52, 8):
        cv.line([(99, y), (103, y - 2), (108, y), (113, y - 2), (117, y)], 12)
    cv.rect(104, 54, 8, 4, fill=4, outline=K)
    cv.spot("thunder", 94, 4, 28, 54)
    # costume rack with a magpie hat on top
    cv.line([(126, 20), (126, 82)], 8, width=2)
    cv.line([(146, 20), (146, 82)], 8, width=2)
    cv.line([(124, 20), (148, 20)], 8, width=2)
    for k, c in enumerate((7, 13, 5, 11)):
        x = 127 + 5 * k
        cv.line([(x + 2, 21), (x + 2, 24)], K)
        cv.poly([(x, 24), (x + 5, 24), (x + 6, 60 + 4 * (k % 2)), (x - 1, 60 + 4 * (k % 2))],
                fill=c, outline=K)
    cv.stamp(129, 8, ["....kk......", "...kwkk.....", "..kkkkkkk...", ".kkkkkkkkkkk",
                      "kkwwwwkkk...", ".kkkkkk....."], {"k": K, "w": W})
    cv.spot("rack", 124, 6, 25, 70)
    return cv


def bg_understage():
    cv = Canvas(BW, BH, 2)
    cv.pattern_fill(0, 0, BW, 70, [[2, 2, 2, 2, 2, 2, 2, 3]])
    for x in range(44, BW, 26):
        cv.rect(x, 8, 5, 62, fill=4, outline=K)                                       # posts
    cv.rect(0, 0, BW, 8, fill=5, outline=K)                                           # the stage above
    floor(cv, 70, [[9, 9, 9, 10], [9, 10, 9, 9]])
    # ladder up to the open trapdoor
    cv.rect(16, 0, 26, 7, fill=14, outline=K)
    cv.poly([(18, 7), (40, 7), (44, 86), (14, 86)], fill=3)                           # light falling down
    cv.line([(20, 4), (20, 86)], 8, width=2)
    cv.line([(36, 4), (36, 86)], 8, width=2)
    for y in range(12, 86, 9):
        cv.line([(21, y), (35, y)], 7, width=2)
    cv.spot("ladder", 14, 0, 30, 88)
    # papier-mache dragon head from an old production
    cv.poly([(52, 56), (54, 36), (62, 26), (78, 24), (90, 32), (92, 46), (84, 50), (92, 56)],
            fill=11, outline=K)
    cv.poly([(62, 26), (60, 18), (68, 24)], fill=9, outline=K)                        # horns
    cv.poly([(76, 24), (78, 16), (82, 25)], fill=9, outline=K)
    cv.ellipse(70, 30, 78, 38, fill=W, outline=K)
    cv.rect(73, 32, 3, 4, fill=K)
    for x in range(84, 92, 3):
        cv.poly([(x, 50), (x + 2, 50), (x + 1, 53)], fill=W, outline=K)              # teeth
    cv.line([(56, 44), (64, 40)], 9)
    cv.spot("props", 48, 14, 46, 46)
    # tunnel to the prompt box, with a little sign
    cv.ellipse(112, 26, 146, 56, fill=8, outline=K)
    cv.rect(112, 41, 35, 29, fill=8, outline=K)
    cv.ellipse(116, 30, 142, 54, fill=0)
    cv.rect(116, 42, 27, 28, fill=0)
    cv.rect(118, 18, 22, 7, fill=13, outline=K)
    cv.stamp(121, 20, ["k.....k..", "kkkkkkkk.", "k.....k.."], {"k": K})
    cv.spot("tunnel", 108, 14, 40, 58)
    # dusty footprints from the ladder to the tunnel
    for k in range(6):
        x, y = 48 + 10 * k, 88 - 2 * k - (3 if k % 2 else 0)
        cv.ellipse(x, y, x + 5, y + 3, fill=4)
        cv.rect(x + 1, y + 4, 3, 1, fill=4)
    cv.spot("footprints", 46, 74, 60, 20)
    return cv


def bg_promptbox():
    cv = Canvas(BW, BH, 2)
    cv.pattern_fill(0, 0, BW, BH, [[2, 2, 2, 3], [2, 2, 2, 2], [3, 2, 2, 2], [2, 2, 2, 2]])
    # the opening on the stage: footlights and two pairs of singing feet
    cv.rect(34, 4, 82, 22, fill=13, outline=K)
    cv.rect(34, 20, 82, 6, fill=8, outline=K)
    for x in range(38, 114, 8):
        cv.ellipse(x, 21, x + 4, 25, fill=W, outline=K)
    for x in (54, 84):
        cv.rect(x, 12, 4, 8, fill=6, outline=K)
        cv.rect(x + 6, 12, 4, 8, fill=6, outline=K)
        cv.rect(x - 1, 18, 6, 3, fill=1, outline=K)
        cv.rect(x + 5, 18, 6, 3, fill=1, outline=K)
    cv.poly([(30, 0), (120, 0), (120, 4), (30, 4)], fill=4, outline=K)
    # the ledge
    cv.rect(4, 58, 142, 5, fill=6, outline=K)
    cv.rect(6, 63, 4, 30, fill=4, outline=K)
    cv.rect(140, 63, 4, 30, fill=4, outline=K)
    # tiny clamp lamp
    cv.rect(18, 53, 12, 5, fill=8, outline=K)
    cv.line([(24, 53), (20, 38), (28, 30)], 10, width=2)
    cv.poly([(24, 22), (34, 22), (36, 32), (22, 32)], fill=12, outline=K)
    cv.poly([(22, 32), (36, 32), (38, 42), (20, 42)], fill=5)                         # its little glow
    cv.spot("lamp", 12, 18, 28, 40)
    # the prompt book: 900 pages, one corner dented and white with powder
    cv.poly([(50, 56), (54, 40), (98, 40), (102, 56)], fill=4, outline=K)
    cv.poly([(54, 52), (57, 41), (75, 41), (75, 54)], fill=14, outline=K)
    cv.poly([(77, 54), (77, 41), (95, 41), (98, 52)], fill=14, outline=K)
    for y in range(44, 52, 2):
        cv.line([(59, y), (72, y)], 9)
        cv.line([(80, y), (93, y)], 9)
    cv.rect(52, 55, 50, 2, fill=W, outline=K)
    cv.poly([(97, 53), (101, 51), (102, 56), (98, 56)], fill=W)
    cv.px(100, 49, W)
    cv.px(103, 53, W)
    cv.spot("book", 48, 36, 58, 22)
    # thermos, suspiciously heavy, and its cup
    cv.rect(118, 30, 11, 28, fill=8, outline=K)
    cv.rect(117, 26, 13, 5, fill=4, outline=K)
    cv.line([(120, 40), (126, 40)], 11)
    cv.line([(120, 44), (126, 44)], 11)
    cv.rect(131, 50, 6, 8, fill=W, outline=K)
    cv.spot("thermos", 114, 22, 26, 36)
    # an empty coat hook and a calendar with thirty years of crosses
    cv.rect(10, 70, 26, 18, fill=W, outline=K)
    for x in range(12, 34, 4):
        for y in (73, 78, 83):
            cv.stamp(x, y, ["k.k", ".k.", "k.k"], {"k": 8})
    cv.rect(118, 70, 4, 4, fill=12, outline=K)
    cv.line([(120, 74), (124, 78)], 12)
    return cv


# ---- the sample event "The Judge's Cake" (pack art of events/src/ev-cake) ----
def bg_breakroom():
    cv = Canvas(BW, BH, 11)
    cv.pattern_fill(0, 0, BW, 66, STRIPES)
    floor(cv, 66, TILES)
    # the fridge, with a magnet and the note on the door
    cv.rect(8, 14, 30, 62, fill=13, outline=K)
    cv.line([(8, 32), (37, 32)], K)
    cv.rect(33, 20, 2, 8, fill=6, outline=K)
    cv.rect(33, 38, 2, 14, fill=6, outline=K)
    cv.rect(14, 40, 12, 10, fill=W, outline=K)
    for y in (43, 46):
        cv.line([(16, y), (23, y)], 6)
    cv.rect(18, 38, 4, 3, fill=3, outline=K)
    cv.rect(10, 76, 4, 3, fill=4)
    cv.rect(32, 76, 4, 3, fill=4)
    cv.spot("fridge", 6, 12, 34, 68)
    # the vending machine: hot chocolate only
    cv.rect(46, 10, 22, 56, fill=3, outline=K)
    cv.rect(49, 14, 16, 22, fill=12, outline=K)
    for y in (18, 24, 30):
        cv.rect(52, y, 4, 4, fill=W, outline=K)
        cv.line([(58, y + 1), (62, y + 1)], 6)
    cv.rect(52, 42, 10, 3, fill=1, outline=K)
    cv.rect(52, 52, 10, 10, fill=1, outline=K)
    cv.rect(55, 56, 4, 6, fill=W, outline=K)
    cv.px(57, 54, 9)
    # the clock
    clock(cv, 96, 16, 8)
    # the table: an empty plate with crumbs and the glittery napkin
    cv.rect(74, 56, 46, 5, fill=6, outline=K)
    cv.rect(78, 61, 4, 24, fill=4, outline=K)
    cv.rect(112, 61, 4, 24, fill=4, outline=K)
    cv.ellipse(96, 50, 114, 56, fill=W, outline=K)
    cv.ellipse(100, 51, 110, 54, outline=11)
    for x, y in ((99, 49), (103, 48), (112, 49), (106, 47)):
        cv.px(x, y, 6)
    cv.poly([(80, 52), (90, 49), (94, 55), (83, 56)], fill=9, outline=K)
    for x, y in ((84, 52), (88, 51), (86, 54), (91, 53)):
        cv.px(x, y, W)
    cv.spot("table", 72, 44, 50, 42)
    # the bin, a banana peel hanging over the rim
    cv.poly([(128, 64), (144, 64), (142, 86), (130, 86)], fill=7, outline=K)
    cv.rect(127, 61, 18, 4, fill=5, outline=K)
    for x in (133, 137, 141):
        cv.line([(x - 1, 67), (x - 2, 83)], 5)
    cv.poly([(132, 61), (135, 54), (137, 61)], fill=13, outline=K)
    cv.poly([(137, 61), (141, 56), (140, 63)], fill=13, outline=K)
    cv.spot("bin", 126, 52, 20, 36)
    return cv


EVENT = {"bg_breakroom": bg_breakroom}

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
    "bg_dressing": bg_dressing,
    "bg_backstage": bg_backstage,
    "bg_understage": bg_understage,
    "bg_promptbox": bg_promptbox,
}
SPOTS = {
    "bg_visit": ["glass", "guard_chair", "clock"],
    "bg_manuscripts": ["chair", "drawer", "shelf_gap", "shelf_owl", "window", "outline"],
    "bg_booth": ["noticeboard", "terminal", "keys", "torch", "thermos"],
    "bg_entrance": ["return_box", "camera", "posters", "door"],
    "bg_office": ["sign", "plant", "phone"],
    "bg_dressing": ["chair", "desk", "rug", "case", "mirror", "metronome"],
    "bg_backstage": ["intercom", "ropes", "thunder", "rack"],
    "bg_understage": ["ladder", "tunnel", "props", "footprints"],
    "bg_promptbox": ["book", "thermos", "lamp"],
    "bg_breakroom": ["fridge", "table", "bin"],
}
