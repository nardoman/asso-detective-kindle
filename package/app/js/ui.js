/*
 * Ace Detective UI: title, language and game screens. ES5 only (Kindle
 * Mesquite, WebKit 533): DOM through getElementById/innerHTML, one click
 * handler with data-act delegation, no scrolling (long text and lists are
 * paginated). Every visible word comes from the language strings or the
 * pack text. Art is drawn at an integer scale with CSS size = natural/dpr,
 * so every art pixel maps to a whole block of device pixels.
 */
(function (root) {
  var A = root.ACEDET = root.ACEDET || {};
  var doc = root.document;
  var VERSION = '1.0.0';   /* shown on the title screen; build.py checks it against manifest.json */
  A.version = VERSION;
  var PFX = 'acedet.v1.';
  var BLACK_MS = 150;      /* black frame before and after a still */
  var SCENE_W = 150, SCENE_H = 100, STILL_W = 150, STILL_H = 200, CRED_MAX = 5;
  var BOX_LINES = 3;       /* text lines the dialogue box holds at least */
  /* A larger scene scale is allowed when at least 2/3 of the art width stays
     visible (CROP_MIN_VISIBLE, tested as 3 * dW >= 2 * SCENE_W * s) and the text
     box covers at most OVERLAP_MAX of the scene height; when the button bar
     wraps, the box may cover up to OVERLAP_CAP before the scene top is cut. */
  var OVERLAP_MAX = 0.15, OVERLAP_CAP = 0.30;
  var HOT_PAD = 2;         /* art pixels added around a hotspot's tap area */
  var COVER_CROP = 0.25;   /* share of the title art height the title screen may cut */
  var lang = null;         /* current language code */
  var S = {};              /* current strings */
  var L = null;            /* current layout */
  var screen = null;       /* name of the current screen */
  var back = null;         /* re-renders the screen before the language screen */
  var cur = null;          /* {pid, cid, c, st, T}: the case being played */
  var ui = null;           /* view-local state: sub screen, list page, examine mode */
  var notice = null;       /* string key of a one-time system block (savedLost) */
  var sayPages = null;     /* {key, pages, i}: pages of the current text block */
  var stillKey = null;     /* the still whose black frame has been shown */
  var titleSel = null;     /* {pid, cid, armed}: the case row showing Continue / New game */
  var menu = null;         /* null | 'story' | 'cases' | 'events': the open title menu */
  var focus = { loc: null, who: null };  /* the focused person at a location (not reset by resetUi) */
  var carryLogged = {};    /* unreadable carry records already logged since the last title render */
  var EVENT_TEXT = {
    ok: 'eventsOk', cached: 'eventsCached', offline: 'eventsOffline', off: 'eventsOff',
    timeout: 'eventsTimeout', error: 'eventsError', notools: 'eventsNoTools'
  };
  var busy = false;        /* true during a black frame: taps are ignored */
  var smallLogged = false;

  function own(o, k) { return o !== null && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k); }
  function isArray(x) { return Object.prototype.toString.call(x) === '[object Array]'; }
  function isObj(x) { return x !== null && typeof x === 'object' && !isArray(x); }
  function $(id) { return doc.getElementById(id); }
  function log(m) { if (A.log) A.log(m); }

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function fmt(s, map) {
    return String(s).replace(/\{(\w+)\}/g, function (m, k) { return own(map, k) ? String(map[k]) : m; });
  }

  function indexOf(a, x) {
    for (var i = 0; i < a.length; i++) if (a[i] === x) return i;
    return -1;
  }

  /* ---------- storage (localStorage, every access guarded) ---------- */

  function getItem(k) {
    try { return root.localStorage ? root.localStorage.getItem(PFX + k) : null; } catch (e) { return null; }
  }
  function setItem(k, v) {
    try { if (root.localStorage) root.localStorage.setItem(PFX + k, v); } catch (e) { log('storage write failed: ' + e); }
  }
  function removeItem(k) {
    try { if (root.localStorage) root.localStorage.removeItem(PFX + k); } catch (e) { log('storage write failed: ' + e); }
  }
  function getJson(k) {
    var v = getItem(k);
    if (v === null || v === undefined) return null;
    try { return JSON.parse(v); } catch (e) { return null; }
  }
  function setJson(k, o) { setItem(k, JSON.stringify(o)); }

  /* ---------- language ---------- */

  function pickLang() {
    var st = getItem('lang'), nl = '';
    if (st && own(A.langs, st)) return st;
    try { nl = String((root.navigator && (root.navigator.language || root.navigator.userLanguage)) || ''); } catch (e) {}
    nl = nl.toLowerCase().split('-')[0].split('_')[0];
    if (nl && own(A.langs, nl)) return nl;
    if (own(A.langs, 'en')) return 'en';
    return A.langOrder.length ? A.langOrder[0] : null;
  }

  function setLang(code) {
    lang = code;
    S = code && own(A.langs, code) ? A.langs[code].strings : {};
    try { doc.documentElement.setAttribute('lang', code || ''); } catch (e) {}
  }

  /* The chromebar title; every configureChrome call is guarded. */
  function chrome() {
    try {
      if (root.kindle && root.kindle.messaging) {
        root.kindle.messaging.sendMessage('com.lab126.chromebar', 'configureChrome', {
          appId: 'com.nardoman.acedetective',
          topNavBar: {
            template: 'title',
            title: S.appTitle || 'Ace Detective',
            buttons: [
              { id: 'KPP_MORE', state: 'enabled', handling: 'system' },
              { id: 'KPP_CLOSE', state: 'enabled', handling: 'system' }
            ]
          }
        });
      }
    } catch (e) {}
  }

  /* ---------- layout ---------- */

  function artScales() {
    var s = A.art && isArray(A.art.scales) && A.art.scales.length ? A.art.scales.slice(0) : [2, 3, 4, 5, 6, 7, 8, 9, 10];
    s.sort(function (a, b) { return a - b; });
    return s;
  }

  function largest(scales, ok) {
    var best = null, i;
    for (i = 0; i < scales.length; i++) if (ok(scales[i])) best = scales[i];
    return best;
  }

  function layout() {
    var W = root.innerWidth || doc.documentElement.clientWidth;
    var H = root.innerHeight || doc.documentElement.clientHeight;
    var dpr = Math.round(root.devicePixelRatio || 1), sc = artScales(), s, ss, ts, k = 1, B, m;
    if (!(dpr >= 1)) dpr = 1;
    if (dpr > 3) dpr = 3;
    var dW = W * dpr, dH = H * dpr, rowH, box, room, s0, crop, fit;
    B = Math.round(Math.min(W, H) / 24);
    if (B < 14) B = 14;
    if (B > 56) B = 56;
    m = Math.round(B * 0.6);
    rowH = Math.round(B * 2.2);
    /* the text box holds a name plate and BOX_LINES lines (line-height 1.3,
       rounded up so the last line is never cut), its padding and border */
    box = Math.round(B * 1.5) + Math.ceil(B * 1.3 * BOX_LINES) + 2 * Math.round(B * 0.4) + 6 + 2 * Math.round(m / 2);
    /* room for the scene under the top bar, above one button row and the box */
    room = dH - (2 * rowH + box) * dpr;
    s0 = largest(sc, function (x) { return SCENE_W * x <= dW && SCENE_H * x <= room; });
    if (s0 === null) {
      s0 = sc[0];
      k = Math.max(0.1, Math.min(dW / (SCENE_W * s0), room / (SCENE_H * s0)));
      if (!smallLogged) { smallLogged = true; log('screen ' + W + 'x' + H + ' too small for scale ' + s0 + ': art is shrunk'); }
    }
    /* a larger scale crops the sides (at least 2/3 stays visible) and lets the
       text box cover at most OVERLAP_MAX of the scene's bottom */
    s = k < 1 ? s0 : largest(sc, function (x) {
      return x >= s0 && 3 * dW >= 2 * SCENE_W * x && SCENE_H * x * (1 - OVERLAP_MAX) <= room;
    });
    ss = largest(sc, function (x) { return STILL_W * x <= dW && STILL_H * x <= dH; }) || sc[0];
    ts = largest(sc, function (x) { return STILL_W * x <= dW && STILL_H * x <= 0.5 * dH; }) || sc[0];
    fit = sceneGeo(s0, k, W, dpr);
    crop = sceneGeo(s, k, W, dpr);
    return {
      W: W, H: H, dpr: dpr, s: s, ss: ss, ts: ts, k: k, icon: Math.max(2, s - 2), B: B, m: m,
      inner: W - 2 * m, rowH: rowH, box: box, fit: fit, crop: crop, sw: crop.sw, sh: crop.sh
    };
  }

  /* Scene geometry at scale s: full art width fw, shown width sw (at most the
     screen), height sh, and ox, the art pixels cut on the left (device-aligned). */
  function sceneGeo(s, k, W, dpr) {
    var fw = SCENE_W * s * k / dpr, sw = Math.min(fw, W);
    return { s: s, fw: fw, sw: sw, sh: SCENE_H * s * k / dpr, ox: Math.floor((fw - sw) / 2 * dpr) / dpr };
  }

  function show(html) {
    var app = $('app'), imgs, i;
    app.style.fontSize = L.B + 'px';
    app.style.width = L.W + 'px';
    app.innerHTML = html;
    imgs = app.getElementsByTagName('img');
    for (i = 0; i < imgs.length; i++) imgs[i].onerror = artMissing;
  }

  /* img.onerror: a mid-grey box of the same size takes the image's place. */
  function artMissing() {
    var img = this, d;
    try {
      img.onerror = null;
      log('art missing ' + img.getAttribute('src'));
      d = doc.createElement('div');
      d.className = 'miss';
      d.style.cssText = img.style.cssText;
      if (img.className.indexOf('por') < 0 && img.parentNode && img.parentNode.className === 'scene') d.style.position = 'absolute';
      if (img.parentNode) img.parentNode.replaceChild(d, img);
    } catch (e) {}
  }

  function measurer(font) {
    var ms = $('measure');
    ms.style.fontSize = (font || L.B) + 'px';
    return ms;
  }

  /* Heights of HTML items rendered at the given width (each wrapped in div.mi). */
  function measureHeights(items, width, font) {
    var ms = measurer(font), h = [], out = [], i;
    ms.style.width = width + 'px';
    for (i = 0; i < items.length; i++) h.push('<div class="mi">' + items[i] + '</div>');
    ms.innerHTML = h.join('');
    for (i = 0; i < items.length; i++) out.push(ms.childNodes[i].offsetHeight);
    ms.innerHTML = '';
    return out;
  }

  /* Widths of plain texts rendered with the given inline style. */
  function measureWidths(texts, style, font) {
    var ms = measurer(font), h = [], out = [], i, kids;
    ms.style.width = '10000px';
    for (i = 0; i < texts.length; i++) h.push('<div><span style="white-space:nowrap;' + style + '">' + esc(texts[i]) + '</span></div>');
    ms.innerHTML = h.join('');
    kids = ms.getElementsByTagName('span');
    for (i = 0; i < kids.length; i++) out.push(kids[i].offsetWidth);
    ms.innerHTML = '';
    return out;
  }

  function paginate(heights, avail) {
    var pages = [], pg = [], used = 0, i;
    for (i = 0; i < heights.length; i++) {
      if (pg.length && used + heights[i] > avail) { pages.push(pg); pg = []; used = 0; }
      pg.push(i);
      used += heights[i];
    }
    if (pg.length || !pages.length) pages.push(pg);
    return pages;
  }

  /* The largest font size (down to 60% of B) at which html fits the box. */
  function fitFont(html, width, avail) {
    var f = L.B, min = Math.round(L.B * 0.6);
    while (f > min && measureHeights([html], width, f)[0] > avail) f = Math.max(min, Math.round(f * 0.9));
    return f;
  }

  /* ---------- text markup: *bold*, \n line break, the rest escaped ---------- */

  function words(s) {
    var out = [], bold = false, word = '', part = '', i, ch;
    function flush() {
      if (part) { word += bold ? '<b>' + esc(part) + '</b>' : esc(part); part = ''; }
    }
    function push() {
      flush();
      if (word) { out.push({ h: word, br: false }); word = ''; }
    }
    s = String(s === null || s === undefined ? '' : s);
    for (i = 0; i < s.length; i++) {
      ch = s.charAt(i);
      if (ch === '*') { flush(); bold = !bold; }
      else if (ch === ' ') push();
      else if (ch === '\n') { push(); out.push({ h: '', br: true }); }
      else part += ch;
    }
    push();
    return out;
  }

  function wordsHtml(tk, a, b) {
    var h = '', prev = false, i;
    for (i = a; i < b; i++) {
      if (tk[i].br) { h += '<br>'; prev = false; continue; }
      h += (prev ? ' ' : '') + tk[i].h;
      prev = true;
    }
    return h;
  }

  function markup(s) {
    var tk = words(s);
    return wordsHtml(tk, 0, tk.length);
  }

  /* Splits a block into pages of whole words that fit width x avail. */
  function textPages(tk, cls, width, avail) {
    var pages = [], a = 0, n = tk.length, lo, hi, mid;
    function fits(x, y) {
      return measureHeights(['<div class="' + cls + '">' + wordsHtml(tk, x, y) + '</div>'], width)[0] <= avail;
    }
    while (a < n) {
      while (a < n && tk[a].br) a++;
      if (a >= n) break;
      if (fits(a, n)) { pages.push([a, n]); break; }
      lo = a + 1;
      hi = n;
      while (lo < hi) {
        mid = Math.ceil((lo + hi) / 2);
        if (fits(a, mid)) lo = mid;
        else hi = mid - 1;
      }
      pages.push([a, lo]);
      a = lo;
    }
    if (!pages.length) pages.push([0, 0]);
    return pages;
  }

  /* ---------- art ---------- */

  function nearScale(scales, want) {
    var best = null, i;
    for (i = 0; i < scales.length; i++) if (scales[i] <= want && (best === null || scales[i] > best)) best = scales[i];
    if (best === null) for (i = 0; i < scales.length; i++) if (best === null || scales[i] < best) best = scales[i];
    return best;
  }

  /* {src, w, h} in CSS px for an art id at (about) the wanted scale, or null. */
  function art(id, want, k) {
    var it = id ? A.artLookup(cur ? cur.pid : '')(id) : null, sc;
    if (!it) {
      if (id) log('art missing ' + id);
      return null;
    }
    sc = nearScale(it.scales, want);
    k = k || 1;
    return { src: it.dir + id + '@' + sc + '.png', w: it.w * sc * k / L.dpr, h: it.h * sc * k / L.dpr, item: it, sc: sc };
  }

  function img(a, cls, x, y, attrs) {
    if (!a) return '';
    var pos = x === null ? '' : 'left:' + x + 'px;top:' + y + 'px;';
    return '<img src="' + esc(a.src) + '"' + (cls ? ' class="' + cls + '"' : '') + ' style="' + pos + 'width:' + a.w + 'px;height:' + a.h + 'px"' + (attrs || '') + '>';
  }

  function sceneGeoFor(hots) { return hots ? L.fit : L.crop; }

  /* The scene: background, an optional portrait (bottom centre) and, in
     examine mode, invisible tap areas over a full-size tap catcher. Examine
     mode uses the uncropped scale, so that every hotspot is on screen. vh is
     the shown height (the top is cut when it is less than the full height);
     top, when given, places the scene absolutely (inside a stage). */
  function scene(bg, por, hots, vh, top) {
    var g = sceneGeoFor(hots), sh = vh === undefined || vh === null ? g.sh : Math.min(vh, g.sh), oy = g.sh - sh;
    var h = '<div class="scene" id="scene" style="width:' + g.sw + 'px;height:' + sh + 'px;margin-left:' + Math.floor((L.W - g.sw) / 2) + 'px' +
      (top === undefined ? '' : ';top:' + top + 'px') + '">';
    var b = bg ? art(bg, g.s, L.k) : null, p, i, r, u, spots, rs = [], x0, y0, x1, y1, z;
    if (b) h += img(b, 'bg', -g.ox, -oy);
    if (por) {
      p = art('p_' + por.c + '_' + por.x, g.s, L.k);
      if (p) h += img(p, 'por', Math.floor((g.fw - p.w) / 2 * L.dpr) / L.dpr - g.ox, sh - p.h);
    }
    if (hots) {
      u = g.s * L.k / L.dpr;
      spots = b && b.item.spots ? b.item.spots : {};
      h += '<div class="hot0" data-act="hot0" style="width:' + g.sw + 'px;height:' + g.sh + 'px"></div>';
      /* tap areas: the spot padded by HOT_PAD and clipped to the scene; a
         smaller area gets a higher z-index, so it wins over a larger neighbour */
      for (i = 0; i < hots.length; i++) {
        r = hots[i].spot ? spots[hots[i].spot] : hots[i].rect;
        if (!r) continue;
        x0 = Math.max(0, r[0] - HOT_PAD);
        y0 = Math.max(0, r[1] - HOT_PAD);
        x1 = Math.min(SCENE_W, r[0] + r[2] + HOT_PAD);
        y1 = Math.min(SCENE_H, r[1] + r[3] + HOT_PAD);
        rs.push({ id: hots[i].id, x: x0, y: y0, w: x1 - x0, h: y1 - y0, i: i });
      }
      rs.sort(function (a, c) { return c.w * c.h - a.w * a.h || a.i - c.i; });
      for (z = 0; z < rs.length; z++) {
        r = rs[z];
        h += '<div class="hot" data-act="hot"' + attr('id', r.id) + ' style="left:' + (r.x * u - g.ox) + 'px;top:' + r.y * u +
          'px;width:' + r.w * u + 'px;height:' + r.h * u + 'px;z-index:' + (3 + z) + '"></div>';
      }
    }
    return h + '</div>';
  }

  /* Geometry of a stage (top bar, scene, text box over the scene's bottom) on
     a screen whose button bar is barH tall: vh is the shown scene height, boxH
     the text box height and tb the box content (see tboxDims). The box keeps at
     least L.box; it covers at most OVERLAP_CAP of the scene before the scene's
     top is cut. */
  function stageGeo(barH, act) {
    var avail = L.H - L.rowH - barH, sh = L.crop.sh, vh, boxH;
    vh = Math.min(sh, Math.floor((avail - L.box + Math.ceil(OVERLAP_CAP * sh)) * L.dpr) / L.dpr);
    if (vh < 0) vh = 0;
    boxH = Math.max(L.box, avail - vh);
    return { vh: vh, boxH: boxH, tb: tboxDims(boxH, act) };
  }

  /* div#stage: the top bar, the scene under it and div#boxwrap (the text box
     with boxInner) anchored at the bottom, over the scene's bottom strip. */
  function stage(g, top, bg, por, boxInner, barH) {
    return '<div class="stage" id="stage" style="width:' + L.W + 'px;height:' + (L.H - barH) + 'px">' + top +
      scene(bg, por, null, g.vh, L.rowH) +
      '<div class="boxwrap" id="boxwrap" style="width:' + L.W + 'px;height:' + g.boxH + 'px">' +
      mid(g.boxH, g.tb.open + boxInner + g.tb.close) + '</div></div>';
  }

  /* ---------- small renderers ---------- */

  function attr(name, v) { return ' data-' + name + '="' + esc(v) + '"'; }

  function tags(codes) {
    var h = '', i;
    for (i = 0; i < codes.length; i++) h += '<span class="tag">' + esc(codes[i].toUpperCase()) + '</span>';
    return h;
  }

  function btn(id, act, label, extra, attrs) {
    return '<div class="btn' + (extra ? ' ' + extra : '') + '"' + (id ? ' id="' + id + '"' : '') +
      ' data-act="' + act + '"' + (attrs || '') + '>' + esc(label) + '</div>';
  }

  function credBox() { return Math.round(L.B * 0.8); }
  function credWidth() { return CRED_MAX * (credBox() + 7) + 4; }

  function cred(n) {
    var h = '<span id="cred"' + attr('n', n) + '>', cb = credBox(), i;
    for (i = 0; i < CRED_MAX; i++) h += '<span class="cb' + (i < n ? ' on' : '') + '" style="width:' + cb + 'px;height:' + cb + 'px"></span>';
    return h + '</span>';
  }

  /* The top bar: a bold label (clipped to its width) and an optional right part. */
  function topBar(label, right, rightW, id) {
    var h = L.rowH - 3, w = L.inner - (right ? rightW + 8 : 0);
    return '<div class="top" style="height:' + h + 'px;padding:0 ' + L.m + 'px"><table class="bar" style="height:' + h + 'px"><tr>' +
      '<td class="l"><div class="toplbl"' + (id ? ' id="' + id + '"' : '') + ' style="width:' + w + 'px">' + esc(label || '') + '</div></td>' +
      (right ? '<td class="r">' + right + '</td>' : '') + '</tr></table></div>';
  }

  /* Button rows: items {act, label, id, off, sel, attrs} or {raw, text}.
     As many per row as fit the width. Returns {html, h}. */
  function buttons(items) {
    var texts = [], ws, i, rows = [], row = [], used = 0, pad = 2 * Math.round(L.B * 0.45) + 4, gap = Math.round(L.B * 0.35), w, h = '', j, it;
    for (i = 0; i < items.length; i++) texts.push(items[i].raw !== undefined ? items[i].text : items[i].label);
    ws = measureWidths(texts, 'font-weight:bold');
    for (i = 0; i < items.length; i++) {
      w = ws[i] + (items[i].raw !== undefined ? 0 : pad) + gap;
      if (row.length && used + w > L.inner) { rows.push(row); row = []; used = 0; }
      row.push(items[i]);
      used += w;
    }
    if (row.length) rows.push(row);
    for (i = 0; i < rows.length; i++) {
      h += '<table class="bar" style="height:' + L.rowH + 'px"><tr>';
      for (j = 0; j < rows[i].length; j++) {
        it = rows[i][j];
        h += '<td class="c">' + (it.raw !== undefined ? it.raw :
          btn(it.id || '', it.act, it.label, (it.off ? 'off' : '') + (it.sel ? ' sel' : ''), it.attrs)) + '</td>';
      }
      h += '</tr></table>';
    }
    return { html: '<div class="bot" style="height:' + rows.length * L.rowH + 'px;padding:0 ' + L.m + 'px">' + h + '</div>', h: rows.length * L.rowH };
  }

  /* The middle region: a fixed-height div with vertical padding. */
  function midPad() { return Math.round(L.m / 2); }
  function mid(height, inner) {
    var p = midPad();
    return '<div class="mid" style="height:' + (height - 2 * p) + 'px;padding:' + p + 'px ' + L.m + 'px">' + inner + '</div>';
  }

  /* A text box filling the middle region; returns {open, close, w, h} (content size). */
  function tboxDims(height, act) {
    var tp = Math.round(L.B * 0.4), ch = height - 2 * midPad() - 6 - 2 * tp;
    return {
      open: '<div class="tbox"' + (act ? ' data-act="' + act + '"' : '') + ' style="height:' + ch + 'px;padding:' + tp + 'px">',
      close: '</div>', w: L.inner - 6 - 2 * tp, h: ch
    };
  }

  function pagerItems(page, count) {
    if (count <= 1) return [];
    return [
      { act: 'pprev', label: S.prevPage, off: page <= 0 },
      { raw: '<span class="pg" id="list-page">' + esc(fmt(S.pageOf, { n: page + 1, m: count })) + '</span>', text: fmt(S.pageOf, { n: page + 1, m: count }) },
      { act: 'pnext', label: S.nextPage, off: page >= count - 1 }
    ];
  }

  /* Paginated rows in the middle region; ui.page is clamped. */
  function listScreen(id, label, rows, sceneHtml, extraItems, emptyText) {
    var hS = sceneHtml ? L.sh : 0, bar, hM, heights, pages, i, h = '', count, avail;
    /* the bar size depends on the pager, which depends on the bar size: try with a pager first */
    bar = buttons(pagerItems(0, 2).concat(extraItems));
    hM = L.H - L.rowH - hS - bar.h;
    avail = hM - 2 * midPad();
    heights = measureHeights(rows, L.inner);
    pages = paginate(heights, avail);
    count = pages.length;
    if (count <= 1) {
      bar = buttons(extraItems);
      hM = L.H - L.rowH - hS - bar.h;
    }
    if (ui.page >= count) ui.page = count - 1;
    if (ui.page < 0) ui.page = 0;
    if (count > 1) bar = buttons(pagerItems(ui.page, count).concat(extraItems));
    for (i = 0; i < pages[ui.page].length; i++) h += '<div class="mi">' + rows[pages[ui.page][i]] + '</div>';
    if (!rows.length && emptyText) h = '<div class="row seen">' + esc(emptyText) + '</div>';
    show('<div id="' + id + '">' + topBar(label) + (sceneHtml || '') + mid(hM, h) + bar.html + '</div>');
  }

  /* ---------- data helpers ---------- */

  function caseText(pid, cid, code) {
    var t = A.text(pid, code);
    return t && own(t.cases, cid) ? t.cases[cid] : null;
  }

  function charName(who) { return who && own(cur.T.chars, who) ? cur.T.chars[who] : ''; }
  function line(key) { return own(cur.T.lines, key) ? cur.T.lines[key] : ''; }
  function evName(id) { return own(cur.T.evidence, id) ? cur.T.evidence[id].name : id; }

  function sortedCases(pack) {
    var a = [], i;
    for (i = 0; i < pack.cases.length; i++) a.push({ c: pack.cases[i], i: i });
    a.sort(function (x, y) { return (x.c.order || 0) - (y.c.order || 0) || x.i - y.i; });
    for (i = 0; i < a.length; i++) a[i] = a[i].c;
    return a;
  }

  function saveKey(pid, cid) { return 'save.' + pid + '.' + cid; }
  function statusKey(pid, cid) { return 'status.' + pid + '.' + cid; }
  function carryKey(pid, cid) { return 'carry.' + pid + '.' + cid; }

  function strList(a) {
    if (!isArray(a)) return false;
    for (var i = 0; i < a.length; i++) if (typeof a[i] !== 'string') return false;
    return true;
  }

  /* The saved carry record of an episode ({ev, flags} of strings), or null. */
  function readCarry(pid, cid) {
    var o = getJson(carryKey(pid, cid));
    return isObj(o) && strList(o.ev) && strList(o.flags) ? o : null;
  }

  function persist() {
    var pack = A.packs[cur.pid];
    setJson(saveKey(cur.pid, cur.cid), { pver: pack.version, state: cur.st });
    setItem(statusKey(cur.pid, cur.cid), cur.st.mode === 'end' ? 'done' : 'prog');
    if (cur.st.mode === 'end' && A.storyOf(cur.pid, cur.cid)) setJson(carryKey(cur.pid, cur.cid), A.engine.carryOut(cur.st));
  }

  /* The previous episode's carry record for a fresh start of an episode, or undefined. */
  function carryFor(pid, cid) {
    var so = A.storyOf(pid, cid), pack = A.packs[pid], i, eps;
    if (!so || so.index === 0) return undefined;
    for (i = 0; i < pack.stories.length; i++) if (pack.stories[i].id === so.story) eps = pack.stories[i].episodes;
    return readCarry(pid, eps[so.index - 1]) || undefined;
  }

  /* The person the box, the portrait, Talk and Present follow: the chosen one
     while the player stays at the location, else the first one. */
  function focusedPerson(v) {
    var i;
    if (focus.loc === v.loc) {
      for (i = 0; i < v.people.length; i++) if (v.people[i].who === focus.who) return v.people[i];
    }
    focus = { loc: v.loc, who: v.people.length ? v.people[0].who : null };
    return v.people.length ? v.people[0] : null;
  }

  function resetUi() {
    ui = { sub: null, page: 0, ev: null, present: false, who: null, examining: false };
    sayPages = null;
  }

  /* Opens a case: resumes its save unless fresh; a corrupt or stale save is
     discarded and the case starts over with the savedLost block. */
  function openCase(pid, cid, fresh) {
    var c = A.getCase(pid, cid), key = saveKey(pid, cid), raw, sv = null, err = null, st = null, T = caseText(pid, cid, lang);
    if (!c || !T) return;
    if (fresh) removeItem(key);
    else {
      raw = getItem(key);
      if (raw !== null && raw !== undefined) {
        try { sv = JSON.parse(raw); } catch (e) { err = 'not JSON'; }
        if (!err && (!isObj(sv) || !isObj(sv.state))) err = 'no state';
        if (!err) err = A.engine.validateState(c, sv.state);
        if (err) {
          removeItem(key);
          log('save ' + PFX + key + ' discarded: ' + err);
          notice = 'savedLost';
        } else st = sv.state;
      }
    }
    cur = { pid: pid, cid: cid, c: c, st: null, T: T };
    if (!st) {
      st = A.engine.newGame(pid, c, A.packs[pid].version, carryFor(pid, cid));
      if (!st) { cur = null; renderTitle(); return; }
      cur.st = st;
      persist();
    } else cur.st = st;
    titleSel = null;
    stillKey = null;
    resetUi();
    render();
  }

  function doAct(a) {
    var r = A.engine.act(cur.c, cur.st, a);
    if (!r.ok) {
      if (r.error === 'rejected') log('act ' + a.a + ' rejected in mode ' + cur.st.mode);
      render();
      return;
    }
    cur.st = r.state;
    persist();
    resetUi();
    render();
  }

  /* ---------- title ---------- */

  /* The title: the cover, the Story / Cases / Events buttons, then the
     language button and the version. */
  function renderTitle() {
    screen = 'title';
    cur = null;
    menu = null;
    titleSel = null;
    carryLogged = {};
    L = layout();
    var h = '<div class="apptitle">' + esc(S.appTitle) + '</div>', i, foot, used, room, cv;
    var items = [['story', S.storyMode], ['cases', S.casesMenu], ['events', S.eventsMenu]];
    for (i = 0; i < items.length; i++) {
      h += '<div class="center" style="padding:' + Math.round(L.B * 0.4) + 'px 0">' +
        btn('btn-menu-' + items[i][0], 'menu', items[i][1], 'play', attr('menu', items[i][0])) + '</div>';
    }
    foot = '<table class="bar" style="height:' + L.rowH + 'px"><tr><td class="l">' +
      btn('btn-lang', 'lang', S.language + ': ' + (own(A.langs, lang) ? A.langs[lang].name : '')) +
      '</td><td class="r"><span class="small" id="app-version">v' + esc(VERSION) + '</span></td></tr></table>';
    /* the cover takes the height the text leaves; the language bar sits at the bottom */
    used = measureHeights([h, foot], L.inner);
    room = Math.max(0, L.H - used[0] - used[1] - 2);
    cv = titleCover(room);
    show('<div id="scr-title">' + cv.html + '<div style="padding:0 ' + L.m + 'px">' + h +
      '<div style="height:' + Math.max(0, room - cv.h) + 'px"></div>' + foot + '</div></div>');
  }

  function statusText(pid, cid) {
    var st = getItem(statusKey(pid, cid));
    return st === 'done' ? S.statusSolved : (st === 'prog' ? S.statusInProgress : S.statusNew);
  }

  /* One list item for a case: the row (title after prefix, language tags,
     status, blurb or notAvailable) and, when it is the selected row, the
     Continue / New game bar, so both stay on the same page. A locked row is
     dimmed, has no data-act and shows statusLocked. */
  function caseRow(pid, cid, prefix, locked) {
    var avail = A.available(pid, cid), here = indexOf(avail, lang) >= 0, ok = here && !locked;
    var T = caseText(pid, cid, here ? lang : avail[0]), id = esc(pid) + '-' + esc(cid), h, more = '';
    if (!here) more = '<div class="small">' + esc(fmt(S.notAvailable, { langs: avail.join(' ').toUpperCase() })) + '</div>';
    else if (!locked && T.blurb) more = '<div class="small">' + esc(T.blurb) + '</div>';
    h = '<div class="row' + (ok ? '' : ' dim') + (locked ? ' locked' : '') + '" id="case-' + id + '"' +
      (ok ? ' data-act="case"' + attr('pack', pid) + attr('case', cid) : '') + ' style="padding:' + Math.round(rowPad() / 2) + 'px 0">' +
      '<table class="rt"><tr><td class="tt">' + esc(prefix + T.title) + tags(avail) + '</td>' +
      '<td class="st" style="width:' + Math.round(L.inner * 0.3) + 'px" id="case-status-' + id + '">' +
      esc(locked ? S.statusLocked : statusText(pid, cid)) + '</td></tr></table>' + more + '</div>';
    if (ok && titleSel && titleSel.pid === pid && titleSel.cid === cid) {
      h += '<table class="bar" style="height:' + L.rowH + 'px"><tr><td class="l">' +
        btn('btn-cont', 'cont', S.continueGame, '', attr('pack', pid) + attr('case', cid)) + '</td><td class="r">' +
        btn('btn-newgame', 'newgame', titleSel.armed ? S.restartConfirm : S.newGame, titleSel.armed ? 'sel' : '', attr('pack', pid) + attr('case', cid)) +
        '</td></tr></table>';
    }
    return h;
  }

  /* Episode index i of story s is playable (the engine's rule over the saved
     status and carry record of episode i - 1). */
  function unlocked(pid, s, i) {
    var prev, st, cr, need, key;
    if (i === 0) return true;
    prev = s.episodes[i - 1];
    st = getItem(statusKey(pid, prev));
    need = own(A.getCase(pid, s.episodes[i]), 'carry');
    cr = readCarry(pid, prev);
    key = PFX + carryKey(pid, prev);
    if (st === 'done' && need && !cr && !own(carryLogged, key)) {
      carryLogged[key] = true;
      log('carry ' + key + ' unreadable');
    }
    return A.engine.episodeUnlocked(i, st, cr, need);
  }

  /* Story menu: per story (all packs, by order) a header row, then its episodes. */
  function storyRows() {
    var list = [], rows = [], p, i, j, pack, s, pid, langs, here, t, cid;
    for (p = 0; p < A.packOrder.length; p++) {
      pack = A.packs[A.packOrder[p]];
      for (i = 0; i < pack.stories.length; i++) list.push({ pid: pack.id, s: pack.stories[i], n: list.length });
    }
    list.sort(function (x, y) { return (x.s.order || 0) - (y.s.order || 0) || x.n - y.n; });
    for (i = 0; i < list.length; i++) {
      pid = list[i].pid;
      s = list[i].s;
      langs = A.storyLangs(pid, s.id);
      if (!langs.length) continue;
      here = indexOf(langs, lang) >= 0;
      t = A.text(pid, here ? lang : langs[0]).stories[s.id];
      rows.push('<div class="row storyhead' + (here ? '' : ' dim') + '" id="story-' + esc(pid) + '-' + esc(s.id) + '">' +
        esc(t.title) + tags(langs) +
        (here ? (t.blurb ? '<div class="small">' + esc(t.blurb) + '</div>' : '') :
          '<div class="small">' + esc(fmt(S.notAvailable, { langs: langs.join(' ').toUpperCase() })) + '</div>') + '</div>');
      if (!here) continue;
      for (j = 0; j < s.episodes.length; j++) {
        cid = s.episodes[j];
        if (!A.available(pid, cid).length) continue;
        rows.push(caseRow(pid, cid, (j + 1) + '. ', !unlocked(pid, s, j)));
      }
    }
    return rows;
  }

  /* Cases (events = false) or Events (events = true) menu rows: the cases in
     no story whose pack is (not) an event pack. */
  function caseRows(events) {
    var rows = [], p, q, pack, cs;
    for (p = 0; p < A.packOrder.length; p++) {
      pack = A.packs[A.packOrder[p]];
      if ((pack.kind === 'event') !== events) continue;
      cs = sortedCases(pack);
      for (q = 0; q < cs.length; q++) {
        if (A.storyOf(pack.id, cs[q].id) || !A.available(pack.id, cs[q].id).length) continue;
        rows.push(caseRow(pack.id, cs[q].id, '', false));
      }
    }
    return rows;
  }

  function renderMenu() {
    screen = 'menu';
    cur = null;
    L = layout();
    var rows, st, bar = [{ act: 'back', label: S.back, id: 'btn-back' }];
    if (menu === 'story') {
      listScreen('scr-story', S.storyMode, storyRows(), '', bar, S.noCases);
    } else if (menu === 'events') {
      rows = caseRows(true);
      if (!rows.length) rows.push('<div class="row seen locked" id="no-events">' + esc(S.noEvents) + '</div>');
      st = A.events && own(EVENT_TEXT, A.events.status) ? A.events.status : null;
      if (st) rows.unshift('<div class="row small locked" id="events-status">' + esc(fmt(S[EVENT_TEXT[st]], { n: A.events.fresh })) + '</div>');
      listScreen('scr-events', S.eventsMenu, rows, '', bar, null);
    } else {
      listScreen('scr-cases', S.casesMenu, caseRows(false), '', bar, S.noCases);
    }
  }

  /* The title art at the largest scale whose height fits room, allowing the
     top and bottom to be cut by up to COVER_CROP of its height. {html, h}. */
  function titleCover(room) {
    var sc = artScales(), dW = L.W * L.dpr, x, t, ch;
    x = largest(sc, function (y) { return STILL_W * y <= dW && STILL_H * y * (1 - COVER_CROP) <= room * L.dpr; });
    if (x === null) x = sc[0];
    t = art('st_title', x);
    if (!t) return { html: '', h: 0 };
    ch = Math.min(t.h, room);
    return {
      html: '<div id="title-cover" style="position:relative;overflow:hidden;height:' + ch + 'px">' +
        img(t, '', Math.floor((L.W - t.w) / 2 * L.dpr) / L.dpr, -Math.floor((t.h - ch) / 2 * L.dpr) / L.dpr, ' id="title-art"') + '</div>',
      h: ch
    };
  }

  /* ---------- language ---------- */

  function renderLanguage() {
    screen = 'language';
    L = layout();
    var h = '<div id="scr-language"><div style="padding:0 ' + L.m + 'px"><div class="apptitle">' + esc(S.appTitle) + '</div><div class="plate">' + esc(S.chooseLanguage) + '</div>', i, code;
    for (i = 0; i < A.langOrder.length; i++) {
      code = A.langOrder[i];
      h += '<div class="lang-row' + (code === lang ? ' sel' : '') + '" data-act="setlang"' + attr('lang', code) + ' id="lang-' + esc(code) + '">' +
        esc(A.langs[code].name) + '</div>';
    }
    h += '<table class="bar" style="height:' + L.rowH + 'px"><tr><td class="l">' + btn('btn-back', 'back', S.back) + '</td></tr></table></div></div>';
    show(h);
  }

  /* ---------- game screens ---------- */

  function render() {
    if (!cur) { renderTitle(); return; }
    L = layout();
    var v = A.engine.view(cur.c, cur.st);
    if (!v) { cur = null; renderTitle(); return; }
    if (notice) { renderSay(v, notice); return; }
    if (ui.sub && v.kind !== 'investigate' && v.kind !== 'ce' && v.kind !== 'demand') ui.sub = null;
    if (ui.sub === 'talk') return renderTalk(v);
    if (ui.sub === 'move') return renderMove(v);
    if (ui.sub === 'record') return renderRecord(v);
    if (ui.sub === 'detail') return renderDetail(v);
    switch (v.kind) {
      case 'say': return renderSay(v, null);
      case 'gain': return renderGain(v);
      case 'still': return renderStill(v);
      case 'investigate': return renderInvestigate(v);
      case 'ce': return renderCe(v);
      case 'demand': return renderDemand(v);
      case 'gameover': return renderGameover();
      case 'end': return renderEnd();
    }
    renderTitle();
  }

  function courtRight(v) { return v.court ? cred(v.cred) : ''; }

  function sayTop(v) {
    var loc = !v.court && cur.st.loc && own(cur.T.locations, cur.st.loc) ? cur.T.locations[cur.st.loc] : '';
    return topBar(loc, courtRight(v), credWidth());
  }

  /* A text block: the scene, the name plate and the (paginated) text. */
  function renderSay(v, sysKey) {
    screen = 'say';
    var who = sysKey ? null : v.who, text, cls, plate = '', key, tb, ph, bar, g, pg, items = [], tk;
    if (sysKey) text = own(S, sysKey) ? S[sysKey] : '';
    else if (v.sys) text = own(S, v.sys) ? S[v.sys] : '';
    else text = line(v.t);
    cls = 'say' + (v.think && !sysKey ? ' think' : '') + (who === null && !v.sys && !sysKey ? ' narr' : '');
    tk = words(text);
    /* the bar has one row (marker and Next) at every supported width */
    bar = buttons([{ raw: '<span class="pg" id="say-page"></span>', text: fmt(S.pageOf, { n: 9, m: 9 }) }, { act: 'next', label: S.next, id: 'btn-next' }]);
    g = stageGeo(bar.h, 'next');
    tb = g.tb;
    ph = who ? Math.round(L.B * 1.5) : 0;
    key = [lang, L.W, L.H, cur.st.scr, cur.st.pc, sysKey, v.sys].join('|');
    if (!sayPages || sayPages.key !== key) sayPages = { key: key, pages: textPages(tk, cls, tb.w, tb.h - ph), i: 0 };
    pg = sayPages.pages[sayPages.i];
    if (who) plate = '<div class="plate" id="say-name" style="height:' + (ph - 1) + 'px">' + esc(charName(who)) + '</div>';
    items.push({
      raw: '<span class="pg" id="say-page">' + (sayPages.pages.length > 1 ? esc(fmt(S.pageOf, { n: sayPages.i + 1, m: sayPages.pages.length })) : '') + '</span>',
      text: fmt(S.pageOf, { n: 9, m: 9 })
    });
    items.push({ act: 'next', label: S.next, id: 'btn-next' });
    bar = buttons(items);
    show('<div id="scr-say">' + stage(g, sayTop(v), v.bg, v.por,
      plate + '<div class="' + cls + '" id="say-text" style="height:' + (tb.h - ph) + 'px">' + wordsHtml(tk, pg[0], pg[1]) + '</div>', bar.h) +
      bar.html + '</div>');
  }

  function renderGain(v) {
    screen = 'gain';
    var bar = buttons([{ act: 'next', label: S.next, id: 'btn-next' }]), g = stageGeo(bar.h, 'next'), tb = g.tb;
    var ic = art(cur.c.evidence[v.ev].icon, L.s), iw;
    if (ic && ic.h > tb.h) ic = art(cur.c.evidence[v.ev].icon, Math.floor(ic.sc * tb.h / ic.h));  /* the icon fits the box */
    iw = ic ? ic.w + Math.round(L.B * 0.6) : 0;
    var html = esc(fmt(S.evidenceAdded, { name: evName(v.ev) })), f = fitFont(html, tb.w - iw, tb.h);
    show('<div id="scr-gain">' + stage(g, sayTop(v), v.bg, v.por,
      '<table class="bar"><tr><td style="width:' + iw + 'px">' + img(ic, '', null, null) + '</td>' +
        '<td class="l" id="gain-text" style="font-size:' + f + 'px">' + html + '</td></tr></table>', bar.h) +
      bar.html + '</div>');
  }

  function shoutText(k) {
    if (k === 'ace') return S.shoutAce;
    if (k === 'protest') return S.shoutProtest;
    if (k === 'notguilty') return S.verdictNotGuilty;
    if (k === 'guilty') return S.verdictGuilty;
    return '';
  }

  function blackFrame() {
    show('<div id="scr-still" class="still" style="width:' + L.W + 'px;height:' + L.H + 'px"><div id="blackframe" style="width:' + L.W + 'px;height:' + L.H + 'px"></div></div>');
  }

  /* Full-screen still: a black frame first (it makes e-ink clear its ghosting). */
  function renderStill(v) {
    screen = 'still';
    var key = cur.st.scr + ':' + cur.st.pc, a, t, fs, pad, tw, bw, bh;
    if (stillKey !== key) {
      busy = true;
      blackFrame();
      root.setTimeout(function () {
        busy = false;
        stillKey = key;
        try { render(); } catch (e) { log('ui error: ' + e); }
      }, BLACK_MS);
      return;
    }
    a = art(v.art, L.ss);
    t = shoutText(v.shout);
    fs = Math.round(L.B * 2.4);
    pad = Math.round(fs * 0.3);
    tw = measureWidths([t], 'font-weight:bold', fs)[0];
    if (tw + 2 * pad + 12 > L.W * 0.85) {
      fs = Math.max(L.B, Math.floor(fs * (L.W * 0.85 - 2 * pad - 12) / tw));
      tw = measureWidths([t], 'font-weight:bold', fs)[0];
    }
    bw = tw + 2 * pad;
    bh = Math.round(fs * 1.2) + 2 * pad;
    show('<div id="scr-still" class="still" data-act="next" style="width:' + L.W + 'px;height:' + L.H + 'px">' +
      (a ? img(a, '', Math.floor((L.W - a.w) / 2 * L.dpr) / L.dpr, Math.floor((L.H - a.h) / 2 * L.dpr) / L.dpr) : '') +
      '<div id="shout" style="font-size:' + fs + 'px;padding:' + pad + 'px;width:' + tw + 'px;left:' + Math.round((L.W - bw - 12) / 2) +
      'px;top:' + Math.round(L.H * 0.48 - (bh + 12) / 2) + 'px">' + esc(t) + '</div></div>');
  }

  function stillOut() {
    busy = true;
    blackFrame();
    root.setTimeout(function () {
      busy = false;
      stillKey = null;
      try { doAct({ a: 'next' }); } catch (e) { log('ui error: ' + e); render(); }
    }, BLACK_MS);
  }

  /* The investigation box: a plate (the person's name, or one chip per person
     when there are several) and a sentence: the person's idle line or
     idlePerson; with nobody, the location's idle line or idleEmpty. */
  function invBox(v, tb) {
    var p = focusedPerson(v), ph = 0, plate = '', html, cls = '', i, q, chips = '';
    if (p) {
      ph = Math.round(L.B * 1.5);
      if (v.people.length > 1) {
        for (i = 0; i < v.people.length; i++) {
          q = v.people[i];
          chips += '<span class="chip' + (q === p ? ' sel' : '') + '" data-act="focus"' + attr('who', q.who) + '>' + esc(charName(q.who)) + '</span>';
        }
        plate = '<div class="plate" id="inv-chips" style="height:' + (ph - 1) + 'px">' + chips + '</div>';
      } else plate = '<div class="plate" id="inv-name" style="height:' + (ph - 1) + 'px">' + esc(charName(p.who)) + '</div>';
      html = p.idle && line(p.idle) ? markup(line(p.idle)) : esc(fmt(S.idlePerson, { name: charName(p.who) }));
    } else {
      cls = ' class="narr"';
      html = v.idle && line(v.idle) ? markup(line(v.idle)) : esc(S.idleEmpty);
    }
    return plate + '<div id="inv-text"' + cls + ' style="font-size:' + fitFont(html, tb.w, tb.h - ph) + 'px">' + html + '</div>';
  }

  function renderInvestigate(v) {
    screen = 'investigate';
    var has = v.people.length > 0, bar, hM, por = null, tb, g, top, fp = focusedPerson(v);
    if (fp && !ui.examining) por = { c: fp.who, x: fp.x };
    bar = buttons([
      { act: 'examine', label: S.examine, sel: ui.examining, id: 'btn-examine' },
      { act: 'talk', label: S.talk, off: !has, id: 'btn-talk' },
      { act: 'present', label: S.present, off: !has, id: 'btn-present' },
      { act: 'move', label: S.move, id: 'btn-move' },
      { act: 'record', label: S.record, id: 'btn-record' }
    ]);
    top = topBar(own(cur.T.locations, v.loc) ? cur.T.locations[v.loc] : v.loc, '', 0, 'loc-name');
    if (ui.examining) {
      /* examine mode: the whole scene at the uncropped scale, the box below it */
      hM = L.H - L.rowH - L.fit.sh - bar.h;
      tb = tboxDims(hM, null);
      show('<div id="scr-investigate">' + top + scene(v.bg, null, v.hotspots) +
        mid(hM, tb.open + '<div id="inv-text" class="narr" style="font-size:' + fitFont(esc(S.examineHint), tb.w, tb.h) + 'px">' +
          esc(S.examineHint) + '</div>' + tb.close) + bar.html + '</div>');
      return;
    }
    g = stageGeo(bar.h, null);
    show('<div id="scr-investigate">' + stage(g, top, v.bg, por, invBox(v, g.tb), bar.h) + bar.html + '</div>');
  }

  function rowPad() { return Math.round(L.B * 0.35); }

  /* Talk: the scene with the focused person, and in the box their name and
     their topic rows, paginated to the box (the pager goes in the button bar). */
  function renderTalk(v) {
    screen = 'talk';
    var rows = [], j, p = focusedPerson(v), t, lbl, name = p ? charName(p.who) : '', ph = Math.round(L.B * 1.5), g, bar, pages, count, h = '', i;
    var backItem = [{ act: 'back', label: S.back, id: 'btn-back' }];
    for (j = 0; p && j < p.topics.length; j++) {
      t = p.topics[j];
      lbl = own(cur.T.topics, v.loc + '.' + t.id) ? cur.T.topics[v.loc + '.' + t.id] : t.id;
      rows.push('<div class="row' + (t.seen ? ' seen' : '') + '" data-act="topic"' + attr('who', p.who) + attr('id', t.id) +
        ' style="padding:' + Math.round(rowPad() / 3) + 'px 0">' + esc(lbl) + '</div>');
    }
    /* the bar size depends on the pager, which depends on the box size: try with a pager first */
    bar = buttons(pagerItems(0, 2).concat(backItem));
    g = stageGeo(bar.h, null);
    pages = paginate(measureHeights(rows, g.tb.w), g.tb.h - ph);
    count = pages.length;
    if (count <= 1) {
      bar = buttons(backItem);
      g = stageGeo(bar.h, null);
    }
    if (ui.page >= count) ui.page = count - 1;
    if (ui.page < 0) ui.page = 0;
    if (count > 1) bar = buttons(pagerItems(ui.page, count).concat(backItem));
    for (i = 0; i < pages[ui.page].length; i++) h += '<div class="mi">' + rows[pages[ui.page][i]] + '</div>';
    if (!rows.length) h = '<div class="row seen">' + esc(S.noTopics) + '</div>';
    show('<div id="scr-talk">' + stage(g, topBar(name), v.bg,
      p ? { c: p.who, x: p.x } : null,
      '<div class="plate" id="talk-name" style="height:' + (ph - 1) + 'px">' + esc(name) + '</div>' + h, bar.h) +
      bar.html + '</div>');
  }

  function renderMove(v) {
    screen = 'move';
    var rows = [], i, id, lbl;
    for (i = 0; i < v.moves.length; i++) {
      id = v.moves[i];
      lbl = own(cur.T.locations, id) ? cur.T.locations[id] : id;
      rows.push('<div class="row' + (id === v.loc ? ' cur' : '') + '" data-act="loc"' + attr('id', id) + ' style="padding:' + rowPad() + 'px 0">' + esc(lbl) + '</div>');
    }
    if (v.exitAvailable) {
      lbl = own(cur.T.labels, v.exitLabel) ? cur.T.labels[v.exitLabel] : v.exitLabel;
      rows.push('<div class="row exitrow" data-act="exit" id="exit-row" style="padding:' + rowPad() + 'px ' + rowPad() + 'px">' + esc(lbl) + '</div>');
    }
    listScreen('scr-move', S.move, rows, '', [{ act: 'back', label: S.back, id: 'btn-back' }]);
  }

  function renderRecord(v) {
    screen = 'record';
    var rows = [], i, id, ic, ev = cur.st.ev, sz;
    for (i = 0; i < ev.length; i++) {
      id = ev[i];
      ic = art(cur.c.evidence[id].icon, L.icon);
      sz = ic ? ic.w + Math.round(L.B * 0.5) : 0;
      rows.push('<div class="row" data-act="ev"' + attr('id', id) + ' style="padding:' + Math.round(rowPad() / 2) + 'px 0">' +
        '<table class="bar"><tr><td style="width:' + sz + 'px;height:' + (ic ? ic.h : 0) + 'px">' + img(ic, '', null, null) + '</td>' +
        '<td class="l"><b>' + esc(evName(id)) + '</b></td></tr></table></div>');
    }
    listScreen('scr-record', S.record, rows, '', [{ act: 'back', label: S.back, id: 'btn-back' }]);
  }

  function renderDetail(v) {
    screen = 'detail';
    var id = ui.ev, ic = art(cur.c.evidence[id].icon, L.s), items = [{ act: 'back', label: S.back, id: 'btn-back' }], bar, hM, tb, html, ih, f;
    if (ui.present) items.push({ act: 'evpresent', label: S.presentThis, id: 'btn-evpresent' });
    bar = buttons(items);
    hM = L.H - L.rowH - bar.h;
    tb = tboxDims(hM, null);
    ih = ic ? ic.h + Math.round(L.B * 0.5) : 0;
    html = '<div class="plate">' + esc(evName(id)) + '</div><div id="ev-desc">' + markup(own(cur.T.evidence, id) ? cur.T.evidence[id].desc : '') + '</div>';
    f = fitFont(html, tb.w, tb.h - ih);
    show('<div id="scr-detail"' + attr('id', id) + '>' + topBar(S.record) +
      mid(hM, tb.open + '<div class="center" style="height:' + ih + 'px">' + img(ic, '', null, null) + '</div>' +
        '<div style="font-size:' + f + 'px">' + html + '</div>' + tb.close) + bar.html + '</div>');
  }

  function renderCe(v) {
    screen = 'ce';
    var title = (own(cur.T.ces, v.title) ? cur.T.ces[v.title] : v.title) + '  ' + fmt(S.statementOf, { n: v.i + 1, m: v.n });
    var bar = buttons([
      { act: 'ceprev', label: S.prev, off: v.i <= 0, id: 'btn-ceprev' },
      { act: 'cepress', label: S.press, off: !v.press, id: 'btn-cepress' },
      { act: 'cepresent', label: S.present, id: 'btn-cepresent' },
      { act: 'cenext', label: S.next, id: 'btn-cenext' },
      { act: 'record', label: S.record, id: 'btn-record' }
    ]);
    var g = stageGeo(bar.h, null), tb = g.tb, ph = Math.round(L.B * 1.5);
    var html = markup(line(v.t)), f = fitFont('<div class="stmt">' + html + '</div>', tb.w, tb.h - ph);
    show('<div id="scr-ce">' + stage(g, topBar(title, cred(v.cred), credWidth(), 'ce-title'), 'court_witness', { c: v.witness, x: v.x },
      '<div class="plate" style="height:' + (ph - 1) + 'px">' + esc(charName(v.witness)) + '</div>' +
        '<div class="stmt" id="ce-stmt"' + attr('id', v.stmt) + ' style="font-size:' + f + 'px">' + html + '</div>', bar.h) +
      bar.html + '</div>');
  }

  function renderDemand(v) {
    screen = 'demand';
    var bar = buttons([{ act: 'present', label: S.present, id: 'btn-present' }, { act: 'record', label: S.record, id: 'btn-record' }]);
    var g = stageGeo(bar.h, null), tb = g.tb;
    var html = markup(own(cur.T.demands, v.prompt) ? cur.T.demands[v.prompt] : ''), f = fitFont('<div class="stmt">' + html + '</div>', tb.w, tb.h);
    show('<div id="scr-demand">' + stage(g, topBar(S.demandTitle, cred(v.cred), credWidth()), v.bg, v.por,
      '<div class="stmt" id="demand-text" style="font-size:' + f + 'px">' + html + '</div>', bar.h) +
      bar.html + '</div>');
  }

  function endScreen(id, msg, items) {
    var bar = buttons(items), t = art('st_title', L.ts);
    show('<div id="' + id + '"><div style="text-align:center;height:' + (t ? t.h : 0) + 'px">' + (t ? img(t, '', null, null) : '') + '</div>' +
      '<div style="padding:' + L.B + 'px ' + L.m + 'px"><div class="bigmsg">' + esc(msg) + '</div>' +
      '<div class="center">' + esc(cur.T.title || '') + '</div></div>' + bar.html + '</div>');
  }

  function renderGameover() {
    screen = 'gameover';
    endScreen('scr-gameover', S.gameOver, [{ act: 'retry', label: S.retry, id: 'btn-retry' }, { act: 'totitle', label: S.toTitle, id: 'btn-totitle' }]);
  }

  function renderEnd() {
    screen = 'end';
    endScreen('scr-end', S.caseEnd, [{ act: 'totitle', label: S.toTitle, id: 'btn-totitle' }]);
  }

  /* ---------- events ---------- */

  function baseKind() {
    var v = cur ? A.engine.view(cur.c, cur.st) : null;
    return v ? v.kind : null;
  }

  function openRecord(present) {
    var v = A.engine.view(cur.c, cur.st);
    ui.sub = 'record';
    ui.page = 0;
    ui.present = present;
    var p = present && v.kind === 'investigate' ? focusedPerson(v) : null;
    ui.who = p ? p.who : null;
    render();
  }

  function handle(el) {
    var act = el.getAttribute('data-act'), id = el.getAttribute('data-id'), c, k;
    if ((' ' + el.className + ' ').indexOf(' off ') >= 0) return;
    switch (act) {
      case 'case':
        if (indexOf(A.available(el.getAttribute('data-pack'), el.getAttribute('data-case')), lang) < 0) return;
        if (getItem(saveKey(el.getAttribute('data-pack'), el.getAttribute('data-case'))) !== null) {
          titleSel = { pid: el.getAttribute('data-pack'), cid: el.getAttribute('data-case'), armed: false };
          if (menu) renderMenu(); else renderTitle();
        } else openCase(el.getAttribute('data-pack'), el.getAttribute('data-case'), true);
        return;
      case 'cont':
        openCase(el.getAttribute('data-pack'), el.getAttribute('data-case'), false);
        return;
      case 'newgame':
        if (titleSel && titleSel.armed) openCase(el.getAttribute('data-pack'), el.getAttribute('data-case'), true);
        else if (titleSel) {
          titleSel.armed = true;
          if (menu) renderMenu(); else renderTitle();
        }
        return;
      case 'menu':
        c = el.getAttribute('data-menu');
        if (c !== 'story' && c !== 'cases' && c !== 'events') return;
        menu = c;
        titleSel = null;
        ui.page = 0;
        renderMenu();
        return;
      case 'lang':
        back = screen === 'menu' ? renderMenu : renderTitle;
        renderLanguage();
        return;
      case 'setlang':
        c = el.getAttribute('data-lang');
        if (own(A.langs, c)) {
          setLang(c);
          setItem('lang', c);
          chrome();
        }
        (back || renderTitle)();
        return;
      case 'totitle':
        cur = null;
        titleSel = null;
        renderTitle();
        return;
    }
    if (screen === 'language') {
      if (act === 'back') (back || renderTitle)();
      return;
    }
    if (screen === 'menu') {
      if (act === 'back') renderTitle();
      else if (act === 'pprev' || act === 'pnext') {
        ui.page += act === 'pnext' ? 1 : -1;
        renderMenu();
      }
      return;
    }
    if (!cur) return;
    switch (act) {
      case 'back':
        if (ui.sub === 'detail') ui.sub = 'record';
        else { ui.sub = null; ui.page = 0; }
        render();
        return;
      case 'next':
        if (notice) { notice = null; sayPages = null; render(); return; }
        if (screen === 'still') { stillOut(); return; }
        if (screen === 'say' && sayPages && sayPages.i < sayPages.pages.length - 1) { sayPages.i++; render(); return; }
        if (screen === 'say' || screen === 'gain') doAct({ a: 'next' });
        return;
      case 'pprev':
        ui.page--;
        render();
        return;
      case 'pnext':
        ui.page++;
        render();
        return;
      case 'examine':
        ui.examining = !ui.examining;
        render();
        return;
      case 'focus':
        focus = { loc: cur.st.loc, who: el.getAttribute('data-who') };
        render();
        return;
      case 'hot':
        doAct({ a: 'examine', hot: id });
        return;
      case 'hot0':
        doAct({ a: 'examine', hot: null });
        return;
      case 'talk':
        ui.sub = 'talk';
        ui.page = 0;
        render();
        return;
      case 'topic':
        doAct({ a: 'talk', who: el.getAttribute('data-who'), topic: id });
        return;
      case 'move':
        ui.sub = 'move';
        ui.page = 0;
        render();
        return;
      case 'loc':
        if (id === cur.st.loc) { ui.sub = null; render(); }
        else doAct({ a: 'move', to: id });
        return;
      case 'exit':
        doAct({ a: 'exit' });
        return;
      case 'record':
        openRecord(false);
        return;
      case 'present':
      case 'cepresent':
        openRecord(true);
        return;
      case 'ev':
        ui.ev = id;
        ui.sub = 'detail';
        render();
        return;
      case 'evpresent':
        k = baseKind();
        if (k === 'investigate') doAct({ a: 'presentTo', who: ui.who, ev: ui.ev });
        else doAct({ a: 'present', ev: ui.ev });
        return;
      case 'ceprev':
        doAct({ a: 'ce', op: 'prev' });
        return;
      case 'cenext':
        doAct({ a: 'ce', op: 'next' });
        return;
      case 'cepress':
        doAct({ a: 'ce', op: 'press' });
        return;
      case 'retry':
        stillKey = null;
        doAct({ a: 'retry' });
        return;
    }
  }

  function onClick(ev) {
    ev = ev || root.event;
    var el = ev.target || ev.srcElement;
    if (busy) return;
    try {
      while (el && (el.nodeType !== 1 || !el.getAttribute('data-act'))) {
        el = el.parentNode;
        if (el === doc || el === null) return;
      }
      if (!el) return;
      handle(el);
    } catch (e) {
      log('ui error: ' + e);
      try { render(); } catch (e2) {}
    }
  }

  function start() {
    doc.onclick = onClick;
    setLang(pickLang());
    L = layout();
    chrome();
    resetUi();
    if (!lang) {
      show('<div id="scr-title"><div class="apptitle">Ace Detective</div></div>');
      return;
    }
    renderTitle();
  }

  A.ui = { start: start, chrome: chrome };
})(this);
