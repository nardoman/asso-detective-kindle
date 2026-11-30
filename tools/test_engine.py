#!/usr/bin/env python3
"""Engine unit tests: loads tools/harness.html (engine + registry) in headless
Chrome over CDP, loads the UI languages, the shared art manifest, the
fixture packs tools/fixtures/mini/ and story2/, the core pack (case 1 smoke
checks) and the story pack (episode 1 smoke checks), then evaluates engine calls directly.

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
              {"dir": "../package/app/packs/core/", "files": ["pack.js", "text.en.js", "text.it.js"]},
              {"dir": "../package/app/packs/story/", "files": ["pack.js", "text.en.js", "text.it.js"]},
              {"dir": "fixtures/story2/", "files": ["pack.js", "text.en.js", "text.it.js"], "kind": "usb"}],
}

# A pack file served as a data: URL. D.load appends the file name to the dir,
# so the payload ends with '//' and the name lands in a comment.
def data_dir(js):
    from urllib.parse import quote
    return "data:text/javascript;charset=utf-8," + quote(js + "//", safe="")


KIND_INDEX = {
    "events": {"status": "cached", "fresh": 2},
    "packs": [
        {"dir": data_dir('ACEDET.addPack({"format": 1, "id": "kind_k", "version": [1, 0, 0], "cases": []});'),
         "files": ["pack.js"], "kind": "kpm"},
        {"dir": data_dir('ACEDET.addPack({"format": 1, "id": "kind_w", "version": [1, 0, 0], "cases": []});'),
         "files": ["pack.js"], "kind": "weird"},
        {"dir": data_dir('ACEDET.addPack({"format": 1, "id": "kind_n", "version": [1, 0, 0], "cases": []});'),
         "files": ["pack.js"]},
    ],
}

# The design's UI string keys (design.md, "lang/<code>.js").
LANG_KEYS = sorted(
    "appTitle play newGame continueGame restart restartConfirm language chooseLanguage back next menu "
    "examine talk present move record presentThis press prev statementOf credibility evidenceAdded "
    "nothingHere nobodyHere noTopics shoutAce shoutProtest verdictNotGuilty verdictGuilty gameOver "
    "retry toTitle caseEnd statusNew statusInProgress statusSolved notAvailable noCases savedLost "
    "pageOf prevPage nextPage demandTitle examineHint idlePerson idleEmpty "
    "storyMode casesMenu eventsMenu statusLocked noEvents eventsOk eventsCached eventsOffline eventsOff "
    "eventsTimeout eventsError eventsNoTools".split())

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
    # Story mode (fixture tools/fixtures/story2/: story s2 = episodes a, b).
    ("carry validation", r"""
        var E = ACEDET.engine, b = ACEDET.getCase('story2', 'b'), c, err, i;
        if (!b) return 'story2/b not registered';
        if (E.validateCase(b, ACEDET.artLookup('story2')) !== null) return 'b invalid: ' + E.validateCase(b, null);
        var bad = [
          [{ev: ['ghost']}, 'carry: unknown evidence ghost'], [{ev: ['key'], extra: []}, 'carry: unknown key extra'],
          [{flags: ['met', 'met']}, 'carry: bad flags id met'], [{flags: ['Bad Flag']}, 'carry: bad flags id'],
          [{ev: 'key'}, 'carry: bad ev'], [['key'], 'bad carry']];
        for (i = 0; i < bad.length; i++) {
          c = T.copy(b); c.carry = bad[i][0];
          err = E.validateCase(c, null);
          if (!err || err.indexOf(bad[i][1]) !== 0) return JSON.stringify(bad[i][0]) + ' -> ' + err;
        }
        c = T.copy(b); c.carry = {};
        if (E.validateCase(c, null) !== null) return 'empty carry rejected';
        c = T.copy(b); c.locations.lab.idle = 'Bad Key';
        if (!E.validateCase(c, null)) return 'bad location idle accepted';
        c = T.copy(b); c.locations.lab.people[1].idle = 'Bad Key';
        if (!E.validateCase(c, null)) return 'bad person idle accepted';
        return true;"""),
    ("newGame carry filtering", r"""
        var E = ACEDET.engine, b = T.copy(ACEDET.getCase('story2', 'b')), s;
        s = E.newGame('story2', b, [1, 0, 0]);
        if (!T.eq(s.ev, []) || !T.eq(s.flags, {})) return 'no carryIn: ' + JSON.stringify([s.ev, s.flags]);
        s = E.newGame('story2', b, [1, 0, 0], {ev: ['ghost', 'key', 'key'], flags: ['other', 'met']});
        if (!T.eq(s.ev, ['key']) || !T.eq(s.flags, {met: true})) return 'filter: ' + JSON.stringify([s.ev, s.flags]);
        b.evidence.note = {icon: 'ev_list'};
        b.carry = {ev: ['note', 'key'], flags: []};
        s = E.newGame('story2', b, [1, 0, 0], {ev: ['key', 'note'], flags: ['met']});
        if (!T.eq(s.ev, ['key', 'note']) || !T.eq(s.flags, {})) return 'order: ' + JSON.stringify([s.ev, s.flags]);
        if (ACEDET.messages.length) return JSON.stringify(ACEDET.messages);
        return true;"""),
    ("newGame ignores a malformed carryIn with a message", r"""
        var E = ACEDET.engine, b = ACEDET.getCase('story2', 'b'), s, m, bad = ['junk', {ev: 'key', flags: []}, {ev: ['key']}, {ev: [1], flags: []}], i;
        var want = ['carry ignored: not an object', 'carry ignored: no ev list', 'carry ignored: no flags list', 'carry ignored: bad ev item'];
        for (i = 0; i < bad.length; i++) {
          ACEDET.messages.length = 0;
          s = E.newGame('story2', b, [1, 0, 0], bad[i]);
          m = ACEDET.messages.slice();
          ACEDET.messages.length = 0;
          if (!s || !T.eq(s.ev, []) || !T.eq(s.flags, {})) return JSON.stringify(bad[i]) + ' state ' + JSON.stringify(s);
          if (!T.eq(m, [want[i]])) return JSON.stringify(bad[i]) + ' messages ' + JSON.stringify(m);
        }
        return true;"""),
    ("carryOut", r"""
        var E = ACEDET.engine, a = ACEDET.getCase('story2', 'a'), s = E.newGame('story2', a, [1, 0, 0]), n = 0, r, out;
        while (s.mode !== 'end') {
          if (++n > 50) return 'case a did not end (mode ' + s.mode + ')';
          r = E.act(a, s, {a: 'next'});
          if (!r.ok) return 'next rejected in mode ' + s.mode;
          s = r.state;
        }
        out = E.carryOut(s);
        if (!T.eq(out, {ev: ['key'], flags: ['met']})) return JSON.stringify(out);
        out.ev.push('x');
        if (s.ev.length !== 1) return 'carryOut shares the evidence list';
        if (!T.eq(E.carryOut({ev: [], flags: {zed: true, alpha: true}}), {ev: [], flags: ['alpha', 'zed']})) return 'flags not sorted';
        return true;"""),
    ("episodeUnlocked truth table", r"""
        var u = ACEDET.engine.episodeUnlocked, ok = {ev: [], flags: []};
        var rows = [
          [0, null, null, false, true], [0, null, null, true, true],
          [1, 'new', ok, false, false], [1, 'progress', ok, true, false],
          [1, 'done', null, false, true], [1, 'done', null, true, false], [1, 'done', {ev: []}, true, false],
          [1, 'done', 'x', true, false], [1, 'done', ok, true, true], [3, 'done', ok, false, true]];
        for (var i = 0; i < rows.length; i++) {
          var r = rows[i];
          if (u(r[0], r[1], r[2], r[3]) !== r[4]) return 'row ' + JSON.stringify(r);
        }
        return true;"""),
    ("stories registered, storyOf, storyLangs, story texts", r"""
        var R = ACEDET;
        if (!T.eq(R.packs.story2.stories, [{id: 's2', order: 1, episodes: ['a', 'b']}])) return 'stories ' + JSON.stringify(R.packs.story2.stories);
        if (!T.eq(R.packs.core.stories, [])) return 'core stories ' + JSON.stringify(R.packs.core.stories);
        if (!T.eq(R.storyOf('story2', 'b'), {story: 's2', index: 1})) return 'storyOf b ' + JSON.stringify(R.storyOf('story2', 'b'));
        if (!T.eq(R.storyOf('story2', 'a'), {story: 's2', index: 0})) return 'storyOf a';
        if (R.storyOf('core', 'c1') !== null || R.storyOf('nopack', 'a') !== null) return 'storyOf of a standalone case';
        if (!T.eq(R.storyLangs('story2', 's2').slice().sort(), ['en', 'it'])) return 'storyLangs ' + JSON.stringify(R.storyLangs('story2', 's2'));
        if (!T.eq(R.storyLangs('story2', 'nope'), [])) return 'storyLangs of an unknown story';
        if (!T.eq(R.texts.story2.en.stories.s2, {title: 'The Two Keys', blurb: 'A tiny two-episode test story.'})) return 'en text ' + JSON.stringify(R.texts.story2.en.stories);
        if (R.texts.story2.it.stories.s2.title !== 'Le due chiavi') return 'it text';
        var keep = R.texts.story2.it.stories.s2;
        delete R.texts.story2.it.stories.s2;
        var langs = R.storyLangs('story2', 's2');
        R.texts.story2.it.stories.s2 = keep;
        if (!T.eq(langs, ['en'])) return 'storyLangs without the it title ' + JSON.stringify(langs);
        return true;"""),
    ("story cut, case in two stories, bad story texts", r"""
        var R = ACEDET, a = T.copy(R.getCase('story2', 'a')), m, want, i, f = T.copy(a);
        R.messages.length = 0;
        if (!R.addPack({format: 1, id: 'cut_t', version: [1, 0, 0], cases: [a],
            stories: [{id: 'x', episodes: ['a', 'zz', 'a']}, {id: 'y', episodes: ['a']}, {id: 'bad', episodes: []}, {id: 'x', episodes: ['a']}]})) return 'addPack failed';
        if (!T.eq(R.packs.cut_t.stories, [{id: 'x', order: null, episodes: ['a']}])) return 'stories ' + JSON.stringify(R.packs.cut_t.stories);
        R.addPackText({format: 1, pack: 'cut_t', lang: 'en', name: 'Cut', cases: {},
            stories: {x: {title: 'X'}, y: {blurb: 'no title'}, z: {title: 5}, w: {title: 'W', blurb: 7}}});
        if (!T.eq(R.texts.cut_t.en.stories, {x: {title: 'X', blurb: null}})) return 'texts ' + JSON.stringify(R.texts.cut_t.en.stories);
        f.evidence.key.icon = 'ev_ghost';
        R.addPack({format: 1, id: 'cut_f', version: [1, 0, 0], cases: [f], stories: [{id: 'f', episodes: ['a']}]});
        if (R.packs.cut_f.stories.length !== 1) return 'cut_f story lost before finalize';
        R.finalize();
        if (R.packs.cut_f.cases.length || R.packs.cut_f.stories.length) return 'finalize kept ' + JSON.stringify(R.packs.cut_f);
        m = R.messages.slice();
        R.messages.length = 0;
        want = ['pack cut_t: story y cut at a: already in story x', 'pack cut_t: story bad dropped: needs 1-20 episodes',
                'pack cut_t: story x dropped: duplicate id', 'pack cut_t: story x cut at zz', 'pack cut_t: story y dropped: no episodes',
                'pack text cut_t/en: stories.y dropped: needs a title', 'pack text cut_t/en: stories.z dropped: needs a title',
                'pack text cut_t/en: stories.w dropped: blurb not a string',
                'pack cut_f: case a skipped: evidence key: unknown art ev_ghost', 'pack cut_f: story f cut at a', 'pack cut_f: story f dropped: no episodes'];
        for (i = 0; i < want.length; i++) {
          var hit = false;
          for (var j = 0; j < m.length; j++) if (m[j].indexOf(want[i]) === 0) hit = true;
          if (!hit) return 'no message "' + want[i] + '" in ' + JSON.stringify(m);
        }
        return true;"""),
    ("pack kind from the index", r"""
        var P = ACEDET.packs;
        if (P.mini.kind !== 'builtin' || P.core.kind !== 'builtin' || P.story2.kind !== 'usb') return JSON.stringify([P.mini.kind, P.core.kind, P.story2.kind]);
        if (!T.eq(ACEDET.events, {status: 'none', fresh: 0})) return 'events ' + JSON.stringify(ACEDET.events);
        return true;"""),
    ("kind and events from a D.load of an inline index", {"async": r"""
        ACEDET.messages.length = 0;
        ACEDET.load(%s, function () {
          var P = ACEDET.packs, m = ACEDET.messages.slice(), r = true;
          ACEDET.messages.length = 0;
          if (!P.kind_k || !P.kind_w || !P.kind_n) r = 'packs not loaded: ' + JSON.stringify(m);
          else if (P.kind_k.kind !== 'kpm' || P.kind_w.kind !== 'usb' || P.kind_n.kind !== 'builtin') r = 'kinds ' + JSON.stringify([P.kind_k.kind, P.kind_w.kind, P.kind_n.kind]);
          else if (!T.eq(ACEDET.events, {status: 'cached', fresh: 2})) r = 'events ' + JSON.stringify(ACEDET.events);
          else if (m.length !== 1 || m[0].indexOf(': unknown kind weird, using usb') < 0) r = 'messages ' + JSON.stringify(m);
          if (r !== true) { done(r); return; }
          ACEDET.load({events: {status: 'bogus', fresh: 1}}, function () {
            var m2 = ACEDET.messages.slice();
            ACEDET.messages.length = 0;
            if (!T.eq(ACEDET.events, {status: 'none', fresh: 0})) done('bad events kept ' + JSON.stringify(ACEDET.events));
            else if (!T.eq(m2, ['index: bad events status, using none'])) done('messages ' + JSON.stringify(m2));
            else done(true);
          });
        });""" % json.dumps(KIND_INDEX)}),
    ("presentTo the second person runs that person's script", r"""
        var E = ACEDET.engine, b = ACEDET.getCase('story2', 'b'), s = E.newGame('story2', b, [1, 0, 0], {ev: ['key'], flags: ['met']}), r, v;
        r = E.act(b, s, {a: 'next'});
        if (!r.ok) return 'next rejected';
        s = r.state;
        v = E.view(b, s);
        if (v.kind !== 'investigate' || v.loc !== 'lab' || v.people.length !== 2 || v.people[1].who !== 'judge') return 'view ' + JSON.stringify(v);
        if (!T.eq(v.people[1].topics, [{id: 'met', seen: false}]) || v.people[0].idle !== null || v.idle !== null) return 'people ' + JSON.stringify(v.people);
        r = E.act(b, s, {a: 'presentTo', who: 'judge', ev: 'key'});
        v = r.ok && E.view(b, r.state);
        if (!v || v.kind !== 'say' || v.t !== 'judge_key' || v.who !== 'judge') return 'judge key ' + JSON.stringify(v);
        r = E.act(b, s, {a: 'presentTo', who: 'student', ev: 'key'});
        v = r.ok && E.view(b, r.state);
        if (!v || v.t !== 'student_key' || v.who !== 'student') return 'student key ' + JSON.stringify(v);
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
    # Smoke checks on story episode 1 (package/app/packs/story/).
    ("ep1: validateCase null after finalize", r"""
        var c = ACEDET.getCase('story', 'ep1');
        if (!c) return 'story/ep1 not registered';
        var err = ACEDET.engine.validateCase(c, ACEDET.artLookup('story'));
        return err === null ? true : err;"""),
    ("ep1: available in en and it", r"""
        var langs = ACEDET.available('story', 'ep1').slice().sort();
        if (!T.eq(langs, ['en', 'it'])) return JSON.stringify(langs) + ' missing it: ' + JSON.stringify(ACEDET.missingText('story', 'it', ACEDET.getCase('story', 'ep1')));
        return true;"""),
    ("ep1: storyOf is opera/0", r"""
        var s = ACEDET.storyOf('story', 'ep1');
        return T.eq(s, {story: 'opera', index: 0}) ? true : JSON.stringify(s);"""),
    ("ep1: ACEDET.messages empty", r"""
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
            try:
                if isinstance(body, dict):  # asynchronous: the body calls done(result)
                    c.eval("window.__done = undefined; (function (done) { try {\n%s\n} catch (e) { done('exception: ' + e); } })"
                           "(function (r) { window.__done = r; }); true" % body["async"])
                    deadline = time.time() + 15
                    while c.eval("window.__done === undefined"):
                        if time.time() > deadline:
                            break
                        time.sleep(0.1)
                    r = c.eval("window.__done === undefined ? 'timeout' : window.__done")
                else:
                    expr = "(function () { try {\n%s\n} catch (e) { return 'exception: ' + e; } })()" % body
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
