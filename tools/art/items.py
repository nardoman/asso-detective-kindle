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


# ---- the opera story ----
def ev_report():
    cv = Canvas(IW, IH)
    cv.poly([(2, 4), (9, 4), (11, 6), (21, 6), (21, 22), (2, 22)], fill=6, outline=K)   # folder
    cv.rect(4, 2, 15, 18, fill=W, outline=K)                     # sheet sticking out
    for y in (5, 8):
        cv.line([(6, y), (16, y)], 9)
    cv.rect(2, 10, 20, 12, fill=8, outline=K)                    # front flap
    cv.stamp(8, 11, ["...k...", "..kmk..", "kkmmmkk", ".kmmmk.", ".kmkmk.", "kk...kk"],
             {"k": K, "m": 12})                                  # police star
    cv.line([(5, 19), (18, 19)], 4)
    return cv


def ev_sheet():
    cv = Canvas(IW, IH)
    sheet(cv, 2, 1, 20, 22)
    for y in (5, 7, 9, 11, 13):                                  # the staff
        cv.line([(4, y), (19, y)], 8)
    cv.rect(6, 10, 3, 2, fill=K)
    cv.line([(8, 4), (8, 10)], K)
    cv.rect(11, 8, 3, 2, fill=K)
    cv.line([(13, 3), (13, 8)], K)
    cv.rect(15, 12, 3, 2, fill=K)
    cv.line([(17, 6), (17, 12)], K)
    cv.line([(13, 3), (17, 6)], K)
    for x in range(4, 18, 3):                                    # "Please, a role!"
        cv.line([(x, 17), (x + 1, 16)], 4)
    cv.ellipse(13, 17, 19, 22, outline=9)                        # fingerprint
    cv.ellipse(15, 18, 17, 21, outline=9)
    return cv


def ev_selfie():
    cv = Canvas(IW, IH)
    cv.rect(0, 4, 24, 16, fill=2, outline=K)                     # phone on its side
    cv.rect(2, 6, 20, 12, fill=12, outline=K)
    cv.rect(14, 7, 7, 6, fill=K, outline=K)                      # the open, empty prompt box
    cv.rect(15, 8, 5, 4, fill=4)
    for x, h in ((3, 7), (7, 6), (11, 7)):                       # the chorus
        cv.rect(x, 18 - h, 3, h, fill=6, outline=K)
        cv.rect(x, 18 - h - 3, 3, 3, fill=13, outline=K)
    cv.line([(5, 9), (5, 7)], K)                                 # a waving arm in the back row
    cv.rect(22, 10, 1, 3, fill=8)
    return cv


def ev_intercom():
    cv = Canvas(IW, IH)
    cv.rect(2, 2, 14, 14, fill=11, outline=K)                    # the intercom
    for y in (5, 8, 11):
        cv.line([(4, y), (10, y)], 4)
    cv.rect(11, 9, 3, 3, fill=2, outline=K)
    cv.poly([(10, 14), (21, 14), (21, 23), (10, 23)], fill=W, outline=K)  # the log printout
    for y in (16, 18, 20):
        cv.line([(12, y), (19, y)], 8)
    cv.rect(12, 16, 3, 1, fill=K)
    cv.line([(17, 4), (20, 2)], K)                               # "COFFEE?!" shouted
    cv.line([(18, 7), (22, 7)], K)
    cv.line([(17, 10), (20, 12)], K)
    return cv


def ev_trapdoor():
    cv = Canvas(IW, IH)
    cv.poly([(2, 20), (6, 6), (18, 6), (22, 20)], fill=6, outline=K)     # the hatch in the floor
    for x in (8, 12, 16):
        cv.line([(x - 2, 19), (x, 7)], 4)
    cv.poly([(4, 8), (8, 1), (20, 1), (18, 8)], fill=1, outline=K)       # the open latch side
    cv.ellipse(9, 13, 15, 17, outline=12)                        # ring handle
    cv.rect(3, 20, 18, 3, fill=3, outline=K)
    return cv


def ev_button():
    cv = Canvas(IW, IH)
    cv.ellipse(2, 2, 21, 21, fill=12, outline=K)
    cv.ellipse(4, 4, 19, 19, outline=9)
    cv.stamp(7, 6, [".k....k..", "k.k..k.k.", "k..kk..k.", "k..kk..k.", "k..kk..k.", ".k.kk.k..",
                    "..kkkk...", "...kk...."], {"k": K})          # the lyre
    cv.px(6, 5, W)
    cv.px(7, 4, W)
    return cv


def ev_letter():
    cv = Canvas(IW, IH)
    cv.poly([(1, 10), (22, 10), (22, 23), (1, 23)], fill=12, outline=K)  # envelope
    cv.line([(1, 10), (11, 18), (22, 10)], K)
    sheet(cv, 4, 0, 16, 15)
    for y in (4, 6, 8):
        cv.line([(6, y), (16, y)], 8)
    cv.rect(13, 10, 5, 3, fill=4, outline=K)                     # the Suggeritron, drawn on the draft
    cv.px(15, 11, W)
    return cv


def ev_promptbook():
    cv = Canvas(IW, IH)
    cv.poly([(2, 6), (16, 2), (22, 6), (8, 10)], fill=14, outline=K)     # top edge of the pages
    cv.poly([(2, 6), (8, 10), (8, 22), (2, 18)], fill=4, outline=K)      # spine
    cv.poly([(8, 10), (22, 6), (22, 18), (8, 22)], fill=4, outline=K)    # cover
    for x in (11, 14, 17, 20):
        cv.line([(x, 11 - (x - 8) // 4), (x, 19 - (x - 8) // 4)], 3)
    cv.poly([(19, 15), (22, 13), (22, 18), (20, 18)], fill=W)            # dented, powdered corner
    cv.px(18, 17, W)
    cv.px(21, 19, W)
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
    "ev_report": ev_report,
    "ev_sheet": ev_sheet,
    "ev_selfie": ev_selfie,
    "ev_intercom": ev_intercom,
    "ev_trapdoor": ev_trapdoor,
    "ev_button": ev_button,
    "ev_letter": ev_letter,
    "ev_promptbook": ev_promptbook,
}


# ---- the sample event "The Judge's Cake" (pack art of events/src/ev-cake) ----
def ev_label():
    cv = Canvas(IW, IH)
    cv.poly([(1, 6), (16, 6), (22, 12), (16, 18), (1, 18)], fill=W, outline=K)   # a paper tag
    cv.ellipse(15, 10, 18, 13, fill=8, outline=K)                                 # its hole
    cv.line([(18, 11), (22, 1)], 5)                                                # the string
    cv.rect(3, 8, 3, 3, fill=K)                                                    # a tiny "!"
    for y in (9, 12, 15):
        cv.line([(7, y), (13, y)], 6)
    cv.line([(3, 13), (5, 13)], 6)
    cv.line([(3, 15), (5, 15)], 6)
    return cv


def ev_napkin():
    cv = Canvas(IW, IH)
    cv.poly([(12, 2), (22, 12), (12, 22), (2, 12)], fill=12, outline=K)           # folded napkin
    cv.line([(3, 12), (21, 12)], 9)
    cv.poly([(4, 12), (12, 4), (20, 12)], fill=13)
    for x, y in ((8, 9), (14, 7), (16, 15), (9, 15), (12, 18)):                   # gold glitter
        cv.stamp(x - 1, y - 1, [".k.", "kwk", ".k."], {"k": 4, "w": W})
    return cv


EVENT_ITEMS = {"ev_label": ev_label, "ev_napkin": ev_napkin}


def build(name, style="pixel"):
    cv = (ITEMS.get(name) or EVENT_ITEMS[name])()
    cv.outline(K)
    if style == "silhouette":
        cv.reduce([0, 8, 15])
    return cv
