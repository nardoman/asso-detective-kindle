#!/usr/bin/env python3
"""Engine unit tests: loads tools/harness.html (engine + registry) in headless
Chrome over CDP, loads the UI languages, the shared art manifest, the
fixture pack tools/fixtures/mini/ and the core pack (case 1 smoke checks),
then evaluates engine calls directly.

Usage: test_engine.py [--scratch DIR]
Prints one 'PASS <name>' or 'FAIL <name>: <detail>' line per check and exits 1
on any FAIL. Scratch: --scratch, else $ACEDET_SCRATCH, else %TEMP%/acedet-test.
"""
import argparse
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402

HARNESS = os.path.join(HERE, "harness.html")

INDEX = {
    "langs": ["../package/app/lang/en.js", "../package/app/lang/it.js"],
    "art": ["../package/app/art/art.js"],
    "packs": [{"dir": "fixtures/mini/", "files": ["pack.js", "art.js", "text.en.js", "text.it.js"]},
              {"dir": "../package/app/packs/core/", "files": ["pack.js", "text.en.js", "text.it.js"]}],
}

# The design's UI string keys (design.md, "lang/<code>.js").
LANG_KEYS = sorted(
    "appTitle play newGame continueGame restart restartConfirm language chooseLanguage back next menu "
    "examine talk present move record presentThis press prev statementOf credibility evidenceAdded "
    "nothingHere nobodyHere noTopics shoutAce shoutProtest verdictNotGuilty verdictGuilty gameOver "
    "retry toTitle caseEnd statusNew statusInProgress statusSolved notAvailable noCases savedLost "
    "pageOf prevPage nextPage demandTitle examineHint idlePerson idleEmpty".split())

# Test helpers installed in the page after the load. T.S is the current state.
HELPERS = r"""
window.T = (function () {
  var E = ACEDET.engine, T = {};
  var BLOCK = {say: 1, gain: 1, still: 1};
  T.C = function () { return ACEDET.getCase('mini', 'c1'); };
  T.v = function () { return E.view(T.C(), T.S); };
  T.label = function (v) {
    return v.kind + (v.t ? ':' + v.t : '') + (v.ev ? ':' + v.ev : '') + (v.sys ? ':' + v.sys : '') + (v.shout ? ':' + v.shout : '');
  };
  T.must = function (a) {
    var r = E.act(T.C(), T.S, a);
    if (!r.ok) throw new Error('act ' + JSON.stringify(a) + ' rejected in mode ' + T.S.mode + ': ' + r.error);
    T.S = r.state;
    return T.v();
  };
  /* Acts, then taps Next through every blocking view; returns their labels. */
  T.play = function (a) {
    var out = [], n = 0;
    if (a) T.must(a);
    while (BLOCK[T.S.mode] === 1) {
      if (++n > 200) throw new Error('play stuck');
      out.push(T.label(T.v()));
      T.must({a: 'next'});
    }
    return out;
  };
  T.reset = function () {
    T.S = E.newGame('mini', T.C(), ACEDET.packs.mini.version);
    if (!T.S) throw new Error('newGame failed');
    return T.v();
  };
  T.start = function () { T.reset(); T.play(null); return T.v(); };
  /* Collects both items; returns the labels of the last examine. */
  T.collect = function () {
    T.start();
    T.play({a: 'examine', hot: 'desk'});
    T.play({a: 'examine', hot: 'box'});
    T.play({a: 'talk', who: 'guard', topic: 'secret'});
    return T.play({a: 'examine', hot: 'box'});
  };
  T.toCe1 = function () { T.collect(); T.play({a: 'exit'}); return T.v(); };
  T.eq = function (a, b) { return JSON.stringify(a) === JSON.stringify(b); };
  T.copy = function (x) { return JSON.parse(JSON.stringify(x)); };
  return T;
})();
true;
"""

# (name, JS function body returning true on success or a detail string).
CHECKS = [
    ("ACEDET.messages empty after the clean load", r"""
        if (ACEDET.messages.length) return JSON.stringify(ACEDET.messages);
        if (!T.C()) return 'fixture case not registered';
        return true;"""),
    ("lang it/en key sets identical", r"""
        var en = Object.keys(ACEDET.langs.en.strings).sort(), it = Object.keys(ACEDET.langs.it.strings).sort();
        if (!T.eq(en, it)) return 'en=' + en.join(',') + ' it=' + it.join(',');
        if (!T.eq(en, %s)) return 'keys differ from the design: ' + en.join(',');
        var s = JSON.stringify([ACEDET.langs.en.strings, ACEDET.langs.it.strings]);
        if (/[\[\]]/.test(s.replace(/^\[|\]$/g, ''))) return 'square bracket in a string';
        return true;""" % json.dumps(LANG_KEYS)),
    ("new game first block", r"""
        var v = T.reset();
        if (v.kind !== 'say' || v.t !== 'pro_1' || v.who !== null || v.cred !== 5 || v.court !== false) return JSON.stringify(v);
        return true;"""),
    ("investigation view", r"""
        var v = T.start();
        if (v.kind !== 'investigate' || v.loc !== 'hall' || v.bg !== 'bg_hall') return JSON.stringify(v);
        if (!T.eq(v.people, [{who: 'guard', x: 'normal', topics: [{id: 'night', seen: false}, {id: 'loop', seen: false}], idle: null}])) return 'people ' + JSON.stringify(v.people);
        if (v.idle !== null) return 'idle ' + JSON.stringify(v.idle);
        if (!T.eq(v.hotspots, [{id: 'box', seen: false, spot: 'box'}, {id: 'desk', seen: false, spot: 'desk'}, {id: 'wall', seen: false, rect: [0, 0, 20, 20]}])) return 'hotspots ' + JSON.stringify(v.hotspots);
        if (!T.eq(v.moves, ['hall', 'yard']) || v.exitAvailable !== false || v.exitLabel !== null) return JSON.stringify(v);
        if (!T.S.seen['e:hall']) return 'enter script not recorded';
        var p = T.play({a: 'talk', who: 'guard', topic: 'night'});
        if (!T.eq(p, ['say:night_1'])) return 'talk ' + JSON.stringify(p);
        if (T.v().people[0].topics[0].seen !== true) return 'topic not seen';
        p = T.play({a: 'examine', hot: null});
        if (!T.eq(p, ['say:nothingHere'])) return 'examine null ' + JSON.stringify(p);
        p = T.play({a: 'move', to: 'yard'});
        if (T.v().loc !== 'yard' || p.length) return 'move ' + JSON.stringify(T.v());
        T.play({a: 'move', to: 'hall'});
        if (T.v().loc !== 'hall' || T.v().kind !== 'investigate') return 'move back ' + JSON.stringify(T.v());
        return true;"""),
    ("get idempotent", r"""
        T.start();
        var a = T.play({a: 'examine', hot: 'desk'}), b = T.play({a: 'examine', hot: 'desk'});
        if (!T.eq(a, ['say:desk_1', 'gain:note'])) return 'first ' + JSON.stringify(a);
        if (!T.eq(b, ['say:desk_1'])) return 'second ' + JSON.stringify(b);
        if (!T.eq(T.S.ev, ['note'])) return 'ev ' + JSON.stringify(T.S.ev);
        if (T.v().hotspots[1].seen !== true) return 'hotspot not seen';
        return true;"""),
    ("conditions", r"""
        var st = {flags: {a: true}, ev: ['note']}, t = ACEDET.engine.test;
        var cases = [
          [{flag: 'a'}, true], [{flag: 'b'}, false], [{has: 'note'}, true], [{has: 'cake'}, false],
          [{not: {flag: 'b'}}, true], [{not: {has: 'note'}}, false],
          [{all: [{flag: 'a'}, {has: 'note'}]}, true], [{all: [{flag: 'a'}, {has: 'cake'}]}, false],
          [{any: [{flag: 'b'}, {has: 'note'}]}, true], [{any: [{flag: 'b'}, {has: 'cake'}]}, false],
          [{all: [{any: [{flag: 'b'}, {flag: 'a'}]}, {not: {has: 'cake'}}]}, true]];
        for (var i = 0; i < cases.length; i++) if (t(cases[i][0], st) !== cases[i][1]) return 'condition ' + JSON.stringify(cases[i][0]);
        return true;"""),
    ("3-branch hotspot", r"""
        T.start();
        var topics = T.v().people[0].topics.map(function (x) { return x.id; });
        if (topics.indexOf('secret') >= 0) return 'secret topic visible too early';
        var a = T.play({a: 'examine', hot: 'box'});
        if (!T.eq(a, ['say:box_locked']) || T.S.flags.box_seen !== true) return 'locked ' + JSON.stringify(a);
        topics = T.v().people[0].topics.map(function (x) { return x.id; });
        if (topics.indexOf('secret') < 0) return 'secret topic not shown';
        T.play({a: 'talk', who: 'guard', topic: 'secret'});
        var b = T.play({a: 'examine', hot: 'box'});
        if (!T.eq(b, ['say:box_open', 'gain:cake'])) return 'open ' + JSON.stringify(b);
        var c = T.play({a: 'examine', hot: 'box'});
        if (!T.eq(c, ['say:box_empty'])) return 'empty ' + JSON.stringify(c);
        return true;"""),
    ("exit hint plays once", r"""
        T.start();
        var r = ACEDET.engine.act(T.C(), T.S, {a: 'exit'});
        if (r.ok) return 'exit accepted before the record is complete';
        var a = T.collect();
        if (!T.eq(a, ['say:box_open', 'gain:cake', 'say:hint_1'])) return 'hint ' + JSON.stringify(a);
        var b = T.play({a: 'examine', hot: 'wall'});
        if (!T.eq(b, ['say:wall_1'])) return 'second return ' + JSON.stringify(b);
        var v = T.v();
        if (!v.exitAvailable || v.exitLabel !== 'go_court' || T.S.seen.exit_hint !== true) return JSON.stringify(v);
        return true;"""),
    ("court background and portrait", r"""
        T.collect();
        T.must({a: 'exit'});
        var v = T.v();
        if (v.kind !== 'say' || v.t !== 'trial_1' || v.bg !== 'court_judge' || !T.eq(v.por, {c: 'judge', x: 'normal'}) || v.court !== true) return JSON.stringify(v);
        T.must({a: 'next'});
        v = T.v();
        if (v.kind !== 'ce' || v.id !== 'ce1' || v.stmt !== 's1' || v.i !== 0 || v.n !== 3 || v.witness !== 'guard' || v.x !== 'normal' || v.cred !== 5 || v.title !== 'ce1') return JSON.stringify(v);
        T.play({a: 'ce', op: 'press'});
        v = T.v();
        T.must({a: 'ce', op: 'next'});
        T.must({a: 'ce', op: 'press'});
        v = T.v();
        if (v.bg !== 'court_defense' || !T.eq(v.por, {c: 'ace', x: 'point'})) return 'press ' + JSON.stringify(v);
        T.must({a: 'next'});
        v = T.v();
        if (v.bg !== 'court_witness' || !T.eq(v.por, {c: 'guard', x: 'sweat'})) return 'witness ' + JSON.stringify(v);
        return true;"""),
    ("wrong 5->4", r"""
        T.toCe1();
        var a = T.play({a: 'present', ev: 'cake'}), v = T.v();
        if (!T.eq(a, ['say:ce1_wrong_1'])) return 'script ' + JSON.stringify(a);
        if (v.kind !== 'ce' || v.stmt !== 's1' || v.cred !== 4) return JSON.stringify(v);
        return true;"""),
    ("soft hint free", r"""
        T.toCe1();
        T.must({a: 'ce', op: 'next'});
        var a = T.play({a: 'present', ev: 'cake'}), v = T.v();
        if (!T.eq(a, ['say:ce1_hint_1'])) return 'script ' + JSON.stringify(a);
        if (v.kind !== 'ce' || v.stmt !== 's2' || v.cred !== 5) return JSON.stringify(v);
        return true;"""),
    ("press reveals 2b", r"""
        T.toCe1();
        var v = T.must({a: 'ce', op: 'next'});
        if (v.stmt !== 's2' || v.n !== 3 || v.i !== 1) return 'before ' + JSON.stringify(v);
        var a = T.play({a: 'ce', op: 'press'});
        if (!T.eq(a, ['say:ce1_p2_1', 'say:ce1_p2_2'])) return 'press ' + JSON.stringify(a);
        v = T.v();
        if (v.kind !== 'ce' || v.stmt !== 's2' || v.n !== 4) return 'after ' + JSON.stringify(v);
        v = T.must({a: 'ce', op: 'next'});
        if (v.stmt !== 's2b' || v.i !== 2 || v.t !== 'ce1_s2b') return 'next ' + JSON.stringify(v);
        return true;"""),
    ("ce next wraps through the loop script", r"""
        T.toCe1();
        T.must({a: 'ce', op: 'next'});
        T.must({a: 'ce', op: 'next'});
        var a = T.play({a: 'ce', op: 'next'}), v = T.v();
        if (!T.eq(a, ['say:ce1_loop_1']) || v.stmt !== 's1') return JSON.stringify([a, v]);
        v = T.must({a: 'ce', op: 'prev'});
        if (v.stmt !== 's1') return 'prev ' + JSON.stringify(v);
        return true;"""),
    ("cred 0 -> gameover", r"""
        T.toCe1();
        for (var i = 0; i < 4; i++) T.play({a: 'present', ev: 'cake'});
        if (T.v().cred !== 1) return 'cred ' + T.v().cred;
        var a = T.play({a: 'present', ev: 'cake'}), v = T.v();
        if (!T.eq(a, ['say:go_1', 'still:guilty'])) return 'script ' + JSON.stringify(a);
        if (v.kind !== 'gameover' || v.cred !== 0) return JSON.stringify(v);
        return true;"""),
    ("retry -> checkpoint with cred 5", r"""
        T.toCe1();
        T.must({a: 'ce', op: 'next'});
        T.play({a: 'ce', op: 'press'});
        if (T.S.flags.ce1_beep !== true) return 'press did not set the flag';
        for (var i = 0; i < 5; i++) T.play({a: 'present', ev: 'note'});
        if (T.v().kind !== 'gameover') return 'not game over: ' + JSON.stringify(T.v());
        var v = T.must({a: 'retry'});
        if (v.kind !== 'ce' || v.id !== 'ce1' || v.stmt !== 's1' || v.cred !== 5 || v.n !== 3) return JSON.stringify(v);
        if (T.S.flags.ce1_beep || !T.S.cp) return 'state ' + JSON.stringify(T.S);
        return true;"""),
    ("save round trip", r"""
        var E = ACEDET.engine, states = [], s, i, err;
        T.start(); states.push(T.S);
        T.play({a: 'examine', hot: 'desk'}); T.must({a: 'examine', hot: 'box'}); states.push(T.S);
        T.toCe1(); T.must({a: 'ce', op: 'next'}); states.push(T.S);
        T.must({a: 'present', ev: 'note'}); states.push(T.S);
        for (i = 0; i < states.length; i++) {
          s = JSON.parse(JSON.stringify(states[i]));
          err = E.validateState(T.C(), s);
          if (err !== null) return 'state ' + i + ': ' + err;
          if (!T.eq(E.view(T.C(), s), E.view(T.C(), states[i]))) return 'view ' + i + ' differs';
        }
        return true;"""),
    ("validateState rejects a stale index", r"""
        var E = ACEDET.engine, s;
        T.toCe1();
        s = T.copy(T.S); s.ce.i = 99;
        if (E.validateState(T.C(), s) === null) return 'statement index 99 accepted';
        s = T.copy(T.S); s.cp.ce.i = 7;
        if (E.validateState(T.C(), s) === null) return 'checkpoint index 7 accepted';
        T.start(); T.must({a: 'examine', hot: 'desk'});
        s = T.copy(T.S); s.pc = 999;
        if (E.validateState(T.C(), s) === null) return 'pc 999 accepted';
        s = T.copy(T.S); s.ev = ['ghost'];
        if (E.validateState(T.C(), s) === null) return 'unknown evidence accepted';
        s = T.copy(T.S); s.kase = 'c9';
        if (E.validateState(T.C(), s) === null) return 'other case accepted';
        return true;"""),
    ("validateCase rejects a bad reference", r"""
        var E = ACEDET.engine, art = ACEDET.artLookup('mini'), c, err;
        if (E.validateCase(T.C(), art) !== null) return 'fixture invalid: ' + E.validateCase(T.C(), art);
        c = T.copy(T.C()); c.scripts.prologue[2].investigate = 'nowhere';
        err = E.validateCase(c, null);
        if (!err || err.indexOf('unknown location nowhere') < 0) return 'location: ' + err;
        c = T.copy(T.C()); c.scripts.x_box[0]['goto'] = 'nope';
        if (!E.validateCase(c, null)) return 'goto accepted';
        c = T.copy(T.C()); c.scripts.prologue[0].foo = 1;
        err = E.validateCase(c, null);
        if (!err || err.indexOf('unknown step key foo') < 0) return 'step key: ' + err;
        c = T.copy(T.C()); c.ces.ce2.statements[1].solve.ev = 'ghost';
        if (!E.validateCase(c, null)) return 'solve evidence accepted';
        c = T.copy(T.C()); c.locations.hall.hotspots[0].spot = 'nope';
        if (E.validateCase(c, null) !== null) return 'null lookup did not skip spot checks';
        err = E.validateCase(c, art);
        if (!err || err.indexOf('unknown spot nope') < 0) return 'spot: ' + err;
        c = T.copy(T.C()); c.evidence.cake.icon = 'ev_ghost';
        if (E.validateCase(c, null) !== null || !E.validateCase(c, art)) return 'art id check';
        return true;"""),
    ("missing text key -> available lacks that language", r"""
        var R = ACEDET, langs = R.available('mini', 'c1').slice().sort(), lines = R.texts.mini.it.cases.c1.lines, keep = lines.pro_1, now, miss;
        if (!T.eq(langs, ['en', 'it'])) return 'before ' + JSON.stringify(langs);
        delete lines.pro_1;
        now = R.available('mini', 'c1');
        miss = R.missingText('mini', 'it', T.C());
        lines.pro_1 = keep;
        if (!T.eq(now, ['en'])) return 'after ' + JSON.stringify(now);
        if (!T.eq(miss, ['lines.pro_1'])) return 'missing ' + JSON.stringify(miss);
        if (!T.eq(R.available('mini', 'c1').slice().sort(), ['en', 'it'])) return 'not restored';
        return true;"""),
    ("full fixture playthrough reaches the end", r"""
        T.toCe1();
        T.must({a: 'ce', op: 'next'});
        T.play({a: 'ce', op: 'press'});
        T.must({a: 'ce', op: 'next'});
        var a = T.play({a: 'present', ev: 'note'}), v = T.v();
        if (!T.eq(a, ['still:ace', 'say:ce1_win_1']) || v.kind !== 'ce' || v.id !== 'ce2') return 'ce1 ' + JSON.stringify([a, v]);
        T.must({a: 'ce', op: 'next'});
        a = T.play({a: 'present', ev: 'cake'}); v = T.v();
        if (!T.eq(a, ['still:ace', 'say:ce2_win_1']) || v.kind !== 'demand' || v.id !== 'd1' || v.prompt !== 'd1') return 'ce2 ' + JSON.stringify([a, v]);
        a = T.play({a: 'present', ev: 'cake'}); v = T.v();
        if (!T.eq(a, ['say:wrong_1']) || v.kind !== 'demand' || v.cred !== 4) return 'demand wrong ' + JSON.stringify([a, v]);
        a = T.play({a: 'present', ev: 'note'}); v = T.v();
        if (!T.eq(a, ['still:notguilty', 'say:end_1']) || v.kind !== 'end') return 'd1 ' + JSON.stringify([a, v]);
        return true;"""),
    ("loop guard -> ok:false + 'script loop in' message", r"""
        T.start();
        ACEDET.messages.length = 0;
        var before = T.S, r = ACEDET.engine.act(T.C(), T.S, {a: 'talk', who: 'guard', topic: 'loop'});
        var msgs = ACEDET.messages.slice();
        ACEDET.messages.length = 0;
        if (r.ok !== false || r.error !== 'loop') return JSON.stringify(r);
        if (r.state !== before || before.mode !== 'investigate') return 'state changed';
        if (msgs.length !== 1 || msgs[0].indexOf('script loop in loop_a') !== 0) return JSON.stringify(msgs);
        return true;"""),
    # Smoke checks on the real case 1 (package/app/packs/core/).
    ("c1: validateCase null after finalize", r"""
        var c = ACEDET.getCase('core', 'c1');
        if (!c) return 'core/c1 not registered';
        var err = ACEDET.engine.validateCase(c, ACEDET.artLookup('core'));
        return err === null ? true : err;"""),
    ("c1: available in en and it", r"""
        var langs = ACEDET.available('core', 'c1').slice().sort();
        if (!T.eq(langs, ['en', 'it'])) return JSON.stringify(langs) + ' missing it: ' + JSON.stringify(ACEDET.missingText('core', 'it', ACEDET.getCase('core', 'c1')));
        return true;"""),
    ("c1: newGame shows pro_1", r"""
        var c = ACEDET.getCase('core', 'c1'), E = ACEDET.engine;
        var s = E.newGame('core', c, ACEDET.packs.core.version), v = s && E.view(c, s);
        if (!v || v.kind !== 'say' || v.t !== 'pro_1' || v.who !== null) return JSON.stringify(v);
        return true;"""),
    ("idle in the view", r"""
        var c = ACEDET.getCase('core', 'c1'), E = ACEDET.engine, n = 0, r;
        var s = E.newGame('core', c, ACEDET.packs.core.version);
        while (s.mode !== 'investigate') {
          if (++n > 200) return 'prologue did not reach the investigation (mode ' + s.mode + ')';
          r = E.act(c, s, {a: 'next'});
          if (!r.ok) return 'next rejected in mode ' + s.mode + ': ' + r.error;
          s = r.state;
        }
        var v = E.view(c, s);
        if (v.loc !== 'visit') return 'investigation starts at ' + v.loc;
        if (v.idle !== 'idle_visit') return 'v.idle ' + JSON.stringify(v.idle);
        if (v.people.length !== 1 || v.people[0].idle !== 'idle_visit_student') return 'people ' + JSON.stringify(v.people);
        return true;"""),
    ("c1: ACEDET.messages empty", r"""
        return ACEDET.messages.length ? JSON.stringify(ACEDET.messages) : true;"""),
]


def default_scratch():
    return os.environ.get("ACEDET_SCRATCH") or os.path.join(tempfile.gettempdir(), "acedet-test")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scratch", default=None, help="scratch dir for the Chrome profile")
    args = ap.parse_args()
    scratch = args.scratch or default_scratch()
    failed = 0
    with cdp.Chrome(scratch) as c:
        c.navigate(cdp.file_url(HARNESS))
        c.eval("window.__loaded = false; ACEDET.load(%s, function () { window.__loaded = true; }); true"
               % json.dumps(INDEX))
        deadline = time.time() + 30
        while not c.eval("window.__loaded === true"):
            if time.time() > deadline:
                print("FAIL load: ACEDET.load did not finish; messages: %s" % c.eval("JSON.stringify(ACEDET.messages)"))
                return 1
            time.sleep(0.1)
        c.eval(HELPERS)
        for name, body in CHECKS:
            expr = "(function () { try {\n%s\n} catch (e) { return 'exception: ' + e; } })()" % body
            try:
                r = c.eval(expr)
            except Exception as e:  # CDP or JS syntax error
                r = "eval error: %s" % e
            if r is True:
                print("PASS %s" % name)
            else:
                failed += 1
                print("FAIL %s: %s" % (name, r))
    print("test_engine: %d check(s), %d failed" % (len(CHECKS), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
