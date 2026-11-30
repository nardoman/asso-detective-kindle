/*
 * Ace Detective registry: languages, packs, pack texts and art manifests,
 * plus the sequential script loader driven by window.ACEDET_INDEX. ES5 only.
 * Invalid input is logged and skipped, never thrown.
 */
(function (root) {
  var D = root.ACEDET = root.ACEDET || {};
  var ID_RX = /^[a-z0-9_]+$/;
  var PACK_RX = /^[a-z0-9_-]+$/;
  var LANG_RX = /^[a-z]{2,3}(-[a-z0-9]+)?$/;
  var DIR_RX = /^([a-z0-9_-]+\/)*$/;
  var TEXT_MAPS = ['chars', 'locations', 'topics', 'ces', 'demands', 'labels', 'lines'];
  var MAX_LINE = 600, MAX_ART = 200, MAX_SCALE = 10;
  var MAX_STORIES = 10, MAX_EPISODES = 20, MAX_TITLE = 200, MAX_FRESH = 20;
  var KINDS = { builtin: 1, kpm: 1, event: 1, usb: 1 };
  var EVENT_STATUS = { none: 1, ok: 1, cached: 1, offline: 1, off: 1, timeout: 1, error: 1, notools: 1 };

  D.langs = {};
  D.langOrder = [];
  D.packs = {};
  D.packOrder = [];
  D.texts = {};
  /* Shared art manifest ({dir, scales, items}) and one per pack id. */
  D.art = null;
  D.packArt = {};
  D.messages = [];
  /* Result of launch.sh's events step, from the index. */
  D.events = { status: 'none', fresh: 0 };

  function own(o, k) { return o !== null && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k); }
  function indexOf(a, x) {
    for (var i = 0; i < a.length; i++) if (a[i] === x) return i;
    return -1;
  }
  function isArray(x) { return Object.prototype.toString.call(x) === '[object Array]'; }
  function isObj(x) { return x !== null && typeof x === 'object' && !isArray(x); }
  function isInt(x) { return typeof x === 'number' && x === Math.floor(x) && isFinite(x); }

  function log(msg) {
    D.messages.push(msg);
    try { if (root.console && root.console.log) root.console.log('ACEDET: ' + msg); } catch (e) {}
  }
  D.log = log;

  function strList(a) {
    if (!isArray(a)) return false;
    for (var i = 0; i < a.length; i++) if (typeof a[i] !== 'string') return false;
    return true;
  }

  /* ---------- languages ---------- */

  D.addLanguage = function (def) {
    try {
      if (!isObj(def) || typeof def.code !== 'string' || !LANG_RX.test(def.code)) { log('language rejected: bad code'); return false; }
      if (typeof def.name !== 'string' || !def.name) { log('language ' + def.code + ' rejected: no name'); return false; }
      if (!isObj(def.strings)) { log('language ' + def.code + ' rejected: no strings'); return false; }
      if (own(D.langs, def.code)) { log('language ' + def.code + ' already loaded, ignored'); return false; }
      var strings = {}, k;
      for (k in def.strings) {
        if (!own(def.strings, k)) continue;
        if (typeof def.strings[k] === 'string') strings[k] = def.strings[k];
        else log('language ' + def.code + ': string ' + k + ' dropped: not a string');
      }
      D.langs[def.code] = { code: def.code, name: def.name, strings: strings };
      D.langOrder.push(def.code);
      return true;
    } catch (e) {
      log('language rejected: ' + e);
      return false;
    }
  };

  /* Fills every language's missing keys with the English string. */
  function fallbackStrings() {
    var en = own(D.langs, 'en') ? D.langs.en.strings : null, i, k, L;
    if (!en) return;
    for (i = 0; i < D.langOrder.length; i++) {
      L = D.langs[D.langOrder[i]];
      if (L.code === 'en') continue;
      for (k in en) {
        if (own(en, k) && !own(L.strings, k)) {
          L.strings[k] = en[k];
          log('language ' + L.code + ': missing string ' + k + ', using en');
        }
      }
    }
  }

  /* ---------- packs ---------- */

  function validVersion(v) {
    if (!isArray(v) || v.length !== 3) return false;
    for (var i = 0; i < 3; i++) if (!isInt(v[i]) || v[i] < 0) return false;
    return true;
  }

  D.addPack = function (json) {
    try {
      if (!D.engine) { log('pack rejected: engine not loaded'); return false; }
      if (!isObj(json) || json.format !== 1) { log('pack rejected: bad format'); return false; }
      if (typeof json.id !== 'string' || !PACK_RX.test(json.id)) { log('pack rejected: bad id'); return false; }
      if (own(D.packs, json.id)) { log('pack ' + json.id + ' already registered, ignored'); return false; }
      if (!validVersion(json.version)) { log('pack ' + json.id + ' rejected: bad version'); return false; }
      var pack = { id: json.id, version: json.version.slice(0), cases: [], dir: null, kind: 'builtin', stories: [] };
      var seen = {}, q, err, c, cid;
      var cases = isArray(json.cases) ? json.cases : [];
      for (q = 0; q < cases.length; q++) {
        c = cases[q];
        cid = isObj(c) && typeof c.id === 'string' ? c.id : String(q);
        err = D.engine.validateCase(c, null);
        if (!err && own(seen, c.id)) err = 'duplicate case id';
        if (err) { log('pack ' + json.id + ': case ' + cid + ' skipped: ' + err); continue; }
        seen[c.id] = true;
        pack.cases.push(c);
      }
      if (own(json, 'stories')) pack.stories = readStories(json.id, json.stories);
      cutStories(pack);
      D.packs[json.id] = pack;
      D.packOrder.push(json.id);
      return true;
    } catch (e) {
      log('pack rejected: ' + e);
      return false;
    }
  };

  /* pack.js "stories": checked copies {id, order, episodes}. A case listed by
     an earlier story ends the later story's episode list there. */
  function readStories(pid, list) {
    var out = [], ids = {}, used = {}, i, j, s, tag, eps, e;
    if (!isArray(list)) { log('pack ' + pid + ': stories dropped: not a list'); return out; }
    if (list.length > MAX_STORIES) log('pack ' + pid + ': only the first ' + MAX_STORIES + ' stories kept');
    for (i = 0; i < list.length && i < MAX_STORIES; i++) {
      s = list[i];
      if (!isObj(s) || typeof s.id !== 'string' || !ID_RX.test(s.id)) { log('pack ' + pid + ': story ' + i + ' dropped: bad id'); continue; }
      tag = 'pack ' + pid + ': story ' + s.id;
      if (own(ids, s.id)) { log(tag + ' dropped: duplicate id'); continue; }
      if (own(s, 'order') && !isInt(s.order)) { log(tag + ' dropped: bad order'); continue; }
      if (!strList(s.episodes) || s.episodes.length < 1 || s.episodes.length > MAX_EPISODES) { log(tag + ' dropped: needs 1-' + MAX_EPISODES + ' episodes'); continue; }
      eps = [];
      for (j = 0; j < s.episodes.length; j++) {
        e = s.episodes[j];
        if (own(used, e)) { log(tag + ' cut at ' + e + ': already in story ' + used[e]); break; }
        if (indexOf(eps, e) >= 0) { log(tag + ' cut at ' + e + ': listed twice'); break; }
        eps.push(e);
      }
      for (j = 0; j < eps.length; j++) used[eps[j]] = s.id;
      ids[s.id] = true;
      out.push({ id: s.id, order: own(s, 'order') ? s.order : null, episodes: eps });
    }
    return out;
  }

  /* Ends each story at its first episode that is not a registered case and
     drops the stories left empty. */
  function cutStories(pack) {
    var keep = [], i, j, s, has = {};
    for (i = 0; i < pack.cases.length; i++) has[pack.cases[i].id] = true;
    for (i = 0; i < pack.stories.length; i++) {
      s = pack.stories[i];
      for (j = 0; j < s.episodes.length; j++) {
        if (!own(has, s.episodes[j])) {
          log('pack ' + pack.id + ': story ' + s.id + ' cut at ' + s.episodes[j]);
          s.episodes = s.episodes.slice(0, j);
          break;
        }
      }
      if (s.episodes.length) keep.push(s);
      else log('pack ' + pack.id + ': story ' + s.id + ' dropped: no episodes');
    }
    pack.stories = keep;
  }

  /* {story: story id, index: 0-based episode index} or null. */
  D.storyOf = function (packId, caseId) {
    var pack = own(D.packs, packId) ? D.packs[packId] : null, i, j;
    if (!pack) return null;
    for (i = 0; i < pack.stories.length; i++) {
      j = indexOf(pack.stories[i].episodes, caseId);
      if (j >= 0) return { story: pack.stories[i].id, index: j };
    }
    return null;
  };

  /* Language codes where the story has a title and its first episode is playable. */
  D.storyLangs = function (packId, storyId) {
    var pack = own(D.packs, packId) ? D.packs[packId] : null, out = [], s = null, i, t, av;
    if (!pack) return out;
    for (i = 0; i < pack.stories.length; i++) if (pack.stories[i].id === storyId) s = pack.stories[i];
    if (!s) return out;
    av = D.available(packId, s.episodes[0]);
    for (i = 0; i < av.length; i++) {
      t = D.text(packId, av[i]);
      if (t && own(t.stories, storyId)) out.push(av[i]);
    }
    return out;
  };

  D.getCase = function (packId, caseId) {
    var pack = own(D.packs, packId) ? D.packs[packId] : null, i;
    if (!pack) return null;
    for (i = 0; i < pack.cases.length; i++) if (pack.cases[i].id === caseId) return pack.cases[i];
    return null;
  };

  /* A clean copy of one case's text: string values only, long lines dropped. */
  function cleanCaseText(tag, src) {
    var out = { title: null, blurb: null, evidence: {} }, i, m, k, v;
    if (typeof src.title === 'string') out.title = src.title;
    else if (own(src, 'title')) log(tag + ': title dropped: not a string');
    if (typeof src.blurb === 'string') out.blurb = src.blurb;
    else if (own(src, 'blurb')) log(tag + ': blurb dropped: not a string');
    for (i = 0; i < TEXT_MAPS.length; i++) {
      m = TEXT_MAPS[i];
      out[m] = {};
      if (!own(src, m)) continue;
      if (!isObj(src[m])) { log(tag + ': ' + m + ' dropped: not an object'); continue; }
      for (k in src[m]) {
        if (!own(src[m], k)) continue;
        v = src[m][k];
        if (typeof v !== 'string') log(tag + ': ' + m + '.' + k + ' dropped: not a string');
        else if (m === 'lines' && v.length > MAX_LINE) log(tag + ': lines.' + k + ' dropped: longer than ' + MAX_LINE);
        else out[m][k] = v;
      }
    }
    if (own(src, 'evidence')) {
      if (!isObj(src.evidence)) log(tag + ': evidence dropped: not an object');
      else {
        for (k in src.evidence) {
          if (!own(src.evidence, k)) continue;
          v = src.evidence[k];
          if (isObj(v) && typeof v.name === 'string' && typeof v.desc === 'string') out.evidence[k] = { name: v.name, desc: v.desc };
          else log(tag + ': evidence.' + k + ' dropped: needs name and desc strings');
        }
      }
    }
    return out;
  }

  D.addPackText = function (json) {
    try {
      if (!isObj(json) || json.format !== 1) { log('pack text rejected: bad format'); return false; }
      if (typeof json.pack !== 'string' || !own(D.packs, json.pack)) { log('pack text rejected: unknown pack ' + json.pack); return false; }
      if (typeof json.lang !== 'string' || !LANG_RX.test(json.lang)) { log('pack text rejected: bad lang'); return false; }
      if (!isObj(json.cases)) { log('pack text ' + json.pack + '/' + json.lang + ' rejected: no cases'); return false; }
      if (!own(D.texts, json.pack)) D.texts[json.pack] = {};
      if (own(D.texts[json.pack], json.lang)) { log('pack text ' + json.pack + '/' + json.lang + ' already loaded, ignored'); return false; }
      var cases = {}, k, tag;
      for (k in json.cases) {
        if (!own(json.cases, k)) continue;
        tag = 'pack text ' + json.pack + '/' + json.lang + ': case ' + k;
        if (!isObj(json.cases[k])) { log(tag + ' dropped: not an object'); continue; }
        cases[k] = cleanCaseText(tag, json.cases[k]);
      }
      var stories = {}, s, v;
      tag = 'pack text ' + json.pack + '/' + json.lang + ': stories';
      if (own(json, 'stories') && !isObj(json.stories)) log(tag + ' dropped: not an object');
      else if (own(json, 'stories')) {
        for (k in json.stories) {
          if (!own(json.stories, k)) continue;
          v = json.stories[k];
          s = null;
          if (!isObj(v) || typeof v.title !== 'string' || !v.title) s = 'needs a title';
          else if (v.title.length > MAX_TITLE) s = 'title longer than ' + MAX_TITLE;
          else if (own(v, 'blurb') && typeof v.blurb !== 'string') s = 'blurb not a string';
          else if (own(v, 'blurb') && v.blurb.length > MAX_LINE) s = 'blurb longer than ' + MAX_LINE;
          if (s) { log(tag + '.' + k + ' dropped: ' + s); continue; }
          stories[k] = { title: v.title, blurb: typeof v.blurb === 'string' ? v.blurb : null };
        }
      }
      D.texts[json.pack][json.lang] = { name: typeof json.name === 'string' ? json.name : json.pack, cases: cases, stories: stories };
      return true;
    } catch (e) {
      log('pack text rejected: ' + e);
      return false;
    }
  };

  D.text = function (packId, lang) {
    return own(D.texts, packId) && own(D.texts[packId], lang) ? D.texts[packId][lang] : null;
  };

  /* Text keys a case needs, as "<map>.<key>" strings (plus "title" and
     "evidence.<id>"); the same strings missingText reports. */
  function neededKeys(c) {
    var need = {}, list = [], k, i, j, L, p, s, ce, steps;
    function add(key) { if (!own(need, key)) { need[key] = true; list.push(key); } }
    add('title');
    for (k in c.evidence) if (own(c.evidence, k)) add('evidence.' + k);
    for (k in c.locations) {
      if (!own(c.locations, k)) continue;
      add('locations.' + k);
      L = c.locations[k];
      if (own(L, 'idle')) add('lines.' + L.idle);
      for (i = 0; i < (isArray(L.people) ? L.people.length : 0); i++) {
        p = L.people[i];
        add('chars.' + p.who);
        if (own(p, 'idle')) add('lines.' + p.idle);
        for (j = 0; j < (isArray(p.topics) ? p.topics.length : 0); j++) add('topics.' + k + '.' + p.topics[j].id);
      }
    }
    for (k in c.ces) {
      if (!own(c.ces, k)) continue;
      ce = c.ces[k];
      add('ces.' + ce.title);
      add('chars.' + ce.witness);
      for (i = 0; i < ce.statements.length; i++) add('lines.' + ce.statements[i].t);
    }
    for (k in c.demands) if (own(c.demands, k)) add('demands.' + c.demands[k].prompt);
    if (isObj(c.exit)) add('labels.' + c.exit.label);
    for (k in c.scripts) {
      if (!own(c.scripts, k)) continue;
      steps = c.scripts[k];
      for (i = 0; i < steps.length; i++) {
        s = steps[i];
        if (!own(s, 'say')) continue;
        if (s.say !== null) add('chars.' + s.say);
        add('lines.' + s.t);
      }
    }
    return list;
  }

  /* Missing text keys of a case in a language (empty when covered). */
  D.missingText = function (packId, lang, c) {
    var text = D.text(packId, lang), ct, keys, miss = [], i, key, dot, m, rest;
    if (!text || !isObj(c) || !own(text.cases, c.id)) return ['case'];
    ct = text.cases[c.id];
    keys = neededKeys(c);
    for (i = 0; i < keys.length; i++) {
      key = keys[i];
      if (key === 'title') {
        if (typeof ct.title !== 'string' || !ct.title) miss.push(key);
        continue;
      }
      dot = key.indexOf('.');
      m = key.substring(0, dot);
      rest = key.substring(dot + 1);
      if (!own(ct[m], rest)) miss.push(key);
    }
    return miss;
  };

  /* Language codes (in load order) the case is playable in. */
  D.available = function (packId, caseId) {
    var out = [], c = D.getCase(packId, caseId), i;
    if (!c) return out;
    for (i = 0; i < D.langOrder.length; i++) {
      if (D.missingText(packId, D.langOrder[i], c).length === 0) out.push(D.langOrder[i]);
    }
    return out;
  };

  /* ---------- art ---------- */

  function checkArtItem(v) {
    var k, r;
    if (!isObj(v)) return 'not an object';
    if (!isInt(v.w) || !isInt(v.h) || v.w < 1 || v.h < 1 || v.w > MAX_ART || v.h > MAX_ART) return 'bad size';
    if (own(v, 'spots')) {
      if (!isObj(v.spots)) return 'bad spots';
      for (k in v.spots) {
        if (!own(v.spots, k)) continue;
        r = v.spots[k];
        if (!ID_RX.test(k) || !isArray(r) || r.length !== 4 || !isInt(r[0]) || !isInt(r[1]) || !isInt(r[2]) || !isInt(r[3]) ||
            r[0] < 0 || r[1] < 0 || r[2] < 1 || r[3] < 1 || r[0] + r[2] > v.w || r[1] + r[3] > v.h) return 'bad spot ' + k;
      }
    }
    return null;
  }

  /* Registers an art manifest: shared when it has no "pack", else for that
     (already registered) pack, with dir relative to the pack folder. */
  D.addArt = function (json) {
    try {
      var pid = null, tag = 'art', i, k, err, items = {}, v, spots, s;
      if (!isObj(json)) { log('art rejected: not an object'); return false; }
      if (own(json, 'pack')) {
        pid = json.pack;
        if (typeof pid !== 'string' || !own(D.packs, pid)) { log('art rejected: unknown pack ' + pid); return false; }
        tag = 'art ' + pid;
      }
      if (typeof json.dir !== 'string' || !DIR_RX.test(json.dir)) { log(tag + ' rejected: bad dir'); return false; }
      if (!isArray(json.scales) || !json.scales.length) { log(tag + ' rejected: no scales'); return false; }
      for (i = 0; i < json.scales.length; i++) {
        if (!isInt(json.scales[i]) || json.scales[i] < 1 || json.scales[i] > MAX_SCALE) { log(tag + ' rejected: bad scale ' + json.scales[i]); return false; }
      }
      if (!isObj(json.items)) { log(tag + ' rejected: no items'); return false; }
      if (pid === null ? D.art !== null : own(D.packArt, pid)) { log(tag + ' already loaded, ignored'); return false; }
      for (k in json.items) {
        if (!own(json.items, k)) continue;
        v = json.items[k];
        err = ID_RX.test(k) ? checkArtItem(v) : 'bad name';
        if (err) { log(tag + ': item ' + k + ' skipped: ' + err); continue; }
        spots = null;
        if (own(v, 'spots')) {
          spots = {};
          for (s in v.spots) if (own(v.spots, s)) spots[s] = v.spots[s].slice(0);
        }
        items[k] = { w: v.w, h: v.h, spots: spots };
      }
      var entry = { dir: pid === null ? json.dir : (D.packs[pid].dir || '') + json.dir, scales: json.scales.slice(0), items: items };
      if (pid === null) D.art = entry;
      else {
        if (D.art && D.art.scales.join(',') !== entry.scales.join(',')) log(tag + ': scales differ from the shared art');
        D.packArt[pid] = entry;
      }
      return true;
    } catch (e) {
      log('art rejected: ' + e);
      return false;
    }
  };

  function artItem(entry, id) {
    if (!entry || !own(entry.items, id)) return null;
    var it = entry.items[id];
    return { w: it.w, h: it.h, spots: it.spots, dir: entry.dir, scales: entry.scales };
  }

  /* id -> {w, h, spots, dir, scales} or null: the pack's art first, then the shared art.
     Files are dir + id + '@' + scale + '.png'. */
  D.artLookup = function (packId) {
    return function (id) {
      if (typeof id !== 'string') return null;
      return artItem(own(D.packArt, packId) ? D.packArt[packId] : null, id) || artItem(D.art, id);
    };
  };

  /* After the last file: string fallbacks, then every case re-validated with
     its art (pack.js loads before art.js, so addPack could not check it). */
  D.finalize = function () {
    var i, q, pack, err, keep;
    try {
      fallbackStrings();
      for (i = 0; i < D.packOrder.length; i++) {
        pack = D.packs[D.packOrder[i]];
        keep = [];
        for (q = 0; q < pack.cases.length; q++) {
          err = D.engine.validateCase(pack.cases[q], D.artLookup(pack.id));
          if (err) log('pack ' + pack.id + ': case ' + pack.cases[q].id + ' skipped: ' + err);
          else keep.push(pack.cases[q]);
        }
        pack.cases = keep;
        cutStories(pack);
      }
    } catch (e) {
      log('finalize failed: ' + e);
    }
  };

  /* ---------- loader ---------- */

  function loadScript(src, cb) {
    var head = document.getElementsByTagName('head')[0] || document.documentElement;
    var s = document.createElement('script'), fired = false, timer = null;
    function fin(ok) {
      if (fired) return;
      fired = true;
      if (timer) clearTimeout(timer);
      s.onload = null;
      s.onerror = null;
      if (!ok) log('could not load ' + src);
      cb(ok);
    }
    s.onload = function () { fin(true); };
    s.onerror = function () { fin(false); };
    timer = setTimeout(function () { fin(false); }, 3000);
    s.type = 'text/javascript';
    s.charset = 'utf-8';
    s.src = src;
    head.appendChild(s);
  }

  /* Loads index.langs, then index.art, then each pack dir (pack.js first,
     then its art.js and text files; those are skipped when pack.js
     registered nothing), then finalize(), then done(). */
  D.load = function (index, done) {
    var steps = [], i, j;
    index = isObj(index) ? index : {};
    var langs = isArray(index.langs) ? index.langs : [];
    var art = isArray(index.art) ? index.art : [];
    var packs = isArray(index.packs) ? index.packs : [];
    var ev = index.events;
    if (isObj(ev) && typeof ev.status === 'string' && own(EVENT_STATUS, ev.status) &&
        isInt(ev.fresh) && ev.fresh >= 0 && ev.fresh <= MAX_FRESH) D.events = { status: ev.status, fresh: ev.fresh };
    else {
      if (own(index, 'events')) log('index: bad events status, using none');
      D.events = { status: 'none', fresh: 0 };
    }
    for (i = 0; i < langs.length; i++) if (typeof langs[i] === 'string') steps.push({ src: langs[i], group: -1 });
    for (i = 0; i < art.length; i++) if (typeof art[i] === 'string') steps.push({ src: art[i], group: -1 });
    for (i = 0; i < packs.length; i++) {
      var p = packs[i];
      if (!isObj(p) || typeof p.dir !== 'string' || !strList(p.files)) continue;
      var hasPack = false;
      for (j = 0; j < p.files.length; j++) if (p.files[j] === 'pack.js') hasPack = true;
      if (!hasPack) { log('pack dir ' + p.dir + ' has no pack.js, skipped'); continue; }
      var kind = 'builtin';
      if (own(p, 'kind')) {
        if (typeof p.kind === 'string' && own(KINDS, p.kind)) kind = p.kind;
        else { kind = 'usb'; log('pack dir ' + p.dir + ': unknown kind ' + p.kind + ', using usb'); }
      }
      steps.push({ src: p.dir + 'pack.js', group: i, first: true, dir: p.dir, kind: kind });
      for (j = 0; j < p.files.length; j++) if (p.files[j] !== 'pack.js') steps.push({ src: p.dir + p.files[j], group: i });
    }
    var groupOk = {}, pos = 0;
    function next() {
      while (pos < steps.length && steps[pos].group >= 0 && !steps[pos].first && !groupOk[steps[pos].group]) pos++;
      if (pos >= steps.length) {
        D.finalize();
        try { if (done) done(); } catch (e) { log('load callback failed: ' + e); }
        return;
      }
      var st = steps[pos++], before = D.packOrder.length;
      loadScript(st.src, function () {
        if (st.first) {
          groupOk[st.group] = D.packOrder.length > before;
          if (groupOk[st.group]) {
            D.packs[D.packOrder[D.packOrder.length - 1]].dir = st.dir;
            D.packs[D.packOrder[D.packOrder.length - 1]].kind = st.kind;
          }
        }
        setTimeout(next, 0);
      });
    }
    next();
  };
})(this);
