#!/usr/bin/env python3
"""End-to-end UI test of Ace Detective in headless Chrome (tools/cdp.py).

Usage: e2e_ui.py [--docs] [--shots DIR] [--scratch DIR]

Plays case 1 through the real UI, following tools/walkthrough_c1.json. Taps
go through the language-neutral DOM contract (screen ids, data-act, data-id).
Runs, each with a fresh localStorage:
  600x800 dpr 1, Italian and English: the whole case with checks (a)-(q)
  1236x1648 dpr 1, English: title, investigation, court record, CE; checks (m), (q)
  1072x1448 dpr 1, English: title, investigation, CE; checks (m), (q)
  300x400 dpr 2, English: investigation; checks (m), (q)
Checks:
  (a) the title lists the case with IT and EN tags
  (b) the prologue text equals text.<lang>.js pro_1
  (c) examining a hotspot adds evidence, shown in the record with its name
  (d) talk topics run and grey out; presenting to a character works
  (e) a reload during the investigation resumes the same location and evidence
  (f) the exit appears only when the record is complete
  (g) pressing every CE1 statement shows its press script
  (h) a wrong presentation in CE1 takes credibility from 5 to 4
  (i) the CE3 soft hint costs nothing, and the press reveals statement 2b
  (j) every correct presentation (CE1-CE4, D1-D4) shows the shout still
  (k) CE4 wrong presentations to 0, GUILTY still, Game over; Retry gives 5 at CE4 statement 1
  (l) the NOT GUILTY still, the end screen, and "solved" on the title
  (m) on every screen: no overflow, no undefined/NaN/{x}, no ACEDET.messages,
      no JS errors, only file: resources, and every visible img is crisp
      (naturalWidth == round(rendered width * dpr))
  (o) in examine mode every hotspot is invisible (no border, no outline,
      transparent background), at every location (checked on the first visit)
  (p) #inv-text holds the person's or the location's idle line (or the
      idlePerson / idleEmpty fallback) at every location, and examineHint in
      examine mode
  (q) on say, investigation, talk, CE and demand screens #scene is the run's
      scene_h tall and the box content holds a name plate and 3 lines; the
      other runs check scene_h on their investigation shot
A run stops at its first failure; its remaining checks are NOT RUN.
Screenshots: <shots>/<w>x<h>-<lang>-<screen>.png. With --docs the 600x800 shots
named in DOC_SHOTS are copied to docs/images/screens/ as soon as each one is
taken, and older 600x800 doc shots with other names are deleted.
Prints the PASS/FAIL list and exits 1 on any FAIL.
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from cdp import Chrome, file_url  # noqa: E402

ROOT = os.path.dirname(TOOLS)
APP = os.path.join(ROOT, "package", "app", "index.html")
WALK = os.path.join(TOOLS, "walkthrough_c1.json")
DOCS = os.path.join(ROOT, "docs", "images", "screens")
DOC_SHOTS = ("title", "menu-story", "menu-cases", "menu-events", "dialogue", "investigation", "examine", "talk",
             "record", "ce", "still", "gameover", "verdict")
DOC_RX = re.compile(r"^600x800-[a-z]+-(.+)\.png$")
Q_SCREENS = ("say", "investigate", "talk", "ce", "demand")
PFX = "acedet.v1."
PACK, CASE = "core", "c1"
NEXT_MAX = 300

CHECKS = [
    ("a", "title lists the case with IT and EN tags"),
    ("b", "prologue text equals pro_1"),
    ("c", "examining a hotspot adds evidence, named in the court record"),
    ("d", "talk topics run and grey out; presenting to a character works"),
    ("e", "reload during the investigation resumes location and evidence"),
    ("f", "the exit appears only when the record is complete"),
    ("g", "pressing every CE1 statement shows its press script"),
    ("h", "a wrong presentation in CE1 takes credibility from 5 to 4"),
    ("i", "the CE3 soft hint costs nothing; the press reveals 2b"),
    ("j", "every correct presentation shows the shout still"),
    ("k", "game over at credibility 0; Retry gives 5 at CE4 statement 1"),
    ("l", "NOT GUILTY still, end screen, 'solved' on the title"),
    ("m", "check G and crisp images on every screen"),
    ("o", "hotspots are invisible in examine mode at every location"),
    ("p", "the investigation box shows the idle line or fallback, examineHint in examine mode"),
    ("q", "scene height and a box holding a plate and 3 lines"),
]
PARTS = {"d": {"topic", "present"}, "f": {"no", "yes"}, "i": {"soft", "reveal"}, "k": {"over", "retry"},
         "l": {"still", "end", ""}}

RUNS = [
    {"w": 600, "h": 800, "dpr": 1, "lang": "it", "full": True, "scene_h": 600},
    {"w": 600, "h": 800, "dpr": 1, "lang": "en", "full": True, "scene_h": 600},
    {"w": 1236, "h": 1648, "dpr": 1, "lang": "en", "full": False, "scene_h": 1000,
     "shots": ["title", "investigation", "record", "ce"]},
    {"w": 1072, "h": 1448, "dpr": 1, "lang": "en", "full": False, "scene_h": 1000,
     "shots": ["title", "investigation", "ce"]},
    {"w": 300, "h": 400, "dpr": 2, "lang": "en", "full": False, "scene_h": 250, "shots": ["investigation"]},
]

# (o): problems of the hotspot tap areas on screen (they must be invisible).
HOT_STYLE = r"""(function(){var a=document.querySelectorAll('.hot'),p=[],i,s,k,sides=['Top','Right','Bottom','Left'];
  if(!a.length)p.push('no .hot element');
  for(i=0;i<a.length;i++){s=getComputedStyle(a[i]);
    for(k=0;k<4;k++)if(s['border'+sides[k]+'Style']!=='none'&&parseFloat(s['border'+sides[k]+'Width'])!==0)
      p.push(a[i].getAttribute('data-id')+': border '+sides[k]+' '+s['border'+sides[k]+'Style']);
    if(s.outlineStyle!=='none')p.push(a[i].getAttribute('data-id')+': outline '+s.outlineStyle);
    if(s.backgroundColor!=='rgba(0, 0, 0, 0)')p.push(a[i].getAttribute('data-id')+': background '+s.backgroundColor);
    if(s.backgroundImage!=='none')p.push(a[i].getAttribute('data-id')+': background image');}
  return p;})()"""
# (q): the scene height and the box content height against a plate and 3 lines.
BOX_GEO = r"""(function(){var sc=document.getElementById('scene'),bw=document.getElementById('boxwrap'),tb,cs,B;
  if(!sc)return {err:'no #scene'};
  if(!bw)return {err:'no #boxwrap'};
  tb=bw.querySelector('.tbox');if(!tb)return {err:'no .tbox in #boxwrap'};
  cs=getComputedStyle(tb);B=parseFloat(document.getElementById('app').style.fontSize);
  return {scene:sc.getBoundingClientRect().height,content:tb.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom),
          need:Math.round(B*1.5)+3*parseFloat(cs.lineHeight)};})()"""

HOOK = ("window.__errs=[];window.onerror=function(m,u,l){window.__errs.push(String(m)+' @'+u+':'+l);};true")

CHECK_G = r"""(function(){
  var de=document.documentElement,b=document.body,p=[],W=window.innerWidth,H=window.innerHeight,i,r,tx,m,im,q,e,dpr;
  if(de.scrollWidth>W||de.scrollHeight>H||b.scrollWidth>W||b.scrollHeight>H)
    p.push('overflow '+de.scrollWidth+'x'+de.scrollHeight+' / '+b.scrollWidth+'x'+b.scrollHeight+' > '+W+'x'+H);
  tx=b.innerText||'';
  m=tx.match(/undefined|NaN|\{\w+\}|\[\w+\]/);
  if(m)p.push('bad text: '+m[0]);
  if(!window.ACEDET||ACEDET.messages.length)p.push('messages: '+(window.ACEDET?ACEDET.messages.join(' | '):'no ACEDET'));
  if(!window.__errs)p.push('no error hook');else if(window.__errs.length)p.push('errors: '+window.__errs.join(' | '));
  r=performance.getEntriesByType('resource');
  for(i=0;i<r.length;i++)if(r[i].name.indexOf('file:')!==0)p.push('resource '+r[i].name);
  im=document.getElementsByTagName('img');dpr=window.devicePixelRatio||1;
  for(i=0;i<im.length;i++){e=im[i];q=e.getBoundingClientRect();if(q.width===0||q.height===0)continue;
    if(!e.complete||!e.naturalWidth)p.push('image not loaded '+e.getAttribute('src'));
    else if(e.naturalWidth!==Math.round(q.width*dpr))p.push('not crisp '+e.getAttribute('src')+': natural '+e.naturalWidth+', shown '+(q.width*dpr));}
  return p;})()"""

IMGS_DONE = "(function(){var a=document.images,i;for(i=0;i<a.length;i++)if(!a[i].complete)return false;return true;})()"
SCREEN = "(function(){if(document.getElementById('blackframe'))return '#black';var e=document.querySelector('[id^=\"scr-\"]');return e?e.id.substring(4):null;})()"


class Fail(Exception):
    def __init__(self, msg, check=None):
        Exception.__init__(self, msg)
        self.check = check


def check(cond, msg):
    if not cond:
        raise Fail(msg)


def fmt(s, m):
    return re.sub(r"\{(\w+)\}", lambda x: str(m[x.group(1)]) if x.group(1) in m else x.group(0), s)


def norm(s):
    return re.sub(r"\s+", "", (s or "").replace("*", ""))


def default_scratch():
    return os.environ.get("ACEDET_SCRATCH") or os.path.join(tempfile.gettempdir(), "acedet-e2e")


class Run:
    def __init__(self, c, cfg, shots, docs):
        self.c, self.cfg, self.shots, self.docs = c, cfg, shots, docs
        self.w, self.h, self.dpr, self.lang = cfg["w"], cfg["h"], cfg["dpr"], cfg["lang"]
        self.where = "%dx%d@%d %s" % (self.w, self.h, self.dpr, self.lang)
        self.S = self.T = self.case = None
        self.stills = []
        self.pressed = set()
        self.solved = set()
        self.cred_before = None
        self.last_present = None
        self.taken = []
        self.inspected = set()   # locations checked by (o) and (p)
        self.q_seen = set()      # screens checked by (q)
        self.inspecting = False

    # ---------- page helpers ----------
    def ev(self, expr):
        return self.c.eval(expr)

    def wait(self, expr, what, timeout=30):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.ev(expr):
                return
            time.sleep(0.03)
        raise Fail("timeout waiting for " + what)

    def hook(self):
        self.wait("!!(window.ACEDET && ACEDET.ui && document.getElementById('scr-title'))", "title after load")
        self.ev(HOOK)

    def load_fresh(self):
        self.c.viewport(self.w, self.h, self.dpr)
        self.c.navigate(file_url(APP))
        self.ev("localStorage.clear();localStorage.setItem(%s,%s);true" % (json.dumps(PFX + "lang"), json.dumps(self.lang)))
        self.reload()
        self.S = self.ev("ACEDET.langs[%s].strings" % json.dumps(self.lang))
        self.T = self.ev("ACEDET.text(%s,%s).cases[%s]" % (json.dumps(PACK), json.dumps(self.lang), json.dumps(CASE)))
        self.case = self.ev("ACEDET.getCase(%s,%s)" % (json.dumps(PACK), json.dumps(CASE)))
        check(self.S and self.T and self.case, "strings, text or case missing after load")

    def reload(self):
        self.c.reload()
        self.hook()
        self.settle()

    def screen(self):
        return self.ev(SCREEN)

    def settle(self):
        """Waits for the end of a black frame and for the images, then runs check G."""
        self.wait("(function(){var s=%s;return s!==null&&s!=='#black';})()" % SCREEN, "a screen")
        if self.screen() == "still":
            self.wait("!!document.getElementById('shout')", "the shout")
        self.wait(IMGS_DONE, "images")
        self.g()
        self.auto_checks()

    # ---------- checks (o), (p), (q), run on every settled screen of a full run ----------
    def auto_checks(self):
        if not self.cfg["full"] or self.inspecting:
            return
        s = self.screen()
        examining = self.exists("[data-act=hot0]")
        if s in Q_SCREENS and not examining:
            self.check_box(s)
        if s == "investigate" and not examining:
            loc = self.state()["loc"]
            if loc not in self.inspected:
                self.inspected.add(loc)
                self.inspecting = True
                try:
                    self.inspect_location(loc)
                finally:
                    self.inspecting = False

    def check_box(self, s):
        q = self.ev(BOX_GEO)
        if q.get("err"):
            raise Fail("(q) on %s: %s" % (s, q["err"]), "q")
        if q["scene"] != self.cfg["scene_h"]:
            raise Fail("(q) on %s: #scene is %s px tall, expected %s" % (s, q["scene"], self.cfg["scene_h"]), "q")
        if q["content"] < q["need"]:
            raise Fail("(q) on %s: box content %s px < plate + 3 lines = %s px" % (s, q["content"], q["need"]), "q")
        self.q_seen.add(s)

    def idle_expected(self, loc):
        L = self.case["locations"][loc]
        lines = self.T["lines"]
        people = L.get("people") or []
        if people:
            p = people[0]
            if p.get("idle") in lines:
                return lines[p["idle"]]
            return fmt(self.S["idlePerson"], {"name": self.T["chars"][p["who"]]})
        if L.get("idle") in lines:
            return lines[L["idle"]]
        return self.S["idleEmpty"]

    def inspect_location(self, loc):
        want, got = self.idle_expected(loc), self.text("#inv-text")
        if norm(got) != norm(want):
            raise Fail("(p) at %s: #inv-text %r, expected %r" % (loc, got, want), "p")
        self.click("[data-act=examine]")
        if not self.exists("[data-act=hot0]"):
            raise Fail("(o) at %s: examine mode shows no tap areas" % loc, "o")
        p = self.ev(HOT_STYLE)
        if p:
            raise Fail("(o) at %s: %s" % (loc, "; ".join(p)), "o")
        got = self.text("#inv-text")
        if norm(got) != norm(self.S["examineHint"]):
            raise Fail("(p) at %s in examine mode: #inv-text %r" % (loc, got), "p")
        self.click("[data-act=examine]")
        if self.exists("[data-act=hot0]"):
            raise Fail("(o) at %s: examine mode did not close" % loc, "o")

    def g(self):
        p = self.ev(CHECK_G)
        exc = [e for e in self.c.events if e.get("method") == "Runtime.exceptionThrown"]
        if exc:
            p.append("exception: " + json.dumps(exc[0].get("params", {}).get("exceptionDetails", {}))[:300])
            self.c.events = [e for e in self.c.events if e.get("method") != "Runtime.exceptionThrown"]
        if p:
            raise Fail("G on %s: %s" % (self.screen(), "; ".join(p)), "m")

    def exists(self, sel):
        return self.ev("!!document.querySelector(%s)" % json.dumps(sel))

    def text(self, sel):
        t = self.ev("(function(){var e=document.querySelector(%s);return e?e.textContent:null;})()" % json.dumps(sel))
        check(t is not None, "no element " + sel)
        return t

    def attr(self, sel, name):
        return self.ev("(function(){var e=document.querySelector(%s);return e?e.getAttribute(%s):null;})()" % (json.dumps(sel), json.dumps(name)))

    def is_off(self, sel):
        return self.ev("(function(){var e=document.querySelector(%s);return !!e&&(' '+e.className+' ').indexOf(' off ')>=0;})()" % json.dumps(sel))

    def click(self, sel):
        check(self.exists(sel), "no element %s on screen %s" % (sel, self.screen()))
        self.c.click_css(sel)
        self.settle()

    def cred(self):
        n = self.attr("#cred", "data-n")
        return None if n is None else int(n)

    def state(self):
        v = self.ev("localStorage.getItem(%s)" % json.dumps(PFX + "save.%s.%s" % (PACK, CASE)))
        check(v is not None, "no save in localStorage")
        return json.loads(v)["state"]

    def is_screen(self, name):
        s = self.screen()
        check(s == name, "screen is %s, expected %s" % (s, name))

    def shot(self, name):
        self.settle()
        fn = "%dx%d-%s-%s.png" % (self.w, self.h, self.lang, name)
        path = os.path.join(self.shots, fn)
        if name == "investigation":
            h = self.ev("(function(){var e=document.getElementById('scene');return e?e.getBoundingClientRect().height:null;})()")
            if h != self.cfg["scene_h"]:
                raise Fail("(q) investigation: #scene is %s px tall, expected %s" % (h, self.cfg["scene_h"]), "q")
        self.c.screenshot(path)
        self.taken.append(name)
        if self.docs and (self.w, self.h, self.dpr) == (600, 800, 1) and name in DOC_SHOTS:
            os.makedirs(DOCS, exist_ok=True)
            shutil.copyfile(path, os.path.join(DOCS, fn))

    # ---------- case data ----------
    def first_block(self, sid, depth=0):
        """('say', text key) | ('still', shout) | ('gain', ev) for the first blocking step of a script."""
        check(depth < 10, "goto chain too long from " + sid)
        for s in self.case["scripts"][sid]:
            if "if" in s:
                continue
            if "say" in s:
                return ("say", s["t"])
            if "still" in s:
                return ("still", s["shout"])
            if "get" in s:
                return ("gain", s["get"])
            if "goto" in s:
                return self.first_block(s["goto"], depth + 1)
        raise Fail("script %s has no blocking step" % sid)

    def shout(self, key):
        return {"ace": self.S["shoutAce"], "protest": self.S["shoutProtest"],
                "notguilty": self.S["verdictNotGuilty"], "guilty": self.S["verdictGuilty"]}[key]

    def say_text(self):
        return self.text("#say-text")

    def expect_first(self, sid):
        kind, val = self.first_block(sid)
        s = self.screen()
        if kind == "say":
            check(s == "say", "script %s: screen %s, expected say" % (sid, s))
            got, want = norm(self.say_text()), norm(self.T["lines"][val])
            check(got and want.startswith(got), "script %s: text %r is not the start of %s" % (sid, self.say_text(), val))
        elif kind == "still":
            check(s == "still", "script %s: screen %s, expected still" % (sid, s))
            check(self.text("#shout") == self.shout(val), "script %s: shout %r" % (sid, self.text("#shout")))
        else:
            check(s == "gain", "script %s: screen %s, expected gain" % (sid, s))

    def person(self, who):
        loc = self.case["locations"][self.state()["loc"]]
        for p in loc.get("people", []):
            if p["who"] == who:
                return p
        raise Fail("%s is not here" % who)

    def statement(self, ce, sid):
        for st in self.case["ces"][ce]["statements"]:
            if st["id"] == sid:
                return st
        raise Fail("no statement %s.%s" % (ce, sid))

    # ---------- composite actions ----------
    def next_star(self):
        for _ in range(NEXT_MAX):
            s = self.screen()
            if s == "still":
                self.stills.append(self.text("#shout"))
                self.click("#scr-still")
            elif s in ("say", "gain"):
                self.click("#btn-next")
            else:
                return
        raise Fail("next* did not leave say/gain/still after %d taps" % NEXT_MAX)

    def next_to(self, key):
        want = self.shout(key)
        for _ in range(NEXT_MAX):
            s = self.screen()
            if s == "still" and self.text("#shout") == want:
                return
            check(s in ("say", "gain", "still"), "screen %s before the %s still" % (s, key))
            if s == "still":
                self.stills.append(self.text("#shout"))
            self.click("#scr-still" if s == "still" else "#btn-next")
        raise Fail("no %s still" % key)

    def find_row(self, sel):
        for _ in range(20):
            if self.exists(sel):
                return
            check(self.exists("[data-act=pnext]") and not self.is_off("[data-act=pnext]"), "no row %s on any page" % sel)
            self.click("[data-act=pnext]")
        raise Fail("no row " + sel)

    def list_ids(self, act):
        """data-id of every row of a paginated list, from its first page."""
        ids = []
        for _ in range(20):
            ids += self.ev("(function(){var a=document.querySelectorAll('[data-act=%s]'),o=[],i;for(i=0;i<a.length;i++)o.push(a[i].getAttribute('data-id'));return o;})()" % act)
            if not self.exists("[data-act=pnext]") or self.is_off("[data-act=pnext]"):
                return ids
            self.click("[data-act=pnext]")
        raise Fail("list with too many pages")

    def pick_evidence(self, ev):
        self.is_screen("record")
        self.find_row("[data-act=ev][data-id=%s]" % ev)
        self.click("[data-act=ev][data-id=%s]" % ev)
        self.is_screen("detail")
        self.click("[data-act=evpresent]")

    def examine_mode(self):
        if not self.exists("[data-act=hot0]"):
            self.click("[data-act=examine]")
        check(self.exists("[data-act=hot0]"), "examine mode shows no hotspots")

    def goto_stmt(self, ce, sid):
        title = self.T["ces"][self.case["ces"][ce]["title"]]
        for _ in range(30):
            s = self.screen()
            if s in ("say", "gain", "still"):
                self.next_star()
                continue
            check(s == "ce", "screen %s, expected the CE %s" % (s, ce))
            check(self.text("#ce-title").startswith(title), "CE title %r, expected %s" % (self.text("#ce-title"), ce))
            if self.attr("#ce-stmt", "data-id") == sid:
                return
            self.click("[data-act=cenext]")
        raise Fail("statement %s.%s not reached" % (ce, sid))

    def act(self, a):
        verb, _, arg = a.partition(":")
        if verb == "next*":
            self.next_star()
        elif verb == "nextto":
            self.next_to(arg)
        elif verb == "case":
            p, c = arg.split(":")
            self.click("[data-act=case][data-pack=%s][data-case=%s]" % (p, c))
            check(self.screen() == "say", "case did not start with a text block")
        elif verb == "open":
            self.click("[data-act=%s]" % arg)
        elif verb == "back":
            self.click("[data-act=back]")
        elif verb == "talk":
            who, topic = arg.split(":")
            if self.screen() != "talk":
                self.is_screen("investigate")
                self.click("[data-act=talk]")
            sel = "[data-act=topic][data-who=%s][data-id=%s]" % (who, topic)
            self.find_row(sel)
            script = [t for t in self.person(who)["topics"] if t["id"] == topic][0]["script"]
            self.click(sel)
            self.expect_first(script)
        elif verb == "examine":
            self.is_screen("investigate")
            self.examine_mode()
            if arg == "none":
                pt = self.ev("""(function(){var z=document.querySelector('[data-act=hot0]'),r=z.getBoundingClientRect(),x,y;
                  for(y=r.top+3;y<r.bottom;y+=5)for(x=r.left+3;x<r.right;x+=5)if(document.elementFromPoint(x,y)===z)return [x,y];return null;})()""")
                check(pt, "no free spot in the scene")
                self.c.click(pt[0], pt[1])
                self.settle()
                self.is_screen("say")
                check(norm(self.say_text()) == norm(self.S["nothingHere"]), "empty examine text %r" % self.say_text())
            else:
                self.click("[data-act=hot][data-id=%s]" % arg)
                check(self.screen() in ("say", "gain", "still"), "hotspot %s showed no block" % arg)
        elif verb == "presentto":
            who, ev = arg.split(":")
            self.is_screen("investigate")
            p = self.person(who)
            script = p.get("present", {}).get(ev, p["presentDefault"])
            self.click("[data-act=present]")
            self.pick_evidence(ev)
            self.expect_first(script)
            self.last_present = (who, ev)
        elif verb == "move":
            self.is_screen("investigate")
            self.click("[data-act=move]")
            self.click("[data-act=loc][data-id=%s]" % arg)
        elif verb == "exit":
            self.is_screen("investigate")
            self.click("[data-act=move]")
            self.click("[data-act=exit]")
            self.expect_first(self.case["exit"]["script"])
        elif verb == "press":
            ce, sid = arg.split(".")
            self.goto_stmt(ce, sid)
            st = self.statement(ce, sid)
            self.click("[data-act=cepress]")
            self.expect_first(st["press"])
            if ce == "ce1":
                self.pressed.add(sid)
        elif verb == "present":
            ev, _, where = arg.partition("@")
            ce, sid = where.split(".")
            self.goto_stmt(ce, sid)
            st = self.statement(ce, sid)
            self.cred_before = self.cred()
            self.stills = []
            self.click("[data-act=cepresent]")
            self.pick_evidence(ev)
            soft = [x["script"] for x in st.get("soft", []) if x["ev"] == ev]
            if st.get("solve", {}).get("ev") == ev:
                self.expect_first(st["solve"]["script"])
                check(self.text("#shout") == self.S["shoutAce"], "solve of %s.%s shows %r" % (ce, sid, self.text("#shout")))
                self.solved.add(where)
            elif soft:
                self.expect_first(soft[0])
            elif self.cred_before > 1:
                self.expect_first(self.case["ces"][ce].get("wrong", self.case["wrong"]))
            else:
                self.expect_first(self.case["gameover"])
        elif verb == "demand":
            self.is_screen("demand")
            dem = self.state()["dem"]
            d = self.case["demands"][dem]
            self.cred_before = self.cred()
            self.click("[data-act=present]")
            self.pick_evidence(arg)
            if arg in d["answer"]:
                self.expect_first(d["script"])
                check(self.text("#shout") == self.S["shoutAce"], "answer of %s shows %r" % (dem, self.text("#shout")))
                self.solved.add(dem)
            else:
                self.expect_first(d.get("wrong", self.case["wrong"]))
        elif verb == "retry":
            self.is_screen("gameover")
            self.click("[data-act=retry]")
        elif verb == "totitle":
            self.click("[data-act=totitle]")
        else:
            raise Fail("unknown walkthrough action " + a)

    # ---------- named checks ----------
    def named(self, name):
        S, T = self.S, self.T
        letter, _, part = name.partition(".")
        if name == "a":
            self.is_screen("title")
            sel = "[data-act=case][data-pack=%s][data-case=%s]" % (PACK, CASE)
            check(self.exists(sel), "no case row")
            tg = self.ev("(function(){var a=document.querySelectorAll(%s),o=[],i;for(i=0;i<a.length;i++)o.push(a[i].textContent);return o;})()"
                         % json.dumps(sel + " .tag"))
            check("IT" in tg and "EN" in tg, "case tags %r" % tg)
            check(self.text("#case-status-%s-%s" % (PACK, CASE)) == S["statusNew"], "status is not new")
            check(self.text("#app-version") == "v1.0.0", "version %r" % self.text("#app-version"))
        elif name == "b":
            self.is_screen("say")
            check(norm(self.say_text()) == norm(T["lines"]["pro_1"]), "prologue text %r" % self.say_text())
        elif name == "c":
            self.is_screen("investigate")
            check("scarf" in self.state()["ev"], "scarf not in the record")
            self.click("[data-act=record]")
            sel = "[data-act=ev][data-id=scarf]"
            self.find_row(sel)
            check(self.text(sel).strip() == T["evidence"]["scarf"]["name"], "record row %r" % self.text(sel))
            self.click("[data-act=back]")
        elif name == "d.topic":
            self.is_screen("investigate")
            self.click("[data-act=talk]")
            cls = self.attr("[data-act=topic][data-id=argument]", "class") or ""
            cls2 = self.attr("[data-act=topic][data-id=leaving]", "class") or ""
            check("seen" in cls.split(), "the used topic is not grey")
            check("seen" not in cls2.split(), "an unused topic is grey")
            self.click("[data-act=back]")
        elif name == "d.present":
            check(self.last_present == ("custodian", "scarf"), "presenting to a character did not run")
        elif name == "e":
            self.is_screen("investigate")
            st0 = self.state()
            self.reload()
            self.click("[data-act=case][data-pack=%s][data-case=%s]" % (PACK, CASE))
            check(self.exists("[data-act=cont]") and self.exists("[data-act=newgame]"), "no Continue / New game after reload")
            self.click("[data-act=cont]")
            self.is_screen("investigate")
            check(self.text("#loc-name") == T["locations"][st0["loc"]], "resumed at %r" % self.text("#loc-name"))
            self.click("[data-act=record]")
            ids = self.list_ids("ev")
            check(ids == st0["ev"], "record after reload %r, before %r" % (ids, st0["ev"]))
            self.click("[data-act=back]")
        elif name == "f.no":
            self.click("[data-act=move]")
            check(not self.exists("[data-act=exit]"), "exit shown with an incomplete record")
            self.click("[data-act=back]")
        elif name == "f.yes":
            self.click("[data-act=move]")
            check(self.exists("[data-act=exit]"), "no exit with a complete record")
            check(self.text("[data-act=exit]") == T["labels"][self.case["exit"]["label"]], "exit label %r" % self.text("[data-act=exit]"))
            self.click("[data-act=back]")
        elif name == "g":
            want = set(s["id"] for s in self.case["ces"]["ce1"]["statements"])
            check(self.pressed == want, "pressed %r of %r" % (sorted(self.pressed), sorted(want)))
        elif name == "h":
            check(self.cred_before == 5, "credibility before the wrong presentation: %r" % self.cred_before)
            check(self.cred() == 4 and self.state()["cred"] == 4, "credibility after: %r" % self.cred())
        elif name == "i.soft":
            check(self.cred() == self.cred_before, "soft hint cost: %r -> %r" % (self.cred_before, self.cred()))
        elif name == "i.reveal":
            check(self.state()["flags"].get("ce3_beep") is True, "ce3_beep not set")
            self.goto_stmt("ce3", "s2b")
            pos = fmt(S["statementOf"], {"n": 3, "m": 4})
            check(self.text("#ce-title").endswith(pos), "CE title %r, expected %s" % (self.text("#ce-title"), pos))
        elif name == "j":
            want = set()
            for ce, cd in self.case["ces"].items():
                for st in cd["statements"]:
                    if "solve" in st:
                        want.add("%s.%s" % (ce, st["id"]))
            want |= set(self.case["demands"].keys())
            check(self.solved == want, "solved %r, expected %r" % (sorted(self.solved), sorted(want)))
        elif name == "k.over":
            self.is_screen("gameover")
            check(S["verdictGuilty"] in self.stills, "no GUILTY still before game over (stills %r)" % self.stills)
            check(S["gameOver"] in self.text("#scr-gameover"), "no game over text")
        elif name == "k.retry":
            self.is_screen("ce")
            check(self.cred() == 5, "credibility after retry %r" % self.cred())
            check(self.attr("#ce-stmt", "data-id") == "s1", "retry statement %r" % self.attr("#ce-stmt", "data-id"))
            check(self.text("#ce-title").startswith(T["ces"][self.case["ces"]["ce4"]["title"]]), "retry CE %r" % self.text("#ce-title"))
        elif name == "l.still":
            self.is_screen("still")
            check(self.text("#shout") == S["verdictNotGuilty"], "verdict %r" % self.text("#shout"))
        elif name == "l.end":
            self.is_screen("end")
            check(S["caseEnd"] in self.text("#scr-end"), "no case-closed text")
        elif name == "l":
            self.is_screen("title")
            check(self.text("#case-status-%s-%s" % (PACK, CASE)) == S["statusSolved"], "status %r" % self.text("#case-status-%s-%s" % (PACK, CASE)))
        else:
            raise Fail("unknown check " + name)
        return letter, part


def play(r, walk, results):
    """Runs the walkthrough; results maps letter -> status. Raises Fail with .check set."""
    full = r.cfg["full"]
    want_shots = None if full else list(r.cfg["shots"])
    done_parts = {}
    for idx, a in enumerate(walk):
        verb, _, arg = a.partition(":")
        nxt = "m"
        for b in walk[idx:]:
            if b.startswith("check:"):
                nxt = b[6:].partition(".")[0]
                break
        try:
            if verb == "check":
                if not full:
                    continue
                letter, part = r.named(arg)
                done_parts.setdefault(letter, set()).add(part)
                if done_parts[letter] >= PARTS.get(letter, {""}):
                    results[letter] = "PASS"
            elif verb == "shot":
                if full or arg in want_shots:
                    r.shot(arg)
                if not full and all(s in r.taken for s in want_shots):
                    break
            else:
                r.act(a)
        except Fail as e:
            if e.check is None:
                e.check = nxt if verb != "check" else arg.partition(".")[0]
            e.args = ("at step %d %r: %s" % (idx, a, e.args[0]),)
            raise
        except RuntimeError as e:
            raise Fail("at step %d %r: %s" % (idx, a, e), nxt if verb != "check" else arg.partition(".")[0])
    if not full:
        missing = [s for s in want_shots if s not in r.taken]
        if missing:
            raise Fail("shots not taken: %s" % ", ".join(missing), "m")
        if "investigation" in r.taken:
            results["q"] = "PASS"
        return
    locs = set(r.case["locations"])
    for k in ("o", "p"):
        if r.inspected != locs:
            raise Fail("(%s) locations never visited: %s" % (k, ", ".join(sorted(locs - r.inspected))), k)
        results[k] = "PASS"
    if not set(Q_SCREENS) <= r.q_seen:
        raise Fail("(q) screens never seen: %s" % ", ".join(sorted(set(Q_SCREENS) - r.q_seen)), "q")
    results["q"] = "PASS"


def main():
    ap = argparse.ArgumentParser(description="End-to-end UI test of Ace Detective in headless Chrome.")
    ap.add_argument("--docs", action="store_true", help="copy the 600x800 screenshots to docs/images/screens/")
    ap.add_argument("--shots", default=None)
    ap.add_argument("--scratch", default=None)
    a = ap.parse_args()
    scratch = a.scratch or default_scratch()
    shots = a.shots or os.path.join(scratch, "screenshots")
    os.makedirs(shots, exist_ok=True)
    for p in glob.glob(os.path.join(shots, "*.png")):
        os.remove(p)
    if a.docs:
        for p in glob.glob(os.path.join(DOCS, "600x800-*.png")):
            m = DOC_RX.match(os.path.basename(p))
            if m and m.group(1) not in DOC_SHOTS:
                os.remove(p)
                print("removed old doc shot %s" % p)
    with open(WALK, encoding="utf-8") as f:
        walk = json.load(f)
    t0 = time.time()
    report = []
    try:
        with Chrome(scratch) as c:
            for cfg in RUNS:
                names = CHECKS if cfg["full"] else [x for x in CHECKS if x[0] in ("m", "q")]
                results = dict((k, "NOT RUN") for k, _ in names)
                err = None
                r = Run(c, cfg, shots, a.docs)
                t1 = time.time()
                try:
                    r.load_fresh()
                    play(r, walk, results)
                    for k, _ in names:
                        if results[k] == "NOT RUN" and k != "m":
                            results[k] = "FAIL"
                            err = err or ("check (%s) never ran" % k)
                    results["m"] = "PASS"
                except Fail as e:
                    k = e.check if e.check in results else "m"
                    results[k] = "FAIL"
                    err = str(e)
                except RuntimeError as e:
                    results["m"] = "FAIL"
                    err = str(e)
                print("run %s: %s in %d s" % (r.where, "FAIL" if err else "OK", time.time() - t1))
                sys.stdout.flush()
                report.append((r.where, names, results, err))
    except RuntimeError as e:
        print("e2e_ui: Chrome failed: %s" % e)
        return 1
    print("")
    np = nf = nn = 0
    for where, names, results, err in report:
        for k, desc in names:
            st = results[k]
            np += st == "PASS"
            nf += st == "FAIL"
            nn += st == "NOT RUN"
            print("%-7s %-15s (%s) %s" % (st, where, k, desc))
        if err:
            print("        %s: %s" % (where, err))
    print("")
    print("e2e_ui: %d PASS, %d FAIL, %d NOT RUN in %d s (%d screenshots in %s)"
          % (np, nf, nn, time.time() - t0, len(glob.glob(os.path.join(shots, "*.png"))), shots))
    return 1 if (nf or nn) else 0


if __name__ == "__main__":
    sys.exit(main())
