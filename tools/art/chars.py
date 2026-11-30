"""Portraits (64x88 bust shots, transparent background), built from parts.

Every character has a base (body, neck, ears, head, hair, clothing and prop)
drawn the same way for every expression. An expression only chooses the brows,
eyes and mouth stamps (small ASCII art) and a few small extras (sweat drop,
blush, tears, a hand), so the four expressions of a character stay consistent.
"""
from .pix import Canvas, K, W

PW, PH = 64, 88
FX, FY = 22, 24          # face origin: brows at FY, eyes at FY+3, nose FY+9, mouth FY+11

# ---- face parts (left side; the right brow/eye is placed at +9 and mirrored if asked) ----
BROWS = {
    "flat": (0, ["ddddd"]),
    "thick": (0, ["ddddd", "ddddd"]),
    "high": (-2, ["ddddd"]),
    "arch": (-1, [".ddd.", "d...d"]),
    "worry": (0, ["...dd", "ddd.."]),
    "angry": (0, ["dd...", "..ddd"]),
    # wider than 5: the inner ends reach the middle, so the two brows meet above the nose
    "furious": (-2, ["dd.....", "dddd...", ".ddddd.", "...dddd", ".....dd"]),
}
EYES = {  # name: (dy, rows, mirror on the right side)
    "open": (0, [".kkk.", "kwkkk", "kkkkk", ".kkk."], False),
    "wide": (0, [".kkk.", "kwwwk", "kwkwk", "kwwwk", ".kkk."], False),
    "half": (1, ["kkkkk", "kwkkk", ".kkk."], False),
    "happy": (1, ["..k..", ".k.k.", "k...k"], False),
    "closed": (2, ["kkkkk", "....."], False),
    "shut": (1, ["kkkkk", "k.k.k"], False),
    "cry": (0, ["k....", ".kk..", "...kk", ".kk..", "k...."], True),
    "x": (0, ["k...k", ".k.k.", "..k..", ".k.k.", "k...k"], False),
    "down": (2, ["kkkkk", ".kkk."], False),
    "glare": (1, ["kk...", "kkkkk", "kkkwk", ".kkk."], True),
    "teary": (1, [".kkk.", "k...k", "kkwkk", "kkkkk", ".mmm."], False),
}
MOUTHS = {
    "smile": ["k......k", ".kkkkkk."],
    "flat": [".kkkkkk."],
    "small": ["..kkkk.."],
    "grin": ["kkkkkkkk", "kwwwwwwk", ".kkkkkk."],
    "smirk": [".......k", "..kkkkk."],
    "o": [".kkkk.", "kddddk", "kddddk", ".kkkk."],
    "small_o": [".kk.", "k..k", ".kk."],
    "wobble": [".kk..kk.", "k..kk..k"],
    "frown": [".kkkkkk.", "k......k"],
    "shout": ["kkkkkkkk", "kddddddk", ".kddddk.", "..kkkk.."],
    "wail": ["kkkkkkkk", "kddddddk", "kdwwwwdk", ".kkkkkk."],
    "teeth": ["kkkkkkkk", "kwkwkwkk", "kkkkkkkk"],
    "pucker": ["..kkkk..", ".kmmmmk.", "kmmddmmk", ".kmmmmk.", "..kkkk.."],
    "growl": ["..kkkkkk..", ".kwkwkwwk.", "kkkkkkkkkk", "k.kwkwkk.k", "k..kkkk..k"],
    "sob": ["...kkkk...", "..kddddk..", ".kddddddk.", "kddkkkkddk", "kkk....kkk"],
}
SWEAT = ["...k...", "..kwk..", ".kwwwk.", "kwwwwwk", "kwwwwwk", ".kwwwk.", "..kkk.."]
BLUSH = ["m.m.m", ".m.m."]
TEAR = ["kwk", "kwk", "kwk", ".k."]
VEIN = ["k.k.k", ".k.k.", "k.k.k"]
ZZZ_BIG = ["kkkkk", "...k.", "..k..", ".k...", "kkkkk"]
ZZZ_SMALL = ["kkkk", "..k.", ".k..", "kkkk"]
FINGER = [".kkk.", "ksssk", "ksssk", "ksssk", "ksssk", "ksssk", "ksssk", "ksssk", "ksssk"]
VEIN_BIG = [".kk.kk.", "kwk.kwk", "kk...kk", ".......", "kk...kk", "kwk.kwk", ".kk.kk."]
TEAR_STREAM = ["kwk"] * 11 + ["kwk", ".k."]
GLOOM = ["k.k.k", "k.k.k", "k.k.k", "....."]
SSS = [".kk", "k..", ".k.", "..k", "kk."]
NOTE = ["..kkk", "..k.k", "..k..", "..k..", "kkk..", "kkk.."]
SPARKLE = ["..k..", "..k..", "kkkkk", "..k..", "..k.."]
LYRE = [".mmm.", "mkmkm", "mkmkm", "mmkmm", ".mmm."]
THREAD = [".k.", "k.k", ".k."]
POST_OUTLINE = ("zzz", "notes", "sparkle")    # drawn after the outline, so they stay thin


def face_palette(spec):
    return {"k": K, "w": W, "d": spec.get("brow", 2), "s": spec["skin"], "n": spec["skin"] - 3, "m": 9}


def sil_palette(spec):
    """Silhouette style: features become white slits on the dark shape."""
    return {"k": W, "w": None, "d": W, "s": None, "n": None, "m": None}


def draw_face(cv, spec, expr, pal):
    brows, eyes, mouth = expr["brows"], expr["eyes"], expr["mouth"]
    if isinstance(brows, str):
        brows = (brows, brows)
    for side, name in enumerate(brows):
        dy, rows = BROWS[name]
        # a brow wider than 5 keeps its outer end and grows towards the nose
        x = FX + 3 + (9 - (len(rows[0]) - 5)) * side
        cv.stamp(x, FY + dy + spec.get("brow_dy", 0), rows, pal, mirror=bool(side))
    dy, rows, mir = EYES[eyes]
    for side in (0, 1):
        cv.stamp(FX + 3 + 9 * side, FY + 3 + dy, rows, pal, mirror=mir and bool(side))
    if pal.get("n") is not None:
        cv.stamp(FX + 9, FY + 9, ["nn"], pal)
    rows = MOUTHS[mouth]
    cv.stamp(FX + 10 - len(rows[0]) // 2, FY + 11 + spec.get("mouth_dy", 0), rows, pal)


def draw_extras(cv, spec, expr, pal):
    for e in expr.get("extras", ()):
        if e == "sweat":
            cv.stamp(51, FY - 9, SWEAT, pal)
        elif e == "sweat2":
            cv.stamp(51, FY - 9, SWEAT, pal)
            cv.stamp(6, FY - 6, SWEAT, pal)
        elif e == "blush":
            cv.stamp(FX + 1, FY + 8, BLUSH, pal)
            cv.stamp(FX + 14, FY + 8, BLUSH, pal)
        elif e == "tears":
            cv.stamp(FX + 4, FY + 8, TEAR, pal)
            cv.stamp(FX + 13, FY + 8, TEAR, pal)
        elif e == "vein":
            cv.stamp(40, FY - 6, VEIN, pal)
        elif e in POST_OUTLINE:
            pass  # drawn after the outline, see build_expr
        elif e == "shush":
            fist = pal.get("s")
            cv.ellipse(25, 45, 39, 57, fill=2 if fist is None else fist, outline=W if fist is None else K)
            cv.stamp(FX + 8, FY + 8, FINGER, pal)
        elif e == "shush2":
            # forearm rising from the lower left, fist at the chin, index finger across the lips
            skin = pal.get("s")
            fill, edge = (2, W) if skin is None else (skin, K)
            sleeve = 2 if skin is None else spec["suit"] + 1
            cv.poly([(6, 87), (10, 74), (22, 54), (30, 50), (34, 56), (24, 70), (20, 87)],
                    fill=sleeve, outline=edge)
            cv.ellipse(24, 43, 38, 55, fill=fill, outline=edge)                       # fist
            cv.line([(27, 48), (35, 48)], edge)
            cv.rect(31, FY + 6, 3, 14, fill=fill, outline=edge)                       # index finger
            cv.px(32, FY + 7, 15 if skin is not None else 2)                          # nail
        elif e == "steam":
            for (x0, y0) in ((3, 2), (49, 3)):
                cv.ellipse(x0, y0 + 2, x0 + 6, y0 + 8, fill=W, outline=K)
                cv.ellipse(x0 + 4, y0, x0 + 11, y0 + 7, fill=W, outline=K)
                cv.ellipse(x0 + 2, y0 + 5, x0 + 9, y0 + 11, fill=W, outline=K)
                cv.rect(x0 + 3, y0 + 4, 5, 3, fill=W)
        elif e == "vein_big":
            cv.stamp(40, FY - 11, VEIN_BIG, pal)
        elif e == "tearstream":
            cv.stamp(FX + 3, FY + 9, TEAR_STREAM, pal)
        elif e == "gloom":
            cv.stamp(FX + 8, FY - 7, GLOOM, pal)
        elif e in HANDS:
            pass  # drawn by draw_hands, before the outline
        else:
            raise ValueError("unknown extra " + e)


# ---- hands and arms that belong to an expression (drawn on the base layer) ----
def hand_point(cv, spec):
    """Arm raised towards the viewer's right, index finger pointing up and out."""
    cv.poly([(42, 66), (50, 60), (58, 50), (63, 54), (58, 66), (50, 76)], fill=spec["suit"], outline=K)
    cv.rect(53, 44, 9, 9, fill=spec["skin"], outline=K)       # fist
    cv.rect(57, 33, 4, 12, fill=spec["skin"], outline=K)      # index finger
    cv.line([(54, 47), (60, 47)], K)


def hand_flourish(cv, spec):
    """Open palm raised beside the face (theatrical)."""
    cv.poly([(46, 70), (52, 58), (58, 48), (63, 52), (58, 64), (52, 78)], fill=spec["suit"], outline=K)
    cv.ellipse(52, 36, 62, 50, fill=spec["skin"], outline=K)
    for x in (53, 56, 59):
        cv.rect(x, 30, 3, 8, fill=spec["skin"], outline=K)


def hand_head(cv, spec):
    """Back of the hand on the forehead (fainting)."""
    cv.poly([(4, 70), (6, 50), (14, 30), (20, 32), (14, 56), (12, 74)], fill=spec["suit"], outline=K)
    cv.ellipse(14, 14, 30, 24, fill=spec["skin"], outline=K)


HANDS = {"point": hand_point, "flourish": hand_flourish, "hand_head": hand_head}


# ---- shared base parts ----
def body(cv, spec):
    cv.poly([(1, 87), (3, 72), (10, 64), (22, 58), (42, 58), (54, 64), (61, 72), (63, 87)],
            fill=spec["suit"], outline=K)


def neck_ears_head(cv, spec):
    s = spec["skin"]
    cv.rect(27, 44, 11, 16, fill=s, outline=K)
    cv.ellipse(13, 27, 20, 38, fill=s, outline=K)
    cv.ellipse(44, 27, 51, 38, fill=s, outline=K)
    cv.ellipse(17, 12, 47, 50, fill=s, outline=K)
    cv.line([(17, 32), (18, 32)], s)  # soften where the ears join the head
    cv.line([(46, 32), (47, 32)], s)


def shirt_v(cv, spec, collar=W):
    cv.poly([(25, 58), (39, 58), (32, 78)], fill=collar, outline=K)


def lapels(cv, spec, c):
    cv.poly([(22, 58), (25, 58), (31, 78), (26, 87), (18, 66)], fill=c, outline=K)
    cv.poly([(42, 58), (39, 58), (33, 78), (38, 87), (46, 66)], fill=c, outline=K)


# ---- characters ----
def base_ace(cv, s):
    cv.ellipse(15, 6, 49, 34, fill=s["hair"], outline=K)       # back of the hair
    body(cv, s)
    shirt_v(cv, s)
    cv.poly([(30, 60), (34, 60), (35, 74), (32, 79), (29, 74)], fill=2, outline=K)  # tie
    for y in (64, 68, 72):
        cv.line([(31, y), (33, y)], 5)
    lapels(cv, s, s["suit"] - 1)
    cv.stamp(18, 68, ["..k..", ".kkk.", "kkkkk", "..k..", ".kkk."], {"k": K})  # spade pin
    neck_ears_head(cv, s)
    cv.poly([(17, 27), (17, 17), (24, 10), (40, 9), (47, 16), (47, 26), (43, 19), (37, 22),
             (32, 16), (26, 21), (21, 19)], fill=s["hair"], outline=K)
    cv.poly([(29, 10), (32, 1), (38, 2), (35, 10)], fill=s["hair"], outline=K)       # cowlick


def base_judge(cv, s):
    wig = 14
    cv.ellipse(9, 4, 55, 52, fill=wig, outline=K)
    for y in range(18, 62, 8):                                     # side curls
        cv.ellipse(6, y, 18, y + 9, fill=wig, outline=9)
        cv.ellipse(46, y, 58, y + 9, fill=wig, outline=9)
    cv.poly([(1, 87), (4, 70), (12, 62), (22, 58), (42, 58), (52, 62), (60, 70), (63, 87)],
            fill=s["suit"], outline=K)                             # robe
    for x in (12, 20, 44, 52):
        cv.line([(x, 66), (x - 2 if x < 32 else x + 2, 87)], 3)
    neck_ears_head(cv, s)
    cv.rect(28, 58, 4, 12, fill=W, outline=K)                      # collar bands
    cv.rect(33, 58, 4, 12, fill=W, outline=K)
    cv.ellipse(15, 4, 49, 22, fill=wig, outline=K)                 # wig top
    for x in range(17, 46, 7):
        cv.ellipse(x, 15, x + 7, 22, fill=wig, outline=9)          # front curls
    cv.ellipse(23, 26, 31, 34, outline=K)                          # round spectacles
    cv.ellipse(32, 26, 40, 34, outline=K)
    cv.line([(31, 29), (32, 29)], K)


def base_student(cv, s):
    cv.ellipse(14, 6, 50, 34, fill=s["hair"], outline=K)
    body(cv, s)
    for x in range(6, 60, 4):                                      # sweater ribs
        cv.line([(x, 82), (x, 86)], s["suit"] - 2)
    neck_ears_head(cv, s)
    cv.poly([(16, 28), (16, 14), (24, 7), (40, 7), (48, 14), (48, 28), (45, 21), (42, 23),
             (39, 19), (35, 23), (32, 19), (28, 23), (25, 19), (21, 23), (19, 20)],
            fill=s["hair"], outline=K)
    scarf = Canvas(PW, PH)
    scarf.poly([(40, 54), (48, 52), (60, 70), (54, 75)], fill=7, outline=K)          # over the shoulder
    scarf.poly([(18, 52), (46, 52), (48, 62), (16, 62)], fill=7, outline=K)          # wrap
    scarf.poly([(20, 60), (29, 60), (30, 87), (19, 87)], fill=7, outline=K)          # tails
    scarf.poly([(26, 60), (34, 60), (40, 86), (31, 87)], fill=7, outline=K)
    scarf.pattern_inside([[7], [7], [5], [5]])
    cv.paste(scarf, 0, 0)


def base_custodian(cv, s):
    body(cv, s)
    cv.poly([(22, 58), (42, 58), (38, 64), (26, 64)], fill=6, outline=K)              # collar
    for y in (68, 76, 84):
        cv.rect(31, y, 3, 3, fill=12, outline=K)                   # brass buttons
    cv.stamp(10, 66, ["kkkkk", "kmmmk", "kmmmk", ".kmk.", "..k.."], {"k": K, "m": 12})  # badge
    neck_ears_head(cv, s)
    cv.ellipse(14, 20, 21, 32, fill=10, outline=K)                 # grey tufts
    cv.ellipse(43, 20, 50, 32, fill=10, outline=K)
    cv.poly([(14, 20), (16, 8), (24, 3), (40, 3), (48, 8), (50, 20)], fill=3, outline=K)  # cap
    cv.rect(15, 15, 35, 5, fill=1, outline=K)
    cv.poly([(13, 20), (51, 20), (54, 23), (10, 23)], fill=1, outline=K)              # visor
    cv.stamp(30, 6, ["..k..", ".kmk.", "kmmmk", ".kmk.", "..k.."], {"k": K, "m": 12})
    # the torch, held across the chest, lens to the left
    cv.rect(28, 70, 26, 7, fill=8, outline=K)
    cv.rect(20, 67, 9, 13, fill=10, outline=K)
    cv.rect(18, 69, 3, 9, fill=W, outline=K)
    cv.rect(36, 72, 6, 3, fill=W)                                  # name label
    cv.ellipse(43, 66, 54, 80, fill=s["skin"], outline=K)          # hand
    cv.line([(46, 70), (52, 70)], K)
    cv.line([(46, 74), (52, 74)], K)


def mustache_custodian(cv, s, pal):
    cv.poly([(22, 35), (25, 32), (31, 31), (33, 31), (39, 32), (42, 35), (37, 35), (32, 33), (27, 35)],
            fill=10 if pal.get("s") is not None else None, outline=K if pal.get("s") is not None else None)


def base_director(cv, s):
    cv.ellipse(15, 8, 49, 32, fill=s["hair"], outline=K)
    cv.ellipse(24, 0, 40, 13, fill=s["hair"], outline=K)           # bun
    cv.line([(18, 4), (46, 9)], 12, width=2)                       # pencil in the bun
    body(cv, s)
    cv.poly([(22, 58), (42, 58), (38, 76), (26, 76)], fill=12, outline=K)             # blouse
    lapels(cv, s, s["suit"] + 1)
    neck_ears_head(cv, s)
    for x in range(26, 40, 3):                                     # pearls
        cv.rect(x, 58, 3, 3, fill=W, outline=K)
    cv.rect(15, 37, 3, 3, fill=W, outline=K)                       # earrings
    cv.rect(47, 37, 3, 3, fill=W, outline=K)
    cv.poly([(17, 27), (18, 14), (32, 10), (46, 14), (47, 27), (43, 18), (32, 14), (21, 18)],
            fill=s["hair"], outline=K)


def base_prosecutor(cv, s):
    cv.poly([(0, 87), (0, 62), (5, 40), (17, 56), (47, 56), (58, 40), (63, 62), (63, 87)],
            fill=1, outline=K)                                     # cape
    cv.poly([(5, 40), (17, 56), (11, 64), (3, 58)], fill=8, outline=K)                 # collar lining
    cv.poly([(58, 40), (47, 56), (53, 64), (61, 58)], fill=8, outline=K)
    cv.ellipse(15, 6, 49, 30, fill=s["hair"], outline=K)
    cv.poly([(8, 87), (10, 70), (16, 64), (24, 59), (40, 59), (48, 64), (54, 70), (56, 87)],
            fill=s["suit"], outline=K)
    shirt_v(cv, s)
    cv.poly([(25, 60), (32, 63), (39, 60), (39, 67), (32, 64), (25, 67)], fill=1, outline=K)  # bow tie
    lapels(cv, s, s["suit"] + 2)
    cv.stamp(42, 68, [".k.k.", "kmkmk", ".kmk.", "..k.."], {"k": K, "m": 10})  # carnation
    neck_ears_head(cv, s)
    cv.poly([(17, 24), (17, 14), (26, 7), (42, 7), (48, 14), (48, 24), (44, 16), (30, 13), (20, 18)],
            fill=s["hair"], outline=K)
    cv.poly([(30, 13), (37, 13), (35, 20), (32, 24), (30, 22), (32, 19)], fill=s["hair"], outline=K)


def mustache_prosecutor(cv, s, pal):
    c = K if pal.get("s") is not None else None
    if c is not None:
        cv.stamp(FX + 4, FY + 10, ["k..........k", ".kkkk..kkkk."], {"k": c})


# ---- the opera story cast ----
def base_singer(cv, s):
    hair = s["hair"]
    cv.poly([(14, 22), (18, 10), (46, 10), (50, 22), (52, 48), (57, 70), (45, 72), (43, 62),
             (21, 62), (19, 72), (7, 70), (12, 48)], fill=hair, outline=K)          # long hair behind
    body(cv, s)
    cv.poly([(24, 58), (40, 58), (36, 64), (28, 64)], fill=W, outline=K)              # collar
    cv.poly([(20, 66), (44, 66), (48, 87), (16, 87)], fill=14, outline=K)             # apron (she mops)
    cv.line([(22, 66), (25, 58)], K)
    cv.line([(42, 66), (39, 58)], K)
    cv.rect(27, 74, 10, 7, fill=12, outline=K)                     # apron pocket
    neck_ears_head(cv, s)
    cv.rect(15, 37, 2, 4, fill=12, outline=K)                      # drop earrings
    cv.rect(48, 37, 2, 4, fill=12, outline=K)
    cv.poly([(17, 30), (17, 17), (24, 12), (40, 12), (47, 17), (47, 30), (45, 21), (38, 19),
             (32, 22), (26, 19), (20, 22)], fill=hair, outline=K)  # fringe, parted in the middle
    band = Canvas(PW, PH)                                          # polka-dot bandana, knot on top
    band.poly([(16, 18), (21, 9), (32, 6), (43, 9), (48, 18), (42, 14), (22, 14)], fill=W, outline=K)
    band.ellipse(40, 1, 47, 8, fill=W, outline=K)
    band.poly([(46, 3), (54, 0), (53, 6)], fill=W, outline=K)
    band.poly([(46, 6), (53, 9), (49, 12)], fill=W, outline=K)
    band.pattern_inside([[W, W, W], [W, 9, W], [W, W, W]])
    cv.paste(band, 0, 0)


def base_tenor(cv, s):
    hair = s["hair"]
    cv.ellipse(13, 4, 51, 34, fill=hair, outline=K)                # big curly mane
    for x in range(14, 50, 7):
        cv.ellipse(x, 2, x + 8, 10, fill=hair, outline=K)
    body(cv, s)
    cv.poly([(25, 58), (39, 58), (32, 72)], fill=W, outline=K)    # shirt
    lapels(cv, s, s["suit"] + 1)
    neck_ears_head(cv, s)
    cv.poly([(17, 26), (17, 14), (24, 8), (40, 8), (47, 14), (47, 26), (44, 18), (38, 15),
             (33, 19), (28, 14), (21, 19)], fill=hair, outline=K)
    cv.poly([(24, 9), (30, 0), (40, 2), (34, 6), (30, 12)], fill=hair, outline=K)      # the quiff
    scarf = Canvas(PW, PH)                                         # longer than Rufus's: two coils,
    scarf.poly([(16, 48), (48, 48), (50, 56), (14, 56)], fill=12, outline=K)          # three tails
    scarf.poly([(14, 55), (50, 55), (52, 64), (12, 64)], fill=12, outline=K)
    scarf.poly([(44, 52), (52, 50), (63, 62), (63, 74), (56, 70)], fill=12, outline=K)  # over the shoulder
    scarf.poly([(14, 62), (23, 62), (24, 87), (12, 87)], fill=12, outline=K)
    scarf.poly([(22, 62), (31, 62), (36, 87), (25, 87)], fill=12, outline=K)
    scarf.pattern_inside([[12], [12], [9], [12], [12], [W]])
    cv.paste(scarf, 0, 0)
    for x in (13, 16, 19, 22, 26, 29, 32, 35):                     # fringe at the bottom
        cv.px(x, 86, W)


def base_stagemanager(cv, s):
    hair = s["hair"]
    cv.ellipse(15, 8, 49, 32, fill=hair, outline=K)
    cv.poly([(44, 14), (56, 10), (60, 26), (54, 44), (50, 30)], fill=hair, outline=K)  # ponytail
    cv.rect(46, 13, 5, 5, fill=12, outline=K)                      # hair tie
    body(cv, s)
    cv.poly([(24, 58), (40, 58), (32, 64)], fill=s["suit"] - 1, outline=K)            # crew neck
    cv.rect(10, 70, 16, 6, fill=W, outline=K)                      # STAFF label
    for x in (12, 15, 18, 21):
        cv.line([(x, 72), (x + 1, 73)], K)
    cv.line([(28, 60), (36, 74)], 10)                              # lanyard
    cv.line([(36, 60), (36, 74)], 10)
    cv.ellipse(31, 72, 41, 82, fill=W, outline=K)                  # stopwatch: she counts down
    cv.line([(36, 77), (36, 74)], K)
    cv.line([(36, 77), (39, 77)], K)
    cv.rect(35, 70, 3, 2, fill=10, outline=K)
    neck_ears_head(cv, s)
    cv.poly([(17, 27), (17, 16), (26, 9), (40, 9), (47, 16), (47, 24), (40, 16), (30, 16),
             (22, 20)], fill=hair, outline=K)
    cv.line([(15, 26), (16, 14), (24, 7), (40, 7), (48, 14), (49, 26)], K, width=2)    # headset band
    cv.ellipse(10, 26, 20, 40, fill=2, outline=K)                  # ear cup
    cv.rect(46, 29, 4, 8, fill=2, outline=K)
    cv.line([(15, 39), (19, 42), (24, 42)], K, width=2)            # microphone arm
    cv.rect(23, 40, 4, 4, fill=2, outline=K)


def base_prompter(cv, s):
    body(cv, s)
    cv.poly([(20, 56), (44, 56), (42, 64), (22, 64)], fill=s["suit"] + 2, outline=K)  # stand collar
    for x in (3, 49):                                              # epaulettes with fringes
        cv.rect(x, 63, 12, 4, fill=12, outline=K)
        for k in range(0, 12, 3):
            cv.line([(x + k + 1, 67), (x + k + 1, 70)], 12)
    cv.line([(32, 64), (32, 87)], K)                               # coat opening
    lyre = {"k": K, "m": 12}
    for y in (67, 74, 81):                                         # brass lyre buttons
        cv.stamp(24, y, LYRE, lyre)
    cv.stamp(36, 67, LYRE, lyre)
    cv.stamp(36, 74, LYRE, lyre)
    cv.stamp(37, 82, THREAD, {"k": 9})                             # the third one is missing
    neck_ears_head(cv, s)
    cv.ellipse(13, 22, 21, 36, fill=11, outline=K)                 # white tufts, bald on top
    cv.ellipse(43, 22, 51, 36, fill=11, outline=K)
    cv.rect(26, 15, 3, 2, fill=W)                                  # shine on the dome
    cv.px(30, 14, W)
    cv.ellipse(22, 17, 30, 22, fill=13, outline=K)                 # reading glasses pushed up
    cv.ellipse(34, 17, 42, 22, fill=13, outline=K)
    cv.line([(30, 19), (34, 19)], K)


def after_prompter(cv, s, pal):
    """A thin moustache, drawn over the face so every expression keeps it."""
    c = K if pal.get("s") is not None else None
    if c is not None:
        cv.stamp(FX + 6, FY + 10, ["kkkk..kkkk"], {"k": 10})


CHARS = {
    "ace": {"base": base_ace, "skin": 13, "suit": 6, "hair": 3, "brow": 2,
            "expr": {
                "normal": {"brows": "flat", "eyes": "open", "mouth": "smile"},
                "confident": {"brows": ("flat", "high"), "eyes": "half", "mouth": "grin"},
                "sweat": {"brows": "worry", "eyes": "open", "mouth": "wobble", "extras": ["sweat"]},
                "point": {"brows": "angry", "eyes": "open", "mouth": "shout", "extras": ["point"]},
            }},
    "judge": {"base": base_judge, "skin": 13, "suit": 1, "brow": 8,
              "expr": {
                  "normal": {"brows": "flat", "eyes": "open", "mouth": "flat"},
                  "surprised": {"brows": "high", "eyes": "wide", "mouth": "o"},
                  "stern": {"brows": "angry", "eyes": "half", "mouth": "frown"},
                  "sleepy": {"brows": "flat", "eyes": "closed", "mouth": "small_o", "extras": ["zzz"]},
              }},
    "student": {"base": base_student, "skin": 13, "suit": 10, "hair": 2, "brow": 2,
                "expr": {
                    "normal": {"brows": "worry", "eyes": "open", "mouth": "small"},
                    "blush": {"brows": "worry", "eyes": "down", "mouth": "wobble", "extras": ["blush"]},
                    "happy": {"brows": "high", "eyes": "happy", "mouth": "grin", "extras": ["blush"]},
                    "cry": {"brows": "worry", "eyes": "cry", "mouth": "wail", "extras": ["tears"]},
                }},
    "custodian": {"base": base_custodian, "after": mustache_custodian, "skin": 13, "suit": 4,
                  "brow": 9, "mouth_dy": 2,
                  "expr": {
                      "normal": {"brows": "thick", "eyes": "open", "mouth": "flat"},
                      "smug": {"brows": ("thick", "high"), "eyes": "half", "mouth": "smirk"},
                      "sweat": {"brows": "worry", "eyes": "open", "mouth": "wobble", "extras": ["sweat"]},
                      "breakdown": {"brows": "worry", "eyes": "wide", "mouth": "teeth",
                                    "extras": ["sweat2"]},
                  }},
    "director": {"base": base_director, "skin": 13, "suit": 6, "hair": 4, "brow": 3,
                 "expr": {
                     "normal": {"brows": "flat", "eyes": "half", "mouth": "flat"},
                     "shush": {"brows": "high", "eyes": "closed", "mouth": "pucker", "extras": ["shush2"]},
                     "angry": {"brows": "furious", "eyes": "glare", "mouth": "growl",
                               "extras": ["vein_big", "steam"]},
                     "sad": {"brows": "worry", "eyes": "teary", "mouth": "sob",
                             "extras": ["tearstream", "gloom"]},
                 }},
    "prosecutor": {"base": base_prosecutor, "after": mustache_prosecutor, "skin": 13, "suit": 3,
                   "hair": 1, "brow": 1, "mouth_dy": 2,
                   "expr": {
                       "normal": {"brows": "arch", "eyes": "half", "mouth": "smirk"},
                       "dramatic": {"brows": "high", "eyes": "open", "mouth": "shout", "extras": ["flourish"]},
                       "sweat": {"brows": "worry", "eyes": "wide", "mouth": "wobble", "extras": ["sweat"]},
                       "faint": {"brows": "worry", "eyes": "x", "mouth": "o",
                                 "extras": ["hand_head", "sweat"]},
                   }},
    "singer": {"base": base_singer, "skin": 13, "suit": 7, "hair": 4, "brow": 3,
               "expr": {
                   "normal": {"brows": "flat", "eyes": "open", "mouth": "small"},
                   "nervous": {"brows": "worry", "eyes": "wide", "mouth": "wobble", "extras": ["sweat"]},
                   "sing": {"brows": "high", "eyes": "closed", "mouth": "o", "extras": ["notes"]},
                   "happy": {"brows": "high", "eyes": "happy", "mouth": "grin", "extras": ["blush"]},
               }},
    "tenor": {"base": base_tenor, "skin": 13, "suit": 2, "hair": 3, "brow": 2,
              "expr": {
                  "normal": {"brows": "arch", "eyes": "half", "mouth": "smirk"},
                  "proud": {"brows": "high", "eyes": "shut", "mouth": "grin", "extras": ["sparkle"]},
                  "sweat": {"brows": "worry", "eyes": "open", "mouth": "wobble", "extras": ["sweat"]},
                  "shock": {"brows": "high", "eyes": "wide", "mouth": "wail", "extras": ["sweat2"]},
              }},
    "stagemanager": {"base": base_stagemanager, "skin": 13, "suit": 2, "hair": 5, "brow": 3,
                     "expr": {
                         "normal": {"brows": "flat", "eyes": "open", "mouth": "flat"},
                         "stressed": {"brows": "worry", "eyes": "wide", "mouth": "teeth",
                                      "extras": ["sweat"]},
                         "laugh": {"brows": "high", "eyes": "happy", "mouth": "grin"},
                         "angry": {"brows": "angry", "eyes": "glare", "mouth": "shout", "extras": ["vein"]},
                     }},
    "prompter": {"base": base_prompter, "after": after_prompter, "skin": 13, "suit": 3, "brow": 11,
                 "mouth_dy": 2,
                 "expr": {
                     "normal": {"brows": "thick", "eyes": "open", "mouth": "small"},
                     "smug": {"brows": ("thick", "high"), "eyes": "half", "mouth": "smirk"},
                     "sweat": {"brows": "worry", "eyes": "wide", "mouth": "wobble", "extras": ["sweat"]},
                     "breakdown": {"brows": "worry", "eyes": "cry", "mouth": "wail",
                                   "extras": ["sweat2", "tears"]},
                 }},
}
DISTINCT = ("director", "singer", "tenor", "stagemanager", "prompter")

# The builder's ready-made cast: group (protagonist | court | other), default
# seat and the names used by the built-in packs (make_art.py checks them against
# packs/core and packs/story text files and writes tools/builder/catalog.json).
# The groups and seats say nothing about anyone's part in a story (no spoilers):
# everyone outside the defense team and the court is "other", seat witness.
CAST = {
    "ace": {"role": "protagonist", "seat": "defense", "names": {"it": "Asso", "en": "Ace"}},
    "student": {"role": "protagonist", "seat": "defense",
                "names": {"it": "Timo Arrossi", "en": "Rufus Blush"}},
    "judge": {"role": "court", "seat": "judge", "names": {"it": "Giusto Martelli", "en": "Justin Case"}},
    "prosecutor": {"role": "court", "seat": "prosecution",
                   "names": {"it": "Melo Drammi", "en": "Max Drama"}},
    "singer": {"role": "other", "seat": "witness",
               "names": {"it": "Rina Gorgheggi", "en": "Carrie Oakey"}},
    "custodian": {"role": "other", "seat": "witness",
                  "names": {"it": "Nino Lanterna", "en": "Al Knight"}},
    "tenor": {"role": "other", "seat": "witness",
              "names": {"it": "Ugo Acuti", "en": "Lance Vibrato"}},
    "prompter": {"role": "other", "seat": "witness",
                 "names": {"it": "Gaspare Imbeccata", "en": "Phil Inn"}},
    "director": {"role": "other", "seat": "witness", "names": {"it": "Dora Silenzi", "en": "Shelley Hush"}},
    "stagemanager": {"role": "other", "seat": "witness",
                     "names": {"it": "Rita Sipari", "en": "Stella Wings"}},
}


def build(char, expr_name, style="pixel"):
    return build_expr(char, CHARS[char]["expr"][expr_name], style)


def build_expr(char, expr, style="pixel"):
    """A portrait of char with the expression dict expr (also used by the stills)."""
    spec = CHARS[char]
    cv = Canvas(PW, PH)
    spec["base"](cv, spec)
    for e in expr.get("extras", ()):
        if e in HANDS and e != "hand_head":
            HANDS[e](cv, spec)
    pal = face_palette(spec)
    if style == "silhouette":
        cv.img.paste(2 * 17, mask=cv.mask)
        pal = sil_palette(spec)
    draw_face(cv, spec, expr, pal)
    if spec.get("after"):
        spec["after"](cv, spec, pal)
    if "hand_head" in expr.get("extras", ()):
        if style == "silhouette":
            tmp = Canvas(PW, PH)
            hand_head(tmp, spec)
            tmp.img.paste(2 * 17, mask=tmp.mask)
            cv.paste(tmp, 0, 0)
        else:
            hand_head(cv, spec)
    draw_extras(cv, spec, expr, pal)
    cv.outline(K)
    if "zzz" in expr.get("extras", ()):
        z = W if style == "silhouette" else K
        cv.stamp(56, 1, ZZZ_BIG, {"k": z})
        cv.stamp(50, 9, ZZZ_SMALL, {"k": z})
    if "shush2" in expr.get("extras", ()):
        z = W if style == "silhouette" else K
        for k in range(3):
            cv.stamp(48 + 5 * k, 39 + k, SSS, {"k": z})
    if "notes" in expr.get("extras", ()):
        z = W if style == "silhouette" else K
        cv.stamp(53, 38, NOTE, {"k": z})
        cv.stamp(58, 26, NOTE, {"k": z})
    if "sparkle" in expr.get("extras", ()):
        z = W if style == "silhouette" else K
        cv.stamp(52, 18, SPARKLE, {"k": z})
        cv.stamp(57, 28, SPARKLE, {"k": z})
    return cv


def portraits():
    """(id, char, expression) for every portrait, in CHARS order."""
    out = []
    for char in CHARS:
        for e in CHARS[char]["expr"]:
            out.append(("p_%s_%s" % (char, e), char, e))
    return out
