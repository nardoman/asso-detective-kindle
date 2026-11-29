"""Evidence icons (24x24, transparent background, 1 px outline)."""
from .pix import Canvas, K, W

IW, IH = 24, 24


def sheet(cv, x, y, w, h, fill=W, fold=True):
    cv.poly([(x, y), (x + w - 5, y), (x + w - 1, y + 4), (x + w - 1, y + h - 1), (x, y + h - 1)],
            fill=fill, outline=K)
    if fold:
        cv.poly([(x + w - 5, y), (x + w - 5, y + 4), (x + w - 1, y + 4)], fill=11, outline=K)


def ev_autopsy():
    cv = Canvas(IW, IH)
    cv.rect(3, 3, 18, 20, fill=5, outline=K)                     # clipboard
    cv.rect(9, 1, 6, 4, fill=10, outline=K)
    cv.rect(5, 6, 14, 15, fill=W, outline=K)
    cv.rect(10, 8, 4, 10, fill=K)                                # medical cross
    cv.rect(7, 11, 10, 4, fill=K)
    cv.line([(7, 19), (16, 19)], 8)
    return cv


def ev_scarf():
    cv = Canvas(IW, IH)
    sc = Canvas(IW, IH)
    sc.ellipse(3, 2, 20, 13, fill=7, outline=K)                  # coil
    sc.ellipse(8, 5, 15, 10, fill=4, outline=K)
    sc.poly([(5, 10), (11, 12), (9, 21), (3, 20)], fill=7, outline=K)
    sc.poly([(12, 12), (18, 10), (21, 19), (15, 21)], fill=7, outline=K)
    sc.pattern_inside([[7], [7], [5], [5]], keep=(K, 4))
    cv.paste(sc, 0, 0)
    for x in (3, 5, 7, 9):                                       # fringe
        cv.line([(x, 21), (x, 23)], K)
    for x in (15, 17, 19, 21):
        cv.line([(x, 21), (x, 23)], K)
    return cv


def ev_list():
    cv = Canvas(IW, IH)
    sheet(cv, 3, 1, 18, 22, fill=14)
    for k, y in enumerate((7, 12, 17)):
        cv.rect(5, y - 1, 3, 3, outline=K)
        cv.line([(6, y), (8, y - 3)], 2)
        cv.line([(10, y), (13, y - 1), (16, y + 1), (18, y)], 3)
    return cv


def ev_receipt():
    cv = Canvas(IW, IH)
    pts = [(5, 1), (19, 1), (19, 21)]
    x = 19
    while x > 5:
        pts += [(x - 1, 23), (x - 2, 21)]
        x -= 2
    pts += [(5, 21)]
    cv.poly(pts, fill=W, outline=K)
    for y in (4, 7, 10):
        cv.line([(7, y), (17, y)], 9)
    cv.line([(7, 14), (17, 14)], K)
    cv.rect(11, 16, 6, 3, fill=K)
    cv.stamp(7, 16, ["k.k", "kkk", ".k."], {"k": 4})            # tiny owl mark
    return cv


def ev_blackout():
    cv = Canvas(IW, IH)
    sheet(cv, 2, 1, 20, 22, fill=14)
    cv.ellipse(7, 4, 17, 14, fill=W, outline=K)                  # bulb
    cv.rect(10, 14, 5, 4, fill=8, outline=K)
    cv.line([(5, 3), (19, 18)], K, width=2)                      # crossed out
    cv.line([(5, 20), (18, 20)], 6)
    return cv


def ev_badgelog():
    cv = Canvas(IW, IH)
    sheet(cv, 1, 1, 17, 22)
    for y in (4, 7, 10, 13, 16, 19):
        cv.line([(3, y), (14, y)], 9 if y != 13 else K)
    cv.rect(11, 10, 12, 13, fill=10, outline=K)                  # badge card
    cv.rect(13, 13, 4, 5, fill=W, outline=K)
    cv.line([(18, 14), (21, 14)], K)
    cv.line([(18, 17), (21, 17)], K)
    cv.rect(14, 8, 6, 3, fill=4, outline=K)                      # clip
    return cv


def ev_text():
    cv = Canvas(IW, IH)
    cv.rect(6, 1, 13, 22, fill=2, outline=K)                     # phone
    cv.rect(8, 4, 9, 14, fill=13, outline=K)
    cv.rect(11, 19, 3, 2, fill=8)
    cv.poly([(2, 6), (15, 6), (15, 13), (8, 13), (5, 16), (5, 13), (2, 13)], fill=W, outline=K)
    for x in (5, 8, 11):
        cv.px(x, 9, K)
        cv.px(x + 1, 9, K)
    return cv


def ev_owl():
    cv = Canvas(IW, IH)
    cv.stamp(3, 1, [
        "..k..........k..",
        ".kmk........kmk.",
        ".kmmkkkkkkkkmmk.",
        "kmmmmmmmmmmmmmmk",
        "kmwwwwmmmmwwwwmk",
        "kwwkkwwmmwwkkwwk",
        "kwwkkwwmmwwkkwwk",
        "kmwwwwmllmwwwwmk",
        "kmmmmmmllmmmmmmk",
        "kmmlmmmmmmmmlmmk",
        ".kmmlmmmmmmlmmk.",
        ".kmmmlmmmmlmmmk.",
        ".kmmmmllllmmmmk.",
        ".kmmddmmmmmmmmk.",
        "..kmdddmmmmmmk..",
        "..kmmddmmmmmmk..",
        "kkkkkkkkkkkkkkkk",
        "kllllllllllllllk",
        "kddddddddddddddk",
        "kkkkkkkkkkkkkkkk",
    ], {"k": K, "m": 7, "w": 12, "l": 9, "d": 3})
    return cv


ITEMS = {
    "ev_autopsy": ev_autopsy,
    "ev_scarf": ev_scarf,
    "ev_list": ev_list,
    "ev_receipt": ev_receipt,
    "ev_blackout": ev_blackout,
    "ev_badgelog": ev_badgelog,
    "ev_text": ev_text,
    "ev_owl": ev_owl,
}


def build(name, style="pixel"):
    cv = ITEMS[name]()
    cv.outline(K)
    if style == "silhouette":
        cv.reduce([0, 8, 15])
    return cv
