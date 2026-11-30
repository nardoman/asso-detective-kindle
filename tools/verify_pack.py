#!/usr/bin/env python3
"""Pack verifier (pure Python): checks a case pack against the engine's rules
and the authoring rules, without a browser.

Usage: verify_pack.py <packDir> [--app <appDir>] [--langs it,en]

<packDir> is a pack folder such as package/app/packs/core (pack.js,
art.js, text.<lang>.js, art/*.png). The shared art (<app>/art/art.js) and the
UI strings (<app>/lang/<lang>.js) are read from --app; by default two levels
up when the pack folder is under .../app/packs/, else package/app of this repo.

Checks: every reference (scripts, evidence, chars, expressions, locations,
topics, hotspots and spots, CEs, demands, art ids), id and key formats and the
design limits; IT/EN key parity of the pack texts and of the UI strings; text
coverage; lines <= 240 characters; no square brackets, HTML or forbidden
phrases; main-line scripts terminate; every CE and demand is reachable from
the start script; the exit uses only obtainable evidence; every art id exists
at every scale with the right size and only 16-grey pixels; a pack art.js has
the shared scales; stories (shape, episodes exist, one story per case, carry
only on episodes after the first, carry ids in the case; carried evidence counts
as obtainable and carried flags as set) and their titles in every language; no
U+2028/U+2029 in any text value.

Prints 'blocks <case>: <lang>=<n> ...' per case and 'blocks: <lang>=<n> ...' in
total (a block is one reachable say step with a text key, every CE statement and
every idle line of a reachable location) and exits 1 with the problem list on
failure.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402  (read_wrapper and the wrapper prefixes)

ID_RX = re.compile(r"^[a-z0-9_]+$")
PACK_RX = re.compile(r"^[a-z0-9_-]+$")
KEY_RX = re.compile(r"^[a-z0-9_.]+$")
LANG_RX = re.compile(r"^[a-z]{2,3}(-[a-z0-9]+)?$")
SEATS = {"defense", "prosecution", "witness", "judge", "none"}
SHOUTS = {"ace", "protest", "notguilty", "guilty"}
STEP_KEYS = {
    "say": {"t", "x", "think"}, "show": {"x"}, "bg": set(), "get": set(), "set": set(), "unset": set(),
    "still": {"shout"}, "court": set(), "goto": set(), "investigate": set(), "move": set(),
    "ce": set(), "demand": set(), "end": set(),
}
MODE_STEPS = {"investigate", "move", "ce", "demand", "end"}
MAX_EV, MAX_LOC, MAX_STEPS, MIN_ST, MAX_ST, COND_DEPTH = 40, 20, 3000, 2, 8, 16
SCENE_W, SCENE_H = 150, 100
MAX_LINE = 240
MAX_STORIES, MAX_EPISODES, MAX_TITLE, MAX_BLURB = 10, 20, 200, 600
REPO_APP = os.path.join(os.path.dirname(HERE), "package", "app")
GREYS = set(range(0, 256, 17))
FORBIDDEN = ["objection", "obiezione", "hold it!", "take that!"]
LANG_PREFIX = "ACEDET.addLanguage("


class Problems(list):
    def add(self, msg):
        self.append(msg)


def is_id(x):
    return isinstance(x, str) and bool(ID_RX.match(x))


def is_key(x):
    return isinstance(x, str) and bool(KEY_RX.match(x))


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def step_type(s):
    types = [k for k in s if k != "if" and k in STEP_KEYS]
    return types[0] if len(types) == 1 else None


# ---------------------------------------------------------------- art

def load_art(path, base, P, label):
    """Reads an art manifest; its dir is relative to base (the app folder for
    the shared art, the pack folder for a pack)."""
    if not os.path.isfile(path):
        P.add("%s: %s missing" % (label, path))
        return None
    try:
        art = build.read_wrapper(path, build.ART_PREFIX)
    except Exception as e:
        P.add("%s: %s" % (label, e))
        return None
    if not isinstance(art, dict) or not isinstance(art.get("items"), dict) or not isinstance(art.get("scales"), list):
        P.add("%s: bad manifest" % label)
        return None
    art["_base"] = os.path.join(base, art.get("dir", ""))
    return art


def check_art_files(art, P, label):
    try:
        from PIL import Image
    except ImportError:
        P.add("Pillow is not installed: art files not checked")
        return
    scales = art["scales"]
    for s in scales:
        if not is_int(s) or not 1 <= s <= 10:
            P.add("%s: bad scale %r" % (label, s))
            return
    for name in sorted(art["items"]):
        item = art["items"][name]
        if not is_id(name) or not isinstance(item, dict):
            P.add("%s: bad item %r" % (label, name))
            continue
        w, h = item.get("w"), item.get("h")
        if not (is_int(w) and is_int(h) and 1 <= w <= 200 and 1 <= h <= 200):
            P.add("%s: %s: bad size" % (label, name))
            continue
        for sp, r in (item.get("spots") or {}).items():
            if not (is_id(sp) and isinstance(r, list) and len(r) == 4 and all(is_int(v) for v in r)
                    and r[0] >= 0 and r[1] >= 0 and r[2] >= 8 and r[3] >= 8 and r[0] + r[2] <= w and r[1] + r[3] <= h):
                P.add("%s: %s: bad spot %s %r" % (label, name, sp, r))
        for s in scales:
            f = os.path.join(art["_base"], "%s@%d.png" % (name, s))
            if not os.path.isfile(f):
                P.add("%s: missing %s" % (label, f))
                continue
            try:
                with Image.open(f) as im:
                    im.load()
                    if im.size != (w * s, h * s):
                        P.add("%s: %s is %dx%d, expected %dx%d" % (label, f, im.size[0], im.size[1], w * s, h * s))
                    bad = bad_pixels(im)
                    if bad:
                        P.add("%s: %s has non-grey pixels %s" % (label, f, bad))
            except Exception as e:
                P.add("%s: %s unreadable: %s" % (label, f, e))


def bad_pixels(im):
    """Values outside the 16 greys actually used by the image (sorted, at most 5)."""
    bad = set()
    if im.mode == "P":
        pal = im.getpalette() or []
        used = im.getcolors(256) or []
        for _, i in used:
            rgb = tuple(pal[i * 3:i * 3 + 3])
            if len(rgb) != 3 or rgb[0] != rgb[1] or rgb[1] != rgb[2] or rgb[0] not in GREYS:
                bad.add("index %d=%r" % (i, rgb))
    elif im.mode in ("L", "LA"):
        for _, v in im.getcolors(1 << 16) or []:
            g = v[0] if isinstance(v, tuple) else v
            if g not in GREYS:
                bad.add(g)
    else:
        for _, v in im.convert("RGBA").getcolors(1 << 24) or []:
            if v[3] == 0:
                continue
            if v[0] != v[1] or v[1] != v[2] or v[0] not in GREYS:
                bad.add(v[:3])
    return sorted(str(b) for b in bad)[:5]


# ---------------------------------------------------------------- UI strings

def lang_string_keys(path, P):
    """Keys of the 'strings' object passed to ACEDET.addLanguage in a lang file."""
    try:
        import pyjsparser
    except ImportError:
        P.add("pyjsparser is not installed: %s not checked" % path)
        return None
    try:
        with open(path, encoding="utf-8") as f:
            tree = pyjsparser.parse(f.read())
    except Exception as e:
        P.add("%s: does not parse: %s" % (path, e))
        return None

    def name(key):
        return key.get("name") if key.get("type") == "Identifier" else key.get("value")

    for st in tree.get("body", []):
        ex = st.get("expression") or {}
        cal = ex.get("callee") or {}
        if (ex.get("type") == "CallExpression" and cal.get("type") == "MemberExpression"
                and (cal.get("object") or {}).get("name") == "ACEDET"
                and (cal.get("property") or {}).get("name") == "addLanguage"
                and ex.get("arguments") and ex["arguments"][0].get("type") == "ObjectExpression"):
            for prop in ex["arguments"][0]["properties"]:
                if name(prop["key"]) == "strings" and prop["value"].get("type") == "ObjectExpression":
                    out = {}
                    for p in prop["value"]["properties"]:
                        v = p["value"]
                        out[name(p["key"])] = v.get("value") if v.get("type") == "Literal" else None
                    return out
    P.add("%s: no ACEDET.addLanguage({strings: {...}}) call" % path)
    return None


# ---------------------------------------------------------------- case checks

class CaseCheck:
    def __init__(self, c, art_lookup, P):
        self.c = c
        self.art = art_lookup
        self.P = P
        self.tag = "case %s" % c.get("id")
        self.flags_tested = set()
        self.flags_set = set()

    def err(self, msg):
        self.P.add("%s: %s" % (self.tag, msg))

    def art_id(self, aid, where):
        if not is_id(aid):
            self.err("%s: bad art id %r" % (where, aid))
        elif self.art(aid) is None:
            self.err("%s: unknown art %s" % (where, aid))

    def has_expr(self, who, x):
        ch = self.c["chars"].get(who)
        return isinstance(ch, dict) and isinstance(ch.get("x"), list) and x in ch["x"]

    def cond(self, cond, where, depth=0):
        c = self.c
        if depth > COND_DEPTH:
            return self.err("%s: condition too deep" % where)
        if not isinstance(cond, dict) or len(cond) != 1:
            return self.err("%s: bad condition %r" % (where, cond))
        k, v = next(iter(cond.items()))
        if k == "flag":
            if not is_id(v):
                self.err("%s: bad flag %r" % (where, v))
            self.flags_tested.add(v)
        elif k == "has":
            if v not in c["evidence"]:
                self.err("%s: unknown evidence %r in condition" % (where, v))
        elif k == "not":
            self.cond(v, where, depth + 1)
        elif k in ("all", "any"):
            if not isinstance(v, list) or not v:
                return self.err("%s: bad %s condition" % (where, k))
            for x in v:
                self.cond(x, where, depth + 1)
        else:
            self.err("%s: bad condition key %s" % (where, k))

    def script_ref(self, sid, where):
        if not isinstance(sid, str) or sid not in self.c["scripts"]:
            self.err("%s: unknown script %r" % (where, sid))

    def run(self):
        c = self.c
        if not is_id(c.get("id")):
            return self.err("bad case id")
        if "order" in c and not is_int(c["order"]):
            self.err("bad order")
        for k in ("chars", "evidence", "locations", "ces", "demands", "scripts"):
            if not isinstance(c.get(k), dict):
                return self.err("no %s" % k)
        if not isinstance(c.get("moves"), list):
            return self.err("no moves")
        self.chars()
        self.evidence()
        self.carry()
        self.locations()
        self.exit()
        self.ces()
        self.demands()
        for k in ("start", "wrong", "gameover"):
            self.script_ref(c.get(k), k)
        self.scripts()

    def flag_problems(self):
        """Flags a condition tests but no step sets (reported after the structure checks)."""
        return ["%s: flag %s is tested but never set" % (self.tag, f) for f in sorted(self.flags_tested - self.flags_set)]

    def chars(self):
        for k, ch in self.c["chars"].items():
            if not is_id(k) or not isinstance(ch, dict):
                self.err("bad char %r" % k)
                continue
            seat = ch.get("seat", "none")
            if seat not in SEATS:
                self.err("char %s: bad seat %r" % (k, seat))
            if "x" in ch:
                if not isinstance(ch["x"], list) or len(set(ch["x"])) != len(ch["x"]):
                    self.err("char %s: bad expressions" % k)
                    continue
                for x in ch["x"]:
                    if not is_id(x):
                        self.err("char %s: bad expression %r" % (k, x))
                    else:
                        self.art_id("p_%s_%s" % (k, x), "char %s" % k)
            if seat != "none":
                self.art_id("court_" + seat, "char %s" % k)

    def evidence(self):
        ev = self.c["evidence"]
        if len(ev) > MAX_EV:
            self.err("more than %d evidence items" % MAX_EV)
        for k, e in ev.items():
            if not is_id(k) or not isinstance(e, dict):
                self.err("bad evidence %r" % k)
                continue
            self.art_id(e.get("icon"), "evidence %s" % k)

    def carry(self):
        """The engine's carry rule; carried flags count as set (plan P10)."""
        if "carry" not in self.c:
            return
        cr = self.c["carry"]
        if not isinstance(cr, dict):
            return self.err("bad carry")
        for k, ids in cr.items():
            if k not in ("ev", "flags"):
                self.err("carry: unknown key %s" % k)
                continue
            if not isinstance(ids, list) or len(ids) > MAX_EV or len(set(map(repr, ids))) != len(ids):
                self.err("carry: bad %s list" % k)
                continue
            for x in ids:
                if not is_id(x):
                    self.err("carry: bad %s id %r" % (k, x))
                elif k == "ev" and x not in self.c["evidence"]:
                    self.err("carry: unknown evidence %s" % x)
                elif k == "flags":
                    self.flags_set.add(x)

    def locations(self):
        c = self.c
        if len(c["locations"]) > MAX_LOC:
            self.err("more than %d locations" % MAX_LOC)
        for k, L in c["locations"].items():
            w = "location %s" % k
            if not is_id(k) or not isinstance(L, dict):
                self.err("bad location %r" % k)
                continue
            self.art_id(L.get("bg"), w)
            if "enter" in L:
                self.script_ref(L["enter"], w + " enter")
            if "idle" in L and not is_key(L["idle"]):
                self.err(w + ": bad idle %r" % (L["idle"],))
            people = L.get("people", [])
            if not isinstance(people, list):
                self.err(w + ": bad people")
                people = []
            seen = set()
            for i, p in enumerate(people):
                if not isinstance(p, dict) or p.get("who") not in c["chars"] or p.get("who") in seen:
                    self.err("%s: bad person %d" % (w, i))
                    continue
                who = p["who"]
                seen.add(who)
                pw = "%s person %s" % (w, who)
                if not self.has_expr(who, p.get("x")):
                    self.err("%s: bad expression %r" % (pw, p.get("x")))
                self.script_ref(p.get("presentDefault"), pw + " presentDefault")
                if "idle" in p and not is_key(p["idle"]):
                    self.err("%s: bad idle %r" % (pw, p["idle"]))
                for ev, sid in (p.get("present") or {}).items():
                    if ev not in c["evidence"]:
                        self.err("%s: unknown evidence %s" % (pw, ev))
                    self.script_ref(sid, "%s present %s" % (pw, ev))
                tids = set()
                for j, t in enumerate(p.get("topics") or []):
                    if not isinstance(t, dict) or not is_id(t.get("id")):
                        self.err("%s: bad topic %d" % (w, j))
                        continue
                    if t["id"] in tids:
                        self.err("%s: duplicate topic %s" % (w, t["id"]))
                    tids.add(t["id"])
                    self.script_ref(t.get("script"), "%s topic %s" % (w, t["id"]))
                    if "if" in t:
                        self.cond(t["if"], "%s topic %s" % (w, t["id"]))
            bg = self.art(L.get("bg")) if is_id(L.get("bg")) else None
            hids = set()
            for i, h in enumerate(L.get("hotspots") or []):
                if not isinstance(h, dict) or not is_id(h.get("id")) or h.get("id") in hids:
                    self.err("%s: bad hotspot %d" % (w, i))
                    continue
                hids.add(h["id"])
                hw = "%s hotspot %s" % (w, h["id"])
                self.script_ref(h.get("script"), hw)
                if ("spot" in h) == ("rect" in h):
                    self.err(hw + " needs spot or rect")
                elif "spot" in h:
                    if not is_id(h["spot"]):
                        self.err(hw + ": bad spot")
                    elif bg is not None and h["spot"] not in (bg.get("spots") or {}):
                        self.err("%s: unknown spot %s in %s" % (hw, h["spot"], L.get("bg")))
                else:
                    r = h["rect"]
                    if not (isinstance(r, list) and len(r) == 4 and all(is_int(v) for v in r) and r[0] >= 0 and r[1] >= 0
                            and r[2] >= 8 and r[3] >= 8 and r[0] + r[2] <= SCENE_W and r[1] + r[3] <= SCENE_H):
                        self.err(hw + ": bad rect")
        moves = c["moves"]
        for m in moves:
            if m not in c["locations"]:
                self.err("bad move %r" % m)
        if len(set(moves)) != len(moves):
            self.err("duplicate move")

    def exit(self):
        x = self.c.get("exit")
        if x is None:
            return
        if not isinstance(x, dict):
            return self.err("bad exit")
        self.cond(x.get("if"), "exit")
        if not is_key(x.get("label")):
            self.err("exit: bad label")
        self.script_ref(x.get("script"), "exit")
        if "hint" in x:
            self.script_ref(x["hint"], "exit hint")

    def ces(self):
        c = self.c
        for k, ce in c["ces"].items():
            w = "ce %s" % k
            if not is_id(k) or not isinstance(ce, dict):
                self.err("bad ce %r" % k)
                continue
            if not is_key(ce.get("title")):
                self.err(w + ": bad title")
            wit = c["chars"].get(ce.get("witness"))
            if not isinstance(wit, dict) or not wit.get("x"):
                self.err("%s: bad witness %r" % (w, ce.get("witness")))
            for f in ("loop", "wrong"):
                if f in ce:
                    self.script_ref(ce[f], "%s %s" % (w, f))
            sts = ce.get("statements")
            if not isinstance(sts, list) or not MIN_ST <= len(sts) <= MAX_ST:
                self.err("%s needs %d-%d statements" % (w, MIN_ST, MAX_ST))
                continue
            ids, solves = set(), 0
            for i, st in enumerate(sts):
                if not isinstance(st, dict) or not is_id(st.get("id")) or st.get("id") in ids:
                    self.err("%s: bad statement %d" % (w, i))
                    continue
                ids.add(st["id"])
                sw = "%s.%s" % (w, st["id"])
                if not is_key(st.get("t")):
                    self.err(sw + ": bad text key")
                if "x" in st and not self.has_expr(ce.get("witness"), st["x"]):
                    self.err("%s: bad expression %r" % (sw, st["x"]))
                if "press" in st:
                    self.script_ref(st["press"], sw + " press")
                if "if" in st:
                    if i == 0:
                        self.err(w + ": the first statement cannot be conditional")
                    self.cond(st["if"], sw)
                if "solve" in st:
                    s = st["solve"]
                    if not isinstance(s, dict) or s.get("ev") not in c["evidence"]:
                        self.err(sw + ": bad solve")
                    else:
                        self.script_ref(s.get("script"), sw + " solve")
                    solves += 1
                for j, s in enumerate(st.get("soft") or []):
                    if not isinstance(s, dict) or s.get("ev") not in c["evidence"]:
                        self.err("%s: bad soft %d" % (sw, j))
                    else:
                        self.script_ref(s.get("script"), "%s soft %d" % (sw, j))
            if not solves:
                self.err(w + " has no solve")

    def demands(self):
        c = self.c
        for k, d in c["demands"].items():
            w = "demand %s" % k
            if not is_id(k) or not isinstance(d, dict):
                self.err("bad demand %r" % k)
                continue
            if not is_key(d.get("prompt")):
                self.err(w + ": bad prompt")
            ans = d.get("answer")
            if not isinstance(ans, list) or not ans:
                self.err(w + ": empty answer")
            else:
                for a in ans:
                    if a not in c["evidence"]:
                        self.err("%s: unknown evidence %r" % (w, a))
            self.script_ref(d.get("script"), w)
            if "wrong" in d:
                self.script_ref(d["wrong"], w + " wrong")

    def scripts(self):
        c = self.c
        total = 0
        for k, steps in c["scripts"].items():
            if not is_id(k) or not isinstance(steps, list):
                self.err("bad script %r" % k)
                continue
            for i, s in enumerate(steps):
                total += 1
                self.step(s, "script %s step %d" % (k, i))
        if total > MAX_STEPS:
            self.err("more than %d steps" % MAX_STEPS)

    def step(self, s, w):
        c = self.c
        if not isinstance(s, dict):
            return self.err(w + ": not an object")
        t = step_type(s)
        if t is None:
            return self.err(w + ": unknown step %r" % s)
        for k in s:
            if k != "if" and k != t and k not in STEP_KEYS[t]:
                self.err("%s: unknown step key %s" % (w, k))
        if "if" in s:
            self.cond(s["if"], w)
        v = s[t]
        if t == "say":
            if v is not None and v not in c["chars"]:
                self.err("%s: unknown char %r" % (w, v))
            if not is_key(s.get("t")):
                self.err(w + ": bad text key")
            if "x" in s and (v is None or not self.has_expr(v, s["x"])):
                self.err("%s: bad expression %r" % (w, s["x"]))
            if "think" in s and not isinstance(s["think"], bool):
                self.err(w + ": bad think")
        elif t == "show":
            if v is None:
                if "x" in s:
                    self.err(w + ": bad expression")
            elif v not in c["chars"] or not c["chars"][v].get("x"):
                self.err("%s: char %r has no portrait" % (w, v))
            elif "x" in s and not self.has_expr(v, s["x"]):
                self.err("%s: bad expression %r" % (w, s["x"]))
        elif t == "bg":
            self.art_id(v, w)
        elif t == "get":
            if v not in c["evidence"]:
                self.err("%s: unknown evidence %r" % (w, v))
        elif t in ("set", "unset"):
            if not is_id(v):
                self.err("%s: bad flag %r" % (w, v))
            elif t == "set":
                self.flags_set.add(v)
        elif t == "still":
            self.art_id(v, w)
            if s.get("shout") not in SHOUTS:
                self.err("%s: bad shout %r" % (w, s.get("shout")))
        elif t == "court":
            if not isinstance(v, bool):
                self.err(w + ": bad court value")
        elif t == "goto":
            self.script_ref(v, w)
        elif t in ("investigate", "move"):
            if v not in c["locations"]:
                self.err("%s: unknown location %r" % (w, v))
        elif t == "ce":
            if v not in c["ces"]:
                self.err("%s: unknown ce %r" % (w, v))
        elif t == "demand":
            if v not in c["demands"]:
                self.err("%s: unknown demand %r" % (w, v))
        elif t == "end":
            if v != "win":
                self.err(w + ": bad end")


# ---------------------------------------------------------------- graph

def graph(c):
    """Reachable scripts, locations, CEs and demands from the start script, plus
    the main-line scripts (start, exit, solves, demand scripts and their gotos)."""
    scripts = c["scripts"]
    seen = {"s": set(), "l": set(), "c": set(), "d": set()}
    todo = [("s", c["start"]), ("s", c["wrong"]), ("s", c["gameover"])]

    def push(kind, v):
        if v is not None and v not in seen[kind]:
            todo.append((kind, v))

    while todo:
        kind, v = todo.pop()
        if v in seen[kind]:
            continue
        seen[kind].add(v)
        if kind == "s":
            for s in scripts.get(v, []):
                t = step_type(s) if isinstance(s, dict) else None
                if t == "goto":
                    push("s", s[t])
                elif t in ("investigate", "move"):
                    push("l", s[t])
                elif t == "ce":
                    push("c", s[t])
                elif t == "demand":
                    push("d", s[t])
        elif kind == "l":
            L = c["locations"].get(v, {})
            push("s", L.get("enter"))
            for h in L.get("hotspots") or []:
                push("s", h.get("script"))
            for p in L.get("people") or []:
                push("s", p.get("presentDefault"))
                for sid in (p.get("present") or {}).values():
                    push("s", sid)
                for t in p.get("topics") or []:
                    push("s", t.get("script"))
            for m in c["moves"]:
                push("l", m)
            if isinstance(c.get("exit"), dict):
                push("s", c["exit"].get("script"))
                push("s", c["exit"].get("hint"))
        elif kind == "c":
            ce = c["ces"].get(v, {})
            push("s", ce.get("loop"))
            push("s", ce.get("wrong"))
            for st in ce.get("statements") or []:
                push("s", st.get("press"))
                if isinstance(st.get("solve"), dict):
                    push("s", st["solve"].get("script"))
                for sf in st.get("soft") or []:
                    push("s", sf.get("script"))
        elif kind == "d":
            d = c["demands"].get(v, {})
            push("s", d.get("script"))
            push("s", d.get("wrong"))

    main = [c["start"]]
    if isinstance(c.get("exit"), dict):
        main.append(c["exit"].get("script"))
    for ce in c["ces"].values():
        for st in ce.get("statements") or []:
            if isinstance(st.get("solve"), dict):
                main.append(st["solve"].get("script"))
    for d in c["demands"].values():
        main.append(d.get("script"))
    mains, todo2 = set(), [m for m in main if m in scripts]
    while todo2:
        m = todo2.pop()
        if m in mains:
            continue
        mains.add(m)
        for s in scripts[m]:
            if isinstance(s, dict) and step_type(s) == "goto":
                todo2.append(s["goto"])
    return seen, mains


def check_graph(c, P, tag):
    seen, mains = graph(c)
    for m in sorted(mains):
        steps = c["scripts"][m]
        last = steps[-1] if steps else None
        t = step_type(last) if isinstance(last, dict) else None
        if t is None or (t not in MODE_STEPS and t != "goto") or "if" in last:
            P.add("%s: main-line script %s does not end in a mode step, goto or end" % (tag, m))
    for k in sorted(c["ces"]):
        if k not in seen["c"]:
            P.add("%s: ce %s is not reachable from %s" % (tag, k, c["start"]))
    for k in sorted(c["demands"]):
        if k not in seen["d"]:
            P.add("%s: demand %s is not reachable from %s" % (tag, k, c["start"]))
    for k in sorted(c["scripts"]):
        if k not in seen["s"]:
            P.add("%s: script %s is never used" % (tag, k))
    for k in sorted(c["locations"]):
        if k not in seen["l"]:
            P.add("%s: location %s is not reachable" % (tag, k))
    # The exit may only need evidence that some reachable get step gives.
    gettable = set()
    for sid in seen["s"]:
        for s in c["scripts"].get(sid, []):
            if isinstance(s, dict) and step_type(s) == "get":
                gettable.add(s["get"])
    # Carried evidence is obtainable too (plan P10).
    if isinstance(c.get("carry"), dict) and isinstance(c["carry"].get("ev"), list):
        gettable.update(c["carry"]["ev"])
    x = c.get("exit")
    if isinstance(x, dict):
        for ev in sorted(set(has_refs(x.get("if")))):
            if ev not in gettable:
                P.add("%s: exit needs %s, which no reachable get step gives" % (tag, ev))
    return seen


def has_refs(cond):
    if not isinstance(cond, dict):
        return
    for k, v in cond.items():
        if k == "has":
            yield v
        elif k == "not":
            yield from has_refs(v)
        elif k in ("all", "any") and isinstance(v, list):
            for x in v:
                yield from has_refs(x)


# ---------------------------------------------------------------- texts

def needed_keys(c):
    """Text keys the case references, as (map, key) pairs (the registry's rule)."""
    need = [("", "title")]
    for k in c["evidence"]:
        need.append(("evidence", k))
    for k, L in c["locations"].items():
        need.append(("locations", k))
        if "idle" in L:
            need.append(("lines", L["idle"]))
        for p in L.get("people") or []:
            need.append(("chars", p["who"]))
            if "idle" in p:
                need.append(("lines", p["idle"]))
            for t in p.get("topics") or []:
                need.append(("topics", "%s.%s" % (k, t["id"])))
    for ce in c["ces"].values():
        need.append(("ces", ce["title"]))
        need.append(("chars", ce["witness"]))
        for st in ce["statements"]:
            need.append(("lines", st["t"]))
    for d in c["demands"].values():
        need.append(("demands", d["prompt"]))
    if isinstance(c.get("exit"), dict):
        need.append(("labels", c["exit"]["label"]))
    for steps in c["scripts"].values():
        for s in steps:
            if isinstance(s, dict) and "say" in s:
                if s["say"] is not None:
                    need.append(("chars", s["say"]))
                need.append(("lines", s["t"]))
    out, dup = [], set()
    for n in need:
        if n not in dup:
            dup.add(n)
            out.append(n)
    return out


def text_problem(s, max_len=MAX_LINE):
    """Authoring problems of one text value, joined with '; ', or None."""
    out = []
    if len(s) > max_len:
        out.append("%d characters (max %d)" % (len(s), max_len))
    if "\u2028" in s or "\u2029" in s:
        out.append("U+2028/U+2029 line separator")
    low = s.lower()
    for f in FORBIDDEN:
        if f in low:
            out.append("forbidden phrase %r" % f)
    if "[" in s or "]" in s:
        out.append("square bracket")
    if re.search(r"<[a-zA-Z/!]", s) or re.search(r"&[a-zA-Z#][a-zA-Z0-9]*;", s):
        out.append("HTML markup")
    if s.count("*") % 2:
        out.append("unbalanced *bold* markup")
    return "; ".join(out) or None


def check_texts(pack, texts, P):
    """texts: {lang: json}. Checks format, coverage, unused keys, values and parity."""
    keysets = {}
    for lang, tj in texts.items():
        tag = "text.%s.js" % lang
        if not isinstance(tj, dict) or tj.get("format") != 1:
            P.add(tag + ": bad format")
            continue
        if tj.get("pack") != pack["id"]:
            P.add("%s: pack %r, expected %r" % (tag, tj.get("pack"), pack["id"]))
        if tj.get("lang") != lang or not LANG_RX.match(str(tj.get("lang"))):
            P.add("%s: lang %r, expected %r" % (tag, tj.get("lang"), lang))
        if not isinstance(tj.get("name"), str) or not tj["name"]:
            P.add(tag + ": no name")
        cases = tj.get("cases")
        if not isinstance(cases, dict):
            P.add(tag + ": no cases")
            continue
        flat = set()
        for c in pack["cases"]:
            ct = cases.get(c["id"])
            ctag = "%s case %s" % (tag, c["id"])
            if not isinstance(ct, dict):
                P.add(ctag + ": missing")
                continue
            for key, val in ct.items():
                if isinstance(val, dict):
                    for k2, v2 in val.items():
                        if key == "evidence":
                            if not isinstance(v2, dict) or not isinstance(v2.get("name"), str) or not isinstance(v2.get("desc"), str):
                                P.add("%s: evidence.%s needs name and desc strings" % (ctag, k2))
                                continue
                            for f in ("name", "desc"):
                                flat.add("%s.%s.%s.%s" % (c["id"], key, k2, f))
                                pr = text_problem(v2[f])
                                if pr:
                                    P.add("%s: evidence.%s.%s: %s" % (ctag, k2, f, pr))
                        else:
                            flat.add("%s.%s.%s" % (c["id"], key, k2))
                            if not isinstance(v2, str):
                                P.add("%s: %s.%s is not a string" % (ctag, key, k2))
                                continue
                            if key != "chars" and not KEY_RX.match(k2):
                                P.add("%s: bad key %s.%s" % (ctag, key, k2))
                            pr = text_problem(v2)
                            if pr:
                                P.add("%s: %s.%s: %s" % (ctag, key, k2, pr))
                elif isinstance(val, str):
                    flat.add("%s.%s" % (c["id"], key))
                    pr = text_problem(val)
                    if pr:
                        P.add("%s: %s: %s" % (ctag, key, pr))
                else:
                    P.add("%s: bad value for %s" % (ctag, key))
            need = needed_keys(c)
            needset = set()
            for m, k in need:
                needset.add((m, k))
                if m == "":
                    if not isinstance(ct.get(k), str) or not ct.get(k):
                        P.add("%s: missing %s" % (ctag, k))
                elif not isinstance(ct.get(m), dict) or k not in ct[m]:
                    P.add("%s: missing %s.%s" % (ctag, m, k))
            # Keys nobody references (chars may name non-speaking people).
            for m in ("evidence", "locations", "topics", "ces", "demands", "labels", "lines"):
                for k in (ct.get(m) or {}):
                    if (m, k) not in needset:
                        P.add("%s: unused key %s.%s" % (ctag, m, k))
            for k in (ct.get("chars") or {}):
                if k not in c["chars"]:
                    P.add("%s: unknown char chars.%s" % (ctag, k))
        keysets[lang] = flat
    langs = sorted(keysets)
    for a in langs[1:]:
        b = langs[0]
        for k in sorted(keysets[b] - keysets[a]):
            P.add("key parity: %s has %s, %s does not" % (b, k, a))
        for k in sorted(keysets[a] - keysets[b]):
            P.add("key parity: %s has %s, %s does not" % (a, k, b))


def check_stories(pack, P):
    """pack.js stories: shape, episodes are cases, a case in at most one story,
    carry only on episodes after the first. Returns the valid story ids."""
    cases = {c.get("id"): c for c in pack["cases"] if isinstance(c, dict)}
    stories = pack.get("stories", [])
    ids = []
    if not isinstance(stories, list):
        P.add("pack.js: stories is not a list")
        stories = []
    if len(stories) > MAX_STORIES:
        P.add("pack.js: more than %d stories" % MAX_STORIES)
    in_story = {}
    for i, s in enumerate(stories):
        if not isinstance(s, dict) or not is_id(s.get("id")):
            P.add("pack.js: story %d: bad id" % i)
            continue
        tag = "pack.js: story %s" % s["id"]
        if s["id"] in ids:
            P.add(tag + ": duplicate id")
            continue
        ids.append(s["id"])
        if "order" in s and not is_int(s["order"]):
            P.add(tag + ": bad order")
        eps = s.get("episodes")
        if (not isinstance(eps, list) or not 1 <= len(eps) <= MAX_EPISODES
                or not all(isinstance(e, str) for e in eps) or len(set(eps)) != len(eps)):
            P.add("%s: needs 1-%d unique episode ids" % (tag, MAX_EPISODES))
            continue
        for j, e in enumerate(eps):
            if e not in cases:
                P.add("%s: episode %s is not a case of the pack" % (tag, e))
            elif e in in_story:
                P.add("%s: case %s is already in story %s" % (tag, e, in_story[e][0]))
            else:
                in_story[e] = (s["id"], j)
    for cid, c in cases.items():
        if "carry" in c and in_story.get(cid, (None, 0))[1] == 0:
            P.add("case %s: carry is only allowed on an episode after the first" % cid)
    return ids


def check_story_texts(story_ids, texts, P):
    """Text stories: {id: {title, blurb}}; a title for every story in every language."""
    for lang, tj in sorted(texts.items()):
        if not isinstance(tj, dict):
            continue
        tag = "text.%s.js" % lang
        st = tj.get("stories", {})
        if not isinstance(st, dict):
            P.add(tag + ": stories is not an object")
            continue
        for sid, v in sorted(st.items()):
            if sid not in story_ids:
                P.add("%s: unused key stories.%s" % (tag, sid))
            if not isinstance(v, dict) or not isinstance(v.get("title"), str) or not v["title"]:
                P.add("%s: stories.%s needs a title" % (tag, sid))
                continue
            for f, mx in (("title", MAX_TITLE), ("blurb", MAX_BLURB)):
                if f not in v:
                    continue
                if not isinstance(v[f], str):
                    P.add("%s: stories.%s.%s is not a string" % (tag, sid, f))
                    continue
                pr = text_problem(v[f], mx)
                if pr:
                    P.add("%s: stories.%s.%s: %s" % (tag, sid, f, pr))
            for k in v:
                if k not in ("title", "blurb"):
                    P.add("%s: stories.%s: unknown key %s" % (tag, sid, k))
        for sid in story_ids:
            if sid not in st:
                P.add("%s: missing stories.%s" % (tag, sid))


def default_app(pack_dir):
    """Two levels up for .../app/packs/<pack>, else this repo's package/app."""
    parent = os.path.dirname(pack_dir)
    if os.path.basename(parent) == "packs" and os.path.basename(os.path.dirname(parent)) == "app":
        return os.path.dirname(parent)
    return REPO_APP


def check_lang_strings(app, langs, P):
    keys = {}
    for lang in sorted(set(langs) | {"en"}):
        path = os.path.join(app, "lang", "%s.js" % lang)
        if not os.path.isfile(path):
            P.add("missing %s" % path)
            continue
        strings = lang_string_keys(path, P)
        if strings is None:
            continue
        keys[lang] = set(strings)
        for k, v in strings.items():
            if not isinstance(v, str):
                P.add("lang/%s.js: strings.%s is not a string literal" % (lang, k))
                continue
            low = v.lower()
            for f in FORBIDDEN:
                if f in low:
                    P.add("lang/%s.js: strings.%s: forbidden phrase %r" % (lang, k, f))
    if "en" in keys:
        for lang, ks in sorted(keys.items()):
            for k in sorted(keys["en"] - ks):
                P.add("lang/%s.js: missing string %s (present in en.js)" % (lang, k))
            for k in sorted(ks - keys["en"]):
                P.add("lang/%s.js: extra string %s (not in en.js)" % (lang, k))


# ---------------------------------------------------------------- main

def count_blocks(c, seen, lines):
    n = 0
    for sid in seen["s"]:
        for s in c["scripts"].get(sid, []):
            if isinstance(s, dict) and step_type(s) == "say" and s.get("t") in lines:
                n += 1
    for cid in seen["c"]:
        for st in c["ces"][cid]["statements"]:
            if st.get("t") in lines:
                n += 1
    for k in seen["l"]:
        L = c["locations"].get(k) or {}
        for key in [L.get("idle")] + [p.get("idle") for p in L.get("people") or [] if isinstance(p, dict)]:
            if key in lines:
                n += 1
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pack_dir", help="pack folder, e.g. package/app/packs/core")
    ap.add_argument("--app", default=None,
                    help="app folder with art/art.js and lang/ (default: two levels up under .../app/packs/, "
                         "else package/app of this repo)")
    ap.add_argument("--langs", default="it,en", help="comma-separated language codes (default it,en)")
    args = ap.parse_args()
    pack_dir = os.path.abspath(args.pack_dir)
    app = os.path.abspath(args.app) if args.app else default_app(pack_dir)
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    P = Problems()
    for lang in langs:
        if not LANG_RX.match(lang):
            P.add("bad language code %r" % lang)

    try:
        pack = build.read_wrapper(os.path.join(pack_dir, "pack.js"), build.PACK_PREFIX)
    except Exception as e:
        print("verify_pack: cannot read pack.js: %s" % e)
        return 1
    if not isinstance(pack, dict) or pack.get("format") != 1:
        P.add("pack.js: format must be 1")
    if not isinstance(pack.get("id"), str) or not PACK_RX.match(pack.get("id", "")):
        P.add("pack.js: bad id %r" % pack.get("id"))
    v = pack.get("version")
    if not (isinstance(v, list) and len(v) == 3 and all(is_int(x) and x >= 0 for x in v)):
        P.add("pack.js: bad version %r" % v)
    if not isinstance(pack.get("cases"), list) or not pack["cases"]:
        print("verify_pack: pack.js has no cases")
        return 1

    shared = load_art(os.path.join(app, "art", "art.js"), app, P, "shared art")
    own_art = load_art(os.path.join(pack_dir, "art.js"), pack_dir, P, "pack art") if os.path.isfile(os.path.join(pack_dir, "art.js")) else None
    if own_art is not None and own_art.get("pack") != pack.get("id"):
        P.add("pack art: pack %r, expected %r" % (own_art.get("pack"), pack.get("id")))

    def lookup(aid):
        for a in (own_art, shared):
            if a is not None and aid in a["items"]:
                return a["items"][aid]
        return None

    for a, label in ((shared, "shared art"), (own_art, "pack art")):
        if a is not None:
            check_art_files(a, P, label)
    if own_art is not None and shared is not None and own_art["scales"] != shared["scales"]:
        P.add("pack art: scales %r differ from the shared scales %r" % (own_art["scales"], shared["scales"]))

    texts = {}
    for lang in langs:
        path = os.path.join(pack_dir, "text.%s.js" % lang)
        try:
            texts[lang] = build.read_wrapper(path, build.TEXT_PREFIX)
        except Exception as e:
            P.add("text.%s.js: %s" % (lang, e))

    case_ids = set()
    blocks = {lang: 0 for lang in langs}
    broken = False
    for c in pack["cases"]:
        if not isinstance(c, dict):
            P.add("pack.js: a case is not an object")
            broken = True
            continue
        if c.get("id") in case_ids:
            P.add("pack.js: duplicate case %r" % c.get("id"))
        case_ids.add(c.get("id"))
        n0 = len(P)
        cc = CaseCheck(c, lookup, P)
        cc.run()
        if len(P) > n0:
            broken = True
            continue  # structure broken: skip the graph and text checks of this case
        P.extend(cc.flag_problems())
        seen = check_graph(c, P, "case %s" % c["id"])
        per = {}
        for lang in langs:
            ct = ((texts.get(lang) or {}).get("cases") or {}).get(c["id"]) or {}
            per[lang] = count_blocks(c, seen, ct.get("lines") or {})
            blocks[lang] += per[lang]
        print("blocks %s: %s" % (c["id"], " ".join("%s=%d" % (lang, per[lang]) for lang in langs)))
    story_ids = check_stories(pack, P)
    if not broken:
        check_texts(pack, texts, P)
        check_story_texts(story_ids, texts, P)
    for lang, tj in sorted(texts.items()):
        if isinstance(tj, dict) and isinstance(tj.get("name"), str):
            pr = text_problem(tj["name"], MAX_TITLE)
            if pr:
                P.add("text.%s.js: name: %s" % (lang, pr))
    check_lang_strings(app, langs, P)

    print("blocks: " + " ".join("%s=%d" % (lang, blocks[lang]) for lang in langs))
    if P:
        for p in P:
            print("  " + p)
        print("verify_pack: %d problem(s)" % len(P))
        return 1
    print("verify_pack: OK (%d case(s), langs %s)" % (len(case_ids), ",".join(langs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
