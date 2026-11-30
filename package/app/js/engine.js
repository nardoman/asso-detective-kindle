/*
 * Ace Detective engine: case validation and the script interpreter.
 * Pure functions over JSON, no DOM. ES5 only.
 * Every act() works on a JSON copy of the state, so saves, retry and tests
 * never share objects with the caller.
 */
(function (root) {
  var A = root.ACEDET = root.ACEDET || {};
  var E = A.engine = {};
  var ID_RX = /^[a-z0-9_]+$/;
  var KEY_RX = /^[a-z0-9_.]+$/;
  var SEATS = { defense: 1, prosecution: 1, witness: 1, judge: 1, none: 1 };
  var SHOUTS = { ace: 1, protest: 1, notguilty: 1, guilty: 1 };
  var MODES = { say: 1, gain: 1, still: 1, investigate: 1, ce: 1, demand: 1, gameover: 1, end: 1 };
  var RETS = { inv: 1, ce: 1, demand: 1, gameover: 1 };
  /* Blocking mode -> the step type the pc must point at. */
  var MODE_STEP = { say: 'say', gain: 'get', still: 'still' };
  /* Step type -> extra keys it accepts (besides its own key and "if"). */
  var STEP_KEYS = {
    say: ['t', 'x', 'think'], show: ['x'], bg: [], get: [], set: [], unset: [],
    still: ['shout'], court: [], 'goto': [], investigate: [], move: [],
    ce: [], demand: [], end: []
  };
  var MAX_EV = 40, MAX_LOC = 20, MAX_STEPS = 3000, MIN_ST = 2, MAX_ST = 8;
  var GUARD = 500, CRED = 5, SCENE_W = 150, SCENE_H = 100, COND_DEPTH = 16;

  E.CRED = CRED;

  function own(o, k) { return o !== null && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k); }
  function isArray(x) { return Object.prototype.toString.call(x) === '[object Array]'; }
  function isObj(x) { return x !== null && typeof x === 'object' && !isArray(x); }
  function isInt(x) { return typeof x === 'number' && x === Math.floor(x) && isFinite(x); }
  function isId(x) { return typeof x === 'string' && ID_RX.test(x); }
  function isKey(x) { return typeof x === 'string' && KEY_RX.test(x); }
  function indexOf(a, x) {
    for (var i = 0; i < a.length; i++) if (a[i] === x) return i;
    return -1;
  }
  function copy(x) { return JSON.parse(JSON.stringify(x)); }
  function count(o) {
    var n = 0, k;
    for (k in o) if (own(o, k)) n++;
    return n;
  }
  function log(msg) {
    try { if (A.log) A.log(msg); else if (root.console && root.console.log) root.console.log('ACEDET: ' + msg); } catch (e) {}
  }

  /* The step's type key, or null when it has none or more than one. */
  function stepType(s) {
    var type = null, k;
    for (k in s) {
      if (!own(s, k) || k === 'if' || !own(STEP_KEYS, k)) continue;
      if (type !== null) return null;
      type = k;
    }
    return type;
  }

  function onlyKey(o) {
    var key = null, k;
    for (k in o) {
      if (!own(o, k)) continue;
      if (key !== null) return null;
      key = k;
    }
    return key;
  }

  function firstExpr(c, who) {
    var ch = own(c.chars, who) ? c.chars[who] : null;
    return ch && isArray(ch.x) && ch.x.length ? ch.x[0] : null;
  }
  function hasExpr(c, who, x) {
    var ch = own(c.chars, who) ? c.chars[who] : null;
    return !!ch && isArray(ch.x) && typeof x === 'string' && indexOf(ch.x, x) >= 0;
  }
  function seatOf(c, who) {
    var ch = own(c.chars, who) ? c.chars[who] : null;
    return ch && typeof ch.seat === 'string' ? ch.seat : 'none';
  }

  /* ---------- conditions ---------- */

  function test(cond, st) {
    var i, a;
    if (!isObj(cond)) return false;
    if (own(cond, 'flag')) return own(st.flags, cond.flag) && st.flags[cond.flag] === true;
    if (own(cond, 'has')) return indexOf(st.ev, cond.has) >= 0;
    if (own(cond, 'not')) return !test(cond.not, st);
    if (own(cond, 'all')) {
      a = cond.all;
      for (i = 0; i < a.length; i++) if (!test(a[i], st)) return false;
      return true;
    }
    if (own(cond, 'any')) {
      a = cond.any;
      for (i = 0; i < a.length; i++) if (test(a[i], st)) return true;
      return false;
    }
    return false;
  }
  E.test = function (cond, st) {
    try { return test(cond, st); } catch (e) { return false; }
  };

  function checkCond(cond, c, depth) {
    var k, i, err;
    if (depth > COND_DEPTH) return 'condition too deep';
    if (!isObj(cond)) return 'bad condition';
    k = onlyKey(cond);
    if (k === 'flag') return isId(cond.flag) ? null : 'bad flag in condition';
    if (k === 'has') return typeof cond.has === 'string' && own(c.evidence, cond.has) ? null : 'unknown evidence ' + cond.has + ' in condition';
    if (k === 'not') return checkCond(cond.not, c, depth + 1);
    if (k === 'all' || k === 'any') {
      if (!isArray(cond[k]) || !cond[k].length) return 'bad ' + k + ' condition';
      for (i = 0; i < cond[k].length; i++) {
        err = checkCond(cond[k][i], c, depth + 1);
        if (err) return err;
      }
      return null;
    }
    return 'bad condition';
  }

  /* ---------- case validation ---------- */

  function vCase(c, art) {
    var k, i, j, err, n, total = 0, ch, L, p, h, ids, ce, st, solves, d, x;
    function isScript(id) { return typeof id === 'string' && own(c.scripts, id); }
    function artErr(id) {
      if (!isId(id)) return 'bad art id ' + id;
      if (art && !art(id)) return 'unknown art ' + id;
      return null;
    }

    if (!isObj(c)) return 'case is not an object';
    if (!isId(c.id)) return 'bad case id';
    if (own(c, 'order') && !isInt(c.order)) return 'bad order';
    if (!isObj(c.chars)) return 'no chars';
    if (!isObj(c.evidence)) return 'no evidence';
    if (!isObj(c.locations)) return 'no locations';
    if (!isObj(c.ces)) return 'no ces';
    if (!isObj(c.demands)) return 'no demands';
    if (!isObj(c.scripts)) return 'no scripts';

    for (k in c.chars) {
      if (!own(c.chars, k)) continue;
      ch = c.chars[k];
      if (!isId(k) || !isObj(ch)) return 'bad char ' + k;
      if (own(ch, 'seat') && (typeof ch.seat !== 'string' || !own(SEATS, ch.seat))) return 'char ' + k + ': bad seat';
      if (own(ch, 'x')) {
        if (!isArray(ch.x)) return 'char ' + k + ': bad expressions';
        for (i = 0; i < ch.x.length; i++) {
          if (!isId(ch.x[i]) || indexOf(ch.x, ch.x[i]) !== i) return 'char ' + k + ': bad expression ' + ch.x[i];
          err = artErr('p_' + k + '_' + ch.x[i]);
          if (err) return 'char ' + k + ': ' + err;
        }
      }
      if (own(ch, 'seat') && ch.seat !== 'none') {
        err = artErr('court_' + ch.seat);
        if (err) return 'char ' + k + ': ' + err;
      }
    }

    n = 0;
    for (k in c.evidence) {
      if (!own(c.evidence, k)) continue;
      if (++n > MAX_EV) return 'more than ' + MAX_EV + ' evidence items';
      if (!isId(k) || !isObj(c.evidence[k])) return 'bad evidence ' + k;
      err = artErr(c.evidence[k].icon);
      if (err) return 'evidence ' + k + ': ' + err;
    }

    if (own(c, 'carry')) {
      err = vCarry(c);
      if (err) return err;
    }

    n = 0;
    for (k in c.locations) {
      if (!own(c.locations, k)) continue;
      if (++n > MAX_LOC) return 'more than ' + MAX_LOC + ' locations';
      L = c.locations[k];
      if (!isId(k) || !isObj(L)) return 'bad location ' + k;
      err = artErr(L.bg);
      if (err) return 'location ' + k + ': ' + err;
      if (own(L, 'enter') && !isScript(L.enter)) return 'location ' + k + ': unknown enter script ' + L.enter;
      if (own(L, 'idle') && !isKey(L.idle)) return 'location ' + k + ': bad idle';
      if (own(L, 'people')) {
        if (!isArray(L.people)) return 'location ' + k + ': bad people';
        ids = {};
        for (i = 0; i < L.people.length; i++) {
          p = L.people[i];
          if (!isObj(p) || typeof p.who !== 'string' || !own(c.chars, p.who) || own(ids, p.who)) return 'location ' + k + ': bad person ' + i;
          ids[p.who] = true;
          if (!hasExpr(c, p.who, p.x)) return 'location ' + k + ': person ' + p.who + ': bad expression ' + p.x;
          if (!isScript(p.presentDefault)) return 'location ' + k + ': person ' + p.who + ': unknown presentDefault ' + p.presentDefault;
          if (own(p, 'idle') && !isKey(p.idle)) return 'location ' + k + ': person ' + p.who + ': bad idle';
          if (own(p, 'present')) {
            if (!isObj(p.present)) return 'location ' + k + ': person ' + p.who + ': bad present';
            for (j in p.present) {
              if (!own(p.present, j)) continue;
              if (!own(c.evidence, j)) return 'location ' + k + ': person ' + p.who + ': unknown evidence ' + j;
              if (!isScript(p.present[j])) return 'location ' + k + ': person ' + p.who + ': unknown script ' + p.present[j];
            }
          }
          if (own(p, 'topics')) {
            if (!isArray(p.topics)) return 'location ' + k + ': person ' + p.who + ': bad topics';
            for (j = 0; j < p.topics.length; j++) {
              x = p.topics[j];
              if (!isObj(x) || !isId(x.id)) return 'location ' + k + ': bad topic ' + j;
              if (own(ids, 't:' + x.id)) return 'location ' + k + ': duplicate topic ' + x.id;
              ids['t:' + x.id] = true;
              if (!isScript(x.script)) return 'location ' + k + ': topic ' + x.id + ': unknown script ' + x.script;
              if (own(x, 'if')) {
                err = checkCond(x['if'], c, 0);
                if (err) return 'location ' + k + ': topic ' + x.id + ': ' + err;
              }
            }
          }
        }
      }
      if (own(L, 'hotspots')) {
        if (!isArray(L.hotspots)) return 'location ' + k + ': bad hotspots';
        ids = {};
        for (i = 0; i < L.hotspots.length; i++) {
          h = L.hotspots[i];
          if (!isObj(h) || !isId(h.id) || own(ids, h.id)) return 'location ' + k + ': bad hotspot ' + i;
          ids[h.id] = true;
          if (!isScript(h.script)) return 'location ' + k + ': hotspot ' + h.id + ': unknown script ' + h.script;
          if (own(h, 'spot') === own(h, 'rect')) return 'location ' + k + ': hotspot ' + h.id + ' needs spot or rect';
          if (own(h, 'spot')) {
            if (!isId(h.spot)) return 'location ' + k + ': hotspot ' + h.id + ': bad spot';
            if (art) {
              x = art(L.bg);
              if (!x || !isObj(x.spots) || !own(x.spots, h.spot)) return 'location ' + k + ': hotspot ' + h.id + ': unknown spot ' + h.spot;
            }
          } else {
            x = h.rect;
            if (!isArray(x) || x.length !== 4 || !isInt(x[0]) || !isInt(x[1]) || !isInt(x[2]) || !isInt(x[3]) ||
                x[0] < 0 || x[1] < 0 || x[2] < 8 || x[3] < 8 || x[0] + x[2] > SCENE_W || x[1] + x[3] > SCENE_H) {
              return 'location ' + k + ': hotspot ' + h.id + ': bad rect';
            }
          }
        }
      }
    }

    if (!isArray(c.moves)) return 'no moves';
    for (i = 0; i < c.moves.length; i++) {
      if (typeof c.moves[i] !== 'string' || !own(c.locations, c.moves[i]) || indexOf(c.moves, c.moves[i]) !== i) return 'bad move ' + c.moves[i];
    }

    if (own(c, 'exit')) {
      x = c.exit;
      if (!isObj(x)) return 'bad exit';
      err = checkCond(x['if'], c, 0);
      if (err) return 'exit: ' + err;
      if (!isKey(x.label)) return 'exit: bad label';
      if (!isScript(x.script)) return 'exit: unknown script ' + x.script;
      if (own(x, 'hint') && !isScript(x.hint)) return 'exit: unknown hint ' + x.hint;
    }

    for (k in c.ces) {
      if (!own(c.ces, k)) continue;
      ce = c.ces[k];
      if (!isId(k) || !isObj(ce)) return 'bad ce ' + k;
      if (!isKey(ce.title)) return 'ce ' + k + ': bad title';
      if (typeof ce.witness !== 'string' || !firstExpr(c, ce.witness)) return 'ce ' + k + ': bad witness ' + ce.witness;
      if (own(ce, 'loop') && !isScript(ce.loop)) return 'ce ' + k + ': unknown loop ' + ce.loop;
      if (own(ce, 'wrong') && !isScript(ce.wrong)) return 'ce ' + k + ': unknown wrong ' + ce.wrong;
      if (!isArray(ce.statements) || ce.statements.length < MIN_ST || ce.statements.length > MAX_ST) return 'ce ' + k + ' needs ' + MIN_ST + '-' + MAX_ST + ' statements';
      ids = {};
      solves = 0;
      for (i = 0; i < ce.statements.length; i++) {
        st = ce.statements[i];
        if (!isObj(st) || !isId(st.id) || own(ids, st.id)) return 'ce ' + k + ': bad statement ' + i;
        ids[st.id] = true;
        if (!isKey(st.t)) return 'ce ' + k + '.' + st.id + ': bad text key';
        if (own(st, 'x') && !hasExpr(c, ce.witness, st.x)) return 'ce ' + k + '.' + st.id + ': bad expression ' + st.x;
        if (own(st, 'press') && !isScript(st.press)) return 'ce ' + k + '.' + st.id + ': unknown press ' + st.press;
        if (own(st, 'if')) {
          if (i === 0) return 'ce ' + k + ': the first statement cannot be conditional';
          err = checkCond(st['if'], c, 0);
          if (err) return 'ce ' + k + '.' + st.id + ': ' + err;
        }
        if (own(st, 'solve')) {
          x = st.solve;
          if (!isObj(x) || typeof x.ev !== 'string' || !own(c.evidence, x.ev) || !isScript(x.script)) return 'ce ' + k + '.' + st.id + ': bad solve';
          solves++;
        }
        if (own(st, 'soft')) {
          if (!isArray(st.soft)) return 'ce ' + k + '.' + st.id + ': bad soft';
          for (j = 0; j < st.soft.length; j++) {
            x = st.soft[j];
            if (!isObj(x) || typeof x.ev !== 'string' || !own(c.evidence, x.ev) || !isScript(x.script)) return 'ce ' + k + '.' + st.id + ': bad soft ' + j;
          }
        }
      }
      if (!solves) return 'ce ' + k + ' has no solve';
    }

    for (k in c.demands) {
      if (!own(c.demands, k)) continue;
      d = c.demands[k];
      if (!isId(k) || !isObj(d)) return 'bad demand ' + k;
      if (!isKey(d.prompt)) return 'demand ' + k + ': bad prompt';
      if (!isArray(d.answer) || !d.answer.length) return 'demand ' + k + ': empty answer';
      for (i = 0; i < d.answer.length; i++) {
        if (typeof d.answer[i] !== 'string' || !own(c.evidence, d.answer[i])) return 'demand ' + k + ': unknown evidence ' + d.answer[i];
      }
      if (!isScript(d.script)) return 'demand ' + k + ': unknown script ' + d.script;
      if (own(d, 'wrong') && !isScript(d.wrong)) return 'demand ' + k + ': unknown wrong ' + d.wrong;
    }

    if (!isScript(c.start)) return 'unknown start script ' + c.start;
    if (!isScript(c.wrong)) return 'unknown wrong script ' + c.wrong;
    if (!isScript(c.gameover)) return 'unknown gameover script ' + c.gameover;

    for (k in c.scripts) {
      if (!own(c.scripts, k)) continue;
      if (!isId(k) || !isArray(c.scripts[k])) return 'bad script ' + k;
      for (i = 0; i < c.scripts[k].length; i++) {
        if (++total > MAX_STEPS) return 'more than ' + MAX_STEPS + ' steps';
        err = vStep(c.scripts[k][i], c, art, artErr);
        if (err) return 'script ' + k + ' step ' + i + ': ' + err;
      }
    }
    return null;
  }

  /* carry: {ev: [evidence ids of this case], flags: [flag ids]}, both optional. */
  function vCarry(c) {
    var cr = c.carry, k, i, a;
    if (!isObj(cr)) return 'bad carry';
    for (k in cr) {
      if (!own(cr, k)) continue;
      if (k !== 'ev' && k !== 'flags') return 'carry: unknown key ' + k;
      a = cr[k];
      if (!isArray(a)) return 'carry: bad ' + k;
      if (a.length > MAX_EV) return 'carry: more than ' + MAX_EV + ' ' + k;
      for (i = 0; i < a.length; i++) {
        if (!isId(a[i]) || indexOf(a, a[i]) !== i) return 'carry: bad ' + k + ' id ' + a[i];
        if (k === 'ev' && !own(c.evidence, a[i])) return 'carry: unknown evidence ' + a[i];
      }
    }
    return null;
  }

  function vStep(s, c, art, artErr) {
    var type, k, v, err;
    if (!isObj(s)) return 'not an object';
    type = stepType(s);
    if (type === null) return 'unknown step';
    for (k in s) {
      if (own(s, k) && k !== 'if' && k !== type && indexOf(STEP_KEYS[type], k) < 0) return 'unknown step key ' + k;
    }
    if (own(s, 'if')) {
      err = checkCond(s['if'], c, 0);
      if (err) return err;
    }
    v = s[type];
    switch (type) {
      case 'say':
        if (v !== null && (typeof v !== 'string' || !own(c.chars, v))) return 'unknown char ' + v;
        if (!isKey(s.t)) return 'bad text key';
        if (own(s, 'x') && (v === null || !hasExpr(c, v, s.x))) return 'bad expression ' + s.x;
        if (own(s, 'think') && typeof s.think !== 'boolean') return 'bad think';
        return null;
      case 'show':
        if (v === null) return own(s, 'x') ? 'bad expression' : null;
        if (typeof v !== 'string' || !firstExpr(c, v)) return 'char ' + v + ' has no portrait';
        if (own(s, 'x') && !hasExpr(c, v, s.x)) return 'bad expression ' + s.x;
        return null;
      case 'bg':
        return artErr(v);
      case 'get':
        return typeof v === 'string' && own(c.evidence, v) ? null : 'unknown evidence ' + v;
      case 'set':
      case 'unset':
        return isId(v) ? null : 'bad flag ' + v;
      case 'still':
        err = artErr(v);
        if (err) return err;
        return typeof s.shout === 'string' && own(SHOUTS, s.shout) ? null : 'bad shout ' + s.shout;
      case 'court':
        return typeof v === 'boolean' ? null : 'bad court value';
      case 'goto':
        return typeof v === 'string' && own(c.scripts, v) ? null : 'unknown script ' + v;
      case 'investigate':
      case 'move':
        return typeof v === 'string' && own(c.locations, v) ? null : 'unknown location ' + v;
      case 'ce':
        return typeof v === 'string' && own(c.ces, v) ? null : 'unknown ce ' + v;
      case 'demand':
        return typeof v === 'string' && own(c.demands, v) ? null : 'unknown demand ' + v;
      case 'end':
        return v === 'win' ? null : 'bad end';
    }
    return 'unknown step';
  }

  /* null when the case is valid, else the reason. art: a lookup function
     (id -> item with optional spots), or null to skip art and spot checks. */
  E.validateCase = function (c, art) {
    try { return vCase(c, typeof art === 'function' ? art : null); } catch (e) { return 'validation failed: ' + e; }
  };

  /* ---------- interpreter ---------- */

  function startScript(st, id, ret) {
    st.scr = id;
    st.pc = 0;
    st.ret = ret;
    st.sys = null;
  }

  /* Indexes of the statements currently shown in the CE. */
  function visible(c, st) {
    var ce = c.ces[st.ce.id], out = [], i, s;
    for (i = 0; i < ce.statements.length; i++) {
      s = ce.statements[i];
      if (!own(s, 'if') || test(s['if'], st)) out.push(i);
    }
    return out;
  }

  function fixCe(c, st) {
    var vis = visible(c, st);
    if (indexOf(vis, st.ce.i) < 0) st.ce.i = vis[0];
  }

  function checkpoint(st) {
    st.cp = null;
    st.cp = copy(st);
  }

  /* Enters investigation at st.loc. Returns true when the mode is reached,
     false when a one-time script (enter, exit hint) was started instead. */
  function enterInv(c, st) {
    var L = c.locations[st.loc], x = c.exit;
    st.ce = null;
    st.dem = null;
    st.still = null;
    st.sys = null;
    st.bg = L.bg;
    st.por = null;
    if (own(L, 'enter') && !own(st.seen, 'e:' + st.loc)) {
      st.seen['e:' + st.loc] = true;
      startScript(st, L.enter, 'inv');
      return false;
    }
    if (x && own(x, 'hint') && !own(st.seen, 'exit_hint') && test(x['if'], st)) {
      st.seen.exit_hint = true;
      startScript(st, x.hint, 'inv');
      return false;
    }
    st.mode = 'investigate';
    st.scr = null;
    st.pc = 0;
    st.ret = null;
    return true;
  }

  /* A script ran out of steps: return where it was entered from. */
  function finish(c, st, last) {
    var r = st.ret;
    st.scr = null;
    st.pc = 0;
    st.sys = null;
    st.still = null;
    if (r === 'gameover') { st.mode = 'gameover'; st.ret = null; return true; }
    if (r === 'ce' && st.ce) { st.mode = 'ce'; st.ret = null; fixCe(c, st); return true; }
    if (r === 'demand' && st.dem) { st.mode = 'demand'; st.ret = null; return true; }
    if (r === 'inv' && st.loc !== null) return enterInv(c, st);
    if (st.ce) { st.mode = 'ce'; st.ret = null; fixCe(c, st); return true; }
    if (st.dem) { st.mode = 'demand'; st.ret = null; return true; }
    if (st.loc !== null) return enterInv(c, st);
    log('script ' + last + ' ended with nowhere to return');
    st.mode = 'gameover';
    st.ret = null;
    return true;
  }

  /* Runs non-blocking steps until a blocking or mode step. false = loop guard. */
  function run(c, st) {
    var n = 0, last = st.scr, steps, s, type, v, x, seat;
    for (;;) {
      if (st.scr !== null) last = st.scr;
      if (++n > GUARD) { log('script loop in ' + last); return false; }
      steps = st.scr !== null && own(c.scripts, st.scr) ? c.scripts[st.scr] : null;
      if (!steps || st.pc >= steps.length) {
        if (finish(c, st, last)) return true;
        continue;
      }
      s = steps[st.pc];
      if (own(s, 'if') && !test(s['if'], st)) { st.pc++; continue; }
      type = stepType(s);
      v = s[type];
      switch (type) {
        case 'say':
          if (v !== null) {
            seat = seatOf(c, v);
            x = own(s, 'x') ? s.x : null;
            if (x === null && st.court && seat !== 'none' && (!st.por || st.por.c !== v)) x = firstExpr(c, v);
            if (x !== null) st.por = { c: v, x: x };
            if (st.court && seat !== 'none') st.bg = 'court_' + seat;
          }
          st.mode = 'say';
          return true;
        case 'show':
          st.por = v === null ? null : { c: v, x: own(s, 'x') ? s.x : firstExpr(c, v) };
          break;
        case 'bg':
          st.bg = v;
          break;
        case 'get':
          if (indexOf(st.ev, v) >= 0) break;
          st.ev.push(v);
          st.mode = 'gain';
          return true;
        case 'set':
          st.flags[v] = true;
          break;
        case 'unset':
          delete st.flags[v];
          break;
        case 'still':
          st.still = { art: v, shout: s.shout };
          st.mode = 'still';
          return true;
        case 'court':
          st.court = v;
          if (v) st.cred = CRED;
          break;
        case 'goto':
          startScript(st, v, st.ret);
          continue;
        case 'investigate':
        case 'move':
          st.loc = v;
          st.scr = null;
          st.ret = null;
          if (enterInv(c, st)) return true;
          continue;
        case 'ce':
          st.ce = { id: v, i: 0 };
          st.dem = null;
          st.mode = 'ce';
          st.scr = null;
          st.pc = 0;
          st.ret = null;
          fixCe(c, st);
          checkpoint(st);
          return true;
        case 'demand':
          st.dem = v;
          st.ce = null;
          st.mode = 'demand';
          st.scr = null;
          st.pc = 0;
          st.ret = null;
          checkpoint(st);
          return true;
        case 'end':
          st.mode = 'end';
          st.scr = null;
          st.pc = 0;
          st.ret = null;
          return true;
      }
      st.pc++;
    }
  }

  function findById(list, id) {
    if (!isArray(list)) return null;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function findPerson(L, who) {
    if (!isArray(L.people)) return null;
    for (var i = 0; i < L.people.length; i++) if (L.people[i].who === who) return L.people[i];
    return null;
  }
  function topicVisible(t, st) { return !own(t, 'if') || test(t['if'], st); }

  function newState(packId, c, pver) {
    return {
      v: 1, pack: packId, kase: c.id, pver: isArray(pver) ? pver.slice(0) : null,
      scr: null, pc: 0, ret: null, mode: 'say', loc: null, ev: [], flags: {}, seen: {},
      cred: CRED, court: false, por: null, bg: null, ce: null, dem: null, still: null,
      sys: null, cp: null
    };
  }

  /* The reason a carry record is unusable, or null. */
  function badCarry(cr) {
    var k, i, a;
    if (!isObj(cr)) return 'not an object';
    for (k in { ev: 1, flags: 1 }) {
      a = cr[k];
      if (!isArray(a)) return 'no ' + k + ' list';
      for (i = 0; i < a.length; i++) if (typeof a[i] !== 'string') return 'bad ' + k + ' item';
    }
    return null;
  }

  /* Copies into st the carried evidence and flags that the case lists. */
  function takeCarry(c, st, carryIn) {
    var cr = isObj(c.carry) ? c.carry : {}, want, i, id, err;
    if (carryIn === undefined || carryIn === null) return;
    err = badCarry(carryIn);
    if (err) { log('carry ignored: ' + err); return; }
    want = isArray(cr.ev) ? cr.ev : [];
    for (i = 0; i < carryIn.ev.length; i++) {
      id = carryIn.ev[i];
      if (indexOf(want, id) >= 0 && own(c.evidence, id) && indexOf(st.ev, id) < 0) st.ev.push(id);
    }
    want = isArray(cr.flags) ? cr.flags : [];
    for (i = 0; i < carryIn.flags.length; i++) {
      id = carryIn.flags[i];
      if (indexOf(want, id) >= 0) st.flags[id] = true;
    }
  }

  /* State after running the start script to its first blocking step, or
     null when the script loops. pver (optional) is the pack version;
     carryIn (optional) is the previous episode's E.carryOut record. */
  E.newGame = function (packId, c, pver, carryIn) {
    try {
      var st = newState(packId, c, pver);
      takeCarry(c, st, carryIn);
      startScript(st, c.start, 'inv');
      return run(c, st) ? st : null;
    } catch (e) {
      log('newGame failed: ' + e);
      return null;
    }
  };

  /* The carry record of a state: its evidence and its set flags (sorted). */
  E.carryOut = function (st) {
    var flags = [], k;
    for (k in st.flags) if (own(st.flags, k)) flags.push(k);
    flags.sort();
    return { ev: st.ev.slice(0), flags: flags };
  };

  /* Episode index (0-based) is playable: the first always; a later one when
     the previous is done and, if it needs a carry, the record is readable. */
  E.episodeUnlocked = function (index, prevStatus, prevCarry, needsCarry) {
    if (index === 0) return true;
    if (prevStatus !== 'done') return false;
    if (!needsCarry) return true;
    return isObj(prevCarry) && isArray(prevCarry.ev) && isArray(prevCarry.flags);
  };

  /* A wrong presentation: one credibility point, then the wrong script, or
     the gameover script when credibility reaches 0. */
  function wrong(c, st, script, ret) {
    st.cred = Math.max(0, st.cred - 1);
    if (st.cred === 0) startScript(st, c.gameover, 'gameover');
    else startScript(st, script, ret);
  }

  /* Applies the action to st in place. null on success, else 'rejected' or 'loop'. */
  function apply(c, st, a) {
    var R = 'rejected', m = st.mode, L = st.loc !== null ? c.locations[st.loc] : null, p, t, h, i, ce, stmt, vis, pos, d;
    function go() { return run(c, st) ? null : 'loop'; }
    switch (a.a) {
      case 'next':
        if (m !== 'say' && m !== 'gain' && m !== 'still') return R;
        st.still = null;
        if (st.scr !== null) st.pc++;
        return go();
      case 'examine':
        if (m !== 'investigate') return R;
        if (a.hot === null || a.hot === undefined) {
          startScript(st, null, 'inv');
          st.sys = 'nothingHere';
          st.mode = 'say';
          return null;
        }
        h = findById(L.hotspots, a.hot);
        if (!h) return R;
        st.seen['h:' + st.loc + '.' + h.id] = true;
        startScript(st, h.script, 'inv');
        return go();
      case 'talk':
        if (m !== 'investigate') return R;
        p = findPerson(L, a.who);
        t = p ? findById(p.topics, a.topic) : null;
        if (!t || !topicVisible(t, st)) return R;
        st.seen['t:' + st.loc + '.' + t.id] = true;
        startScript(st, t.script, 'inv');
        return go();
      case 'presentTo':
        if (m !== 'investigate') return R;
        p = findPerson(L, a.who);
        if (!p || indexOf(st.ev, a.ev) < 0) return R;
        startScript(st, own(p.present, a.ev) ? p.present[a.ev] : p.presentDefault, 'inv');
        return go();
      case 'move':
        if (m !== 'investigate' || indexOf(c.moves, a.to) < 0) return R;
        st.loc = a.to;
        return enterInv(c, st) ? null : go();
      case 'exit':
        if (m !== 'investigate' || !c.exit || !test(c.exit['if'], st)) return R;
        startScript(st, c.exit.script, 'inv');
        return go();
      case 'ce':
        if (m !== 'ce') return R;
        ce = c.ces[st.ce.id];
        vis = visible(c, st);
        pos = indexOf(vis, st.ce.i);
        if (pos < 0) { pos = 0; st.ce.i = vis[0]; }
        if (a.op === 'prev') {
          if (pos > 0) st.ce.i = vis[pos - 1];
          return null;
        }
        if (a.op === 'next') {
          if (pos < vis.length - 1) { st.ce.i = vis[pos + 1]; return null; }
          st.ce.i = vis[0];
          if (!own(ce, 'loop')) return null;
          startScript(st, ce.loop, 'ce');
          return go();
        }
        if (a.op === 'press') {
          stmt = ce.statements[st.ce.i];
          if (!own(stmt, 'press')) return R;
          startScript(st, stmt.press, 'ce');
          return go();
        }
        return R;
      case 'present':
        if ((m !== 'ce' && m !== 'demand') || typeof a.ev !== 'string' || indexOf(st.ev, a.ev) < 0) return R;
        if (m === 'demand') {
          d = c.demands[st.dem];
          if (indexOf(d.answer, a.ev) >= 0) startScript(st, d.script, 'demand');
          else wrong(c, st, own(d, 'wrong') ? d.wrong : c.wrong, 'demand');
          return go();
        }
        ce = c.ces[st.ce.id];
        stmt = ce.statements[st.ce.i];
        if (own(stmt, 'solve') && stmt.solve.ev === a.ev) {
          startScript(st, stmt.solve.script, 'ce');
          return go();
        }
        if (own(stmt, 'soft')) {
          for (i = 0; i < stmt.soft.length; i++) {
            if (stmt.soft[i].ev === a.ev) {
              startScript(st, stmt.soft[i].script, 'ce');
              return go();
            }
          }
        }
        wrong(c, st, own(ce, 'wrong') ? ce.wrong : c.wrong, 'ce');
        return go();
    }
    return R;
  }

  /* {ok, state[, error]}: on failure the state is the one passed in. */
  E.act = function (c, state, action) {
    var st, err;
    try {
      if (!isObj(action) || typeof action.a !== 'string') return { ok: false, state: state, error: 'rejected' };
      if (action.a === 'retry') {
        if (!isObj(state) || state.mode !== 'gameover' || !isObj(state.cp)) return { ok: false, state: state, error: 'rejected' };
        st = copy(state.cp);
        st.cp = copy(state.cp);
        st.cred = CRED;
        return { ok: true, state: st };
      }
      st = copy(state);
      err = apply(c, st, action);
      return err ? { ok: false, state: state, error: err } : { ok: true, state: st };
    } catch (e) {
      log('act ' + (isObj(action) ? action.a : action) + ' failed: ' + e);
      return { ok: false, state: state, error: 'rejected' };
    }
  };

  /* ---------- view ---------- */

  function curStep(c, st) {
    var steps = st.scr !== null && own(c.scripts, st.scr) ? c.scripts[st.scr] : null;
    return steps && st.pc < steps.length ? steps[st.pc] : null;
  }

  /* Everything the UI needs to draw the current state: ids and keys only. */
  E.view = function (c, st) {
    try {
      var v = { kind: st.mode, bg: st.bg, por: st.por ? { c: st.por.c, x: st.por.x } : null, court: st.court, cred: st.cred };
      var s = curStep(c, st), L, i, j, p, t, h, people, ce, vis, stmt;
      switch (st.mode) {
        case 'say':
          v.who = s ? s.say : null;
          v.x = s && own(s, 'x') ? s.x : null;
          v.t = s ? s.t : null;
          v.think = !!(s && s.think === true);
          v.sys = s ? null : st.sys;
          break;
        case 'gain':
          v.ev = s ? s.get : null;
          break;
        case 'still':
          v.art = st.still ? st.still.art : null;
          v.shout = st.still ? st.still.shout : null;
          break;
        case 'investigate':
          L = c.locations[st.loc];
          v.loc = st.loc;
          people = [];
          for (i = 0; i < (isArray(L.people) ? L.people.length : 0); i++) {
            p = L.people[i];
            t = [];
            for (j = 0; j < (isArray(p.topics) ? p.topics.length : 0); j++) {
              if (topicVisible(p.topics[j], st)) t.push({ id: p.topics[j].id, seen: own(st.seen, 't:' + st.loc + '.' + p.topics[j].id) });
            }
            people.push({ who: p.who, x: p.x, topics: t, idle: own(p, 'idle') ? p.idle : null });
          }
          v.people = people;
          v.idle = own(L, 'idle') ? L.idle : null;
          v.hotspots = [];
          for (i = 0; i < (isArray(L.hotspots) ? L.hotspots.length : 0); i++) {
            h = L.hotspots[i];
            p = { id: h.id, seen: own(st.seen, 'h:' + st.loc + '.' + h.id) };
            if (own(h, 'spot')) p.spot = h.spot;
            else p.rect = h.rect.slice(0);
            v.hotspots.push(p);
          }
          v.moves = c.moves.slice(0);
          v.exitAvailable = !!(c.exit && test(c.exit['if'], st));
          v.exitLabel = v.exitAvailable ? c.exit.label : null;
          break;
        case 'ce':
          ce = c.ces[st.ce.id];
          vis = visible(c, st);
          stmt = ce.statements[st.ce.i];
          v.id = st.ce.id;
          v.title = ce.title;
          v.i = indexOf(vis, st.ce.i);
          v.n = vis.length;
          v.stmt = stmt.id;
          v.t = stmt.t;
          v.x = own(stmt, 'x') ? stmt.x : firstExpr(c, ce.witness);
          v.witness = ce.witness;
          v.press = own(stmt, 'press');
          break;
        case 'demand':
          v.id = st.dem;
          v.prompt = c.demands[st.dem].prompt;
          break;
      }
      return v;
    } catch (e) {
      log('view failed: ' + e);
      return null;
    }
  };

  /* ---------- saved states ---------- */

  function vState(c, st, top) {
    var k, i, steps, s, type, ce;
    if (!isObj(st) || st.v !== 1) return 'bad state version';
    if (st.kase !== c.id) return 'state is for another case';
    if (typeof st.pack !== 'string') return 'bad pack';
    if (st.pver !== null && !isArray(st.pver)) return 'bad pver';
    if (typeof st.mode !== 'string' || !own(MODES, st.mode)) return 'bad mode';
    if (st.scr !== null && (typeof st.scr !== 'string' || !own(c.scripts, st.scr))) return 'unknown script ' + st.scr;
    if (!isInt(st.pc) || st.pc < 0) return 'bad pc';
    if (st.ret !== null && (typeof st.ret !== 'string' || !own(RETS, st.ret))) return 'bad ret';
    if (st.loc !== null && (typeof st.loc !== 'string' || !own(c.locations, st.loc))) return 'unknown location ' + st.loc;
    if (!isArray(st.ev)) return 'bad evidence list';
    for (i = 0; i < st.ev.length; i++) {
      if (typeof st.ev[i] !== 'string' || !own(c.evidence, st.ev[i]) || indexOf(st.ev, st.ev[i]) !== i) return 'bad evidence ' + st.ev[i];
    }
    if (!isObj(st.flags)) return 'bad flags';
    for (k in st.flags) if (own(st.flags, k) && (!isId(k) || st.flags[k] !== true)) return 'bad flag ' + k;
    if (!isObj(st.seen)) return 'bad seen';
    for (k in st.seen) if (own(st.seen, k) && st.seen[k] !== true) return 'bad seen ' + k;
    if (!isInt(st.cred) || st.cred < 0 || st.cred > CRED) return 'bad credibility';
    if (typeof st.court !== 'boolean') return 'bad court';
    if (st.por !== null && (!isObj(st.por) || !hasExpr(c, st.por.c, st.por.x))) return 'bad portrait';
    if (st.bg !== null && !isId(st.bg)) return 'bad background';
    if (st.sys !== null && !isKey(st.sys)) return 'bad sys';
    if (st.still !== null && (!isObj(st.still) || !isId(st.still.art) || !own(SHOUTS, st.still.shout))) return 'bad still';
    if (st.ce !== null) {
      if (!isObj(st.ce) || typeof st.ce.id !== 'string' || !own(c.ces, st.ce.id)) return 'unknown ce';
      ce = c.ces[st.ce.id];
      if (!isInt(st.ce.i) || st.ce.i < 0 || st.ce.i >= ce.statements.length) return 'bad statement index';
    }
    if (st.dem !== null && (typeof st.dem !== 'string' || !own(c.demands, st.dem))) return 'unknown demand';
    switch (st.mode) {
      case 'say':
      case 'gain':
      case 'still':
        if (st.scr === null) {
          if (st.mode !== 'say' || st.sys === null) return 'no script';
          break;
        }
        steps = c.scripts[st.scr];
        if (st.pc >= steps.length) return 'bad pc';
        s = steps[st.pc];
        type = stepType(s);
        if (type !== MODE_STEP[st.mode]) return 'pc is not at a ' + st.mode + ' step';
        if (st.mode === 'still' && st.still === null) return 'no still';
        break;
      case 'investigate':
        if (st.loc === null) return 'no location';
        break;
      case 'ce':
        if (st.ce === null) return 'no ce';
        s = c.ces[st.ce.id].statements[st.ce.i];
        if (own(s, 'if') && !test(s['if'], st)) return 'hidden statement';
        break;
      case 'demand':
        if (st.dem === null) return 'no demand';
        break;
    }
    if (top) {
      if (st.cp !== null) {
        k = vState(c, st.cp, false);
        if (k) return 'checkpoint: ' + k;
      }
    } else if (st.cp !== null && st.cp !== undefined) {
      return 'nested checkpoint';
    }
    return null;
  }

  /* null when the state fits the case (every id and index exists), else the reason. */
  E.validateState = function (c, st) {
    try { return vState(c, st, true); } catch (e) { return 'bad state: ' + e; }
  };
})(this);
