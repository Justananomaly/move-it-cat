var UI_EVERY_TICK = false;
/* ---- shared cat UI core (Move it, Cat! / Play it, Cat!) ----
 * 128x64 1-bit display. Knobs 1-8 = CC 71-78 (relative), knob touch = notes 0-7,
 * jog = CC 14 (relative), jog click = CC 3, Shift = CC 49.                       */
var DEF = {};
var ui = { page: 0, focus: null, menuOpen: false, menuSel: 0, popKey: null, popUntil: 0, touched: -1, lastDraw: 0, shift: false,
           acc: [0, 0, 0, 0, 0, 0, 0, 0], hitSeen: -1, hitT: 0, hitV: -1, blinkUntil: 0, nextBlink: 0, t0: 0 };

function now() { return Date.now(); }
function clampi(x, a, b) { return x < a ? a : (x > b ? b : x); }
/* parameter reads are a round trip to the DSP (~3 ms in the Shadow UI), so values are cached and re-read at most every
 * CACHE_MS; a write updates the cache at once, so a turned knob never shows a stale value. */
var CACHE = {}, CACHE_MS = 250;
function gp(k) {
    var t = Date.now(), c = CACHE[k];
    if (c && t - c.t < CACHE_MS) return c.v;
    var v = "";
    try { var r = host_module_get_param(k); v = (r === null || r === undefined) ? "" : String(r); } catch (e) { v = c ? c.v : ""; }
    CACHE[k] = { v: v, t: t };
    return v;
}
function sp(k, v) {
    try { host_module_set_param(k, String(v)); } catch (e) { }
    CACHE[k] = { v: String(v), t: Date.now() - CACHE_MS + 120 };
    if (k === "pad") for (var q in CACHE) if (q.indexOf("pe_") === 0) delete CACHE[q];   /* the per-pad settings now belong to another pad */
}
function txt(x, y, s, c) { print(x, y, String(s), c === undefined ? 1 : c); }
function tw(s) {
    s = String(s);
    try { if (typeof text_width === "function") { var w = text_width(s); if (w > 0) return w; } } catch (e) { }
    return s.length * 5;
}
function sprite(S, frame, x, y) {
    var r = S[frame] || S.norm;
    for (var i = 0; i < r.length; i += 3) fill_rect(x + r[i], y + r[i + 1], r[i + 2], 1, 1);
}
/* slow, gentle blink: never faster than every ~3 s. b4: the cat never reacts to the music - he only blinks and hovers */
function catFrame() {
    var t = now();
    if (t > ui.nextBlink) { ui.blinkUntil = t + 160; ui.nextBlink = t + 3000 + Math.floor(Math.random() * 3000); }
    return t < ui.blinkUntil ? "blink" : "norm";
}
/* the settings-page cat: a slow 1-px hover (about 3 s per bob), vertically CENTRED in the free area under the title bar
 * (rows 9-63 -> sprite rows 24-48), with the same little twinkling star field above him as below him. The stars live only
 * in the cat's column (x 0-27) and never inside his helmet, so they never touch the controls. Each star twinkles on its
 * own slow random cycle. */
var CAT_Y = 24;
var CAT_STARS = (function () {
    var s = [], seed = 7;
    function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
    /* two identical bands (above y 10-21, below y 52-63), each 3 columns x 2 rows of cells with one star per cell, so the
     * density above him is exactly the density below him; one star in three has a little cross sparkle */
    var bands = [10, 52], k = 0;
    for (var b = 0; b < 2; b++) for (var row = 0; row < 2; row++) for (var col = 0; col < 3; col++) {
        var x = col * 9 + 1 + Math.floor(rnd() * 7), y = bands[b] + row * 6 + 1 + Math.floor(rnd() * 4);
        s.push({ x: x, y: y, p: 1800 + Math.floor(rnd() * 3400), o: Math.floor(rnd() * 5000), big: (k++ % 3) === 0 });
    }
    /* two stars INSIDE the glass dome, in the gap above his head: found from the sprite itself (a clear pixel on all sides), so
     * they shine through the helmet and never touch the cat (they ride his hover, see drawCatStars) */
    var S = SPR.MINI, lit = {}, g = [];
    for (var q = 0; q < S.norm.length; q += 3) for (var j = 0; j < S.norm[q + 2]; j++) lit[(S.norm[q] + j) + "," + S.norm[q + 1]] = 1;
    function near(x, y) { for (var dy = -1; dy <= 1; dy++) for (var dx = -1; dx <= 1; dx++) if (lit[(x + dx) + "," + (y + dy)]) return true; return false; }
    for (var gy = 4; gy <= 7; gy++) for (var gx = 5; gx <= 21; gx++) {      /* the glass above his head, between the ears */
        var dd = Math.sqrt((gx - 13) * (gx - 13) + (gy - 13) * (gy - 13));
        if (dd > 9.4 || near(gx, gy)) continue;
        g.push([gx, gy]);
    }
    var pick = [];
    while (g.length && pick.length < 2) {
        var c = g.splice(Math.floor(rnd() * g.length), 1)[0], far = true;
        for (var i2 = 0; i2 < pick.length; i2++) if (Math.abs(pick[i2][0] - c[0]) + Math.abs(pick[i2][1] - c[1]) < 3) far = false;
        if (far) pick.push(c);
    }
    for (var m = 0; m < pick.length; m++) s.push({ x: pick[m][0], y: CAT_Y + pick[m][1], p: 2400 + Math.floor(rnd() * 2600), o: Math.floor(rnd() * 5000), big: false, glass: true });
    return s;
})();
function drawCatStars(dy) {
    var t = now();
    for (var i = 0; i < CAT_STARS.length; i++) {
        var st = CAT_STARS[i], ph = ((t + st.o) % st.p) / st.p;           /* 0..1 */
        if (ph < 0.35) continue;                                           /* off for a while */
        var sy = st.glass ? st.y + dy : st.y;                              /* the glass stars ride with the cat's hover */
        fill_rect(st.x, sy, 1, 1, 1);
        if (st.big && ph > 0.55 && ph < 0.8) {                             /* brief little sparkle */
            if (st.x > 0) fill_rect(st.x - 1, st.y, 1, 1, 1);
            if (st.x < 26) fill_rect(st.x + 1, st.y, 1, 1, 1);
            fill_rect(st.x, st.y - 1, 1, 1, 1);
            fill_rect(st.x, st.y + 1, 1, 1, 1);
        }
    }
}
function drawMiniCat() {
    var dy = Math.round(Math.sin((now() - ui.t0) / 3000 * 2 * Math.PI) * 1.4);   /* -1..+1 px, one bob every 3 s */
    drawCatStars(dy);
    sprite(SPR.MINI, catFrame(), 0, CAT_Y + dy);
}
function norm(d, raw) {
    if (d.e) { var i = d.o.indexOf(raw); if (i < 0) i = parseInt(raw, 10) || 0; return d.o.length > 1 ? i / (d.o.length - 1) : 0; }
    var n = parseInt(raw, 10); if (isNaN(n)) n = d.d;
    return (n - d.lo) / (d.hi - d.lo);
}
function enumShort(d, raw) {
    var i = d.o.indexOf(raw);
    if (d.so && i >= 0) return d.so[i];
    var s = String(raw).toUpperCase(); return s.length > 4 ? s.substr(0, 4) : s;
}
function fmt(d, raw) {
    if (d.e) return enumShort(d, raw);
    var n = parseInt(raw, 10); if (isNaN(n)) return "--";
    if (d.u === "ms") return n >= 1000 ? (n / 1000).toFixed(1) + "S" : String(n);
    if (d.u === "st") return (n > 0 ? "+" : "") + n;
    if (d.k.indexOf("_pan") > 0) return n === 0 ? "C" : (n < 0 ? "L" + (-n) : "R" + n);
    return String(n);
}
function fmtLong(d, raw) {
    if (d.e) return String(raw).toUpperCase();
    var n = parseInt(raw, 10); if (isNaN(n)) return "--";
    if (d.k.indexOf("_pan") > 0) return n === 0 ? "CENTER" : (n < 0 ? "LEFT " + (-n) : "RIGHT " + n);
    if (d.k === "gate" && n >= 2000) return "OPEN (PLATE)";
    if (d.u === "ms") return n + " MS";
    if (d.u === "st") return (n > 0 ? "+" : "") + n + " SEMI";
    if (d.u === "%") return n + "%";
    if (d.u === "bpm") return n + " BPM";
    return String(n);
}
var ENERGY_DETENT = 0.64;   /* Energy units per knob detent (1.4: 0.8, 1.4.2: 0.64) */
function turn(i, delta) {
    var pg = PAGES[ui.page], k = pg.k[i] || (pg.live && pg.live[i]);     /* 1.4.3: an art page can hand a knob to a parameter ("live"), e.g. knob 3 = Energy on Play it, Cat!'s four art pages */
    if (!k || !DEF[k]) return;
    ui.focus = i;                                   /* the Spotlight shows the knob you turn */
    var d = DEF[k], raw = gp(k);
    if (d.e) {
        ui.acc[i] += delta;
        if (Math.abs(ui.acc[i]) >= 3) {
            var idx = d.o.indexOf(raw); if (idx < 0) idx = parseInt(raw, 10) || 0;
            idx = clampi(idx + (ui.acc[i] > 0 ? 1 : -1), 0, d.o.length - 1);
            ui.acc[i] = 0;
            sp(k, d.o[idx]);
        }
    } else {
        var n = parseInt(raw, 10); if (isNaN(n)) n = d.d;
        var step = 1;
        if (!ui.shift) {
            if (d.u === "ms") step = Math.max(1, Math.round(n * 0.03));
            else if (d.hi - d.lo > 200) step = Math.max(1, Math.round((d.hi - d.lo) / 150));
        }
        if (k === "energy") {   /* 1.4: 20% less sensitive (x0.8); 1.4.2: 20% less again (x0.64 in all) - 25 detents move Energy 16. The default stays 50. */
            ui.eacc = (ui.eacc || 0) + delta * ENERGY_DETENT;
            var whole = ui.eacc > 0 ? Math.floor(ui.eacc) : Math.ceil(ui.eacc);
            ui.eacc -= whole; delta = whole; if (!delta) { ui.popKey = k; ui.popUntil = now() + 1200; return; }
        }
        sp(k, clampi(n + delta * step, d.lo, d.hi));
    }
    ui.popKey = k; ui.popUntil = now() + 1200;
}
function changePage(dir) {
    if (ui.menuOpen) { ui.menuSel = clampi(ui.menuSel + dir, 0, Math.max(0, menuRows().length - 1)); return; }
    ui.page = clampi(ui.page + dir, 0, PAGES.length - 1);
    ui.popKey = null; ui.touched = -1; ui.focus = null;
}
/* ---- in the Schwung chain: "My Presets" + "Module" (Swap / Remove / Module Help), from the host, as one last page ---- */
var MENU = { rows: [], t: 0 };
function menuRows() {
    var t = Date.now();
    if (t - MENU.t > 1500) {
        MENU.t = t; MENU.rows = [];
        try {
            var pages = globalThis.shadow_component_trailing_menus ? globalThis.shadow_component_trailing_menus() : [];
            for (var i = 0; i < pages.length; i++) {
                var en = pages[i].entries || [];
                for (var j = 0; j < en.length; j++) MENU.rows.push({ label: String(en[j].label || ""), value: en[j].value ? String(en[j].value) : "", action: en[j].action || null });
            }
        } catch (e) { MENU.rows = []; }
    }
    return MENU.rows;
}
function menuClick() {
    var rows = menuRows();
    if (!ui.menuOpen) { if (rows.length) { ui.menuOpen = true; ui.menuSel = 0; } return; }
    var r = rows[ui.menuSel]; if (!r || !r.action) return;
    ui.menuOpen = false; MENU.t = 0;
    try { if (globalThis.shadow_component_run_action) globalThis.shadow_component_run_action(r.action); } catch (e) { }
}
function uiBack() { if (ui.menuOpen) { ui.menuOpen = false; return true; } return false; }   /* Back closes the list first */
function drawMenuPage() {
    var rows = menuRows();
    fill_rect(0, 0, 128, 9, 1);
    txt(2, 1, "PRESETS & MODULE", 0);
    var pn = ui.page + "/" + (PAGES.length - 1); txt(126 - tw(pn), 1, pn, 0);
    drawMiniCat();
    if (!rows.length) { txt(29, 20, "NOT AVAILABLE"); return; }
    var first = ui.menuOpen ? clampi(ui.menuSel - 2, 0, Math.max(0, rows.length - 5)) : 0;
    for (var i = 0; i < 5 && first + i < rows.length; i++) {
        var r = rows[first + i], y = 11 + i * 10, sel = ui.menuOpen && first + i === ui.menuSel;
        if (sel) fill_rect(28, y - 1, 100, 10, 1);
        var s = r.label + (r.value ? ": " + r.value : ""); if (s.length > 19) s = s.substr(0, 19);
        txt(30, y, s, sel ? 0 : 1);
    }
    if (!ui.menuOpen) txt(29, 56, "CLICK TO OPEN");
}
function rel(v) { return v < 64 ? v : v - 128; }
function onMidi(data) {
    if (!data || data.length < 3) return;
    var st = data[0] & 0xF0, d1 = data[1], d2 = data[2];
    if (st === 0xB0) {
        if (d1 >= 71 && d1 <= 78) { turn(d1 - 71, rel(d2)); return; }
        if (d1 === 14) { var r = rel(d2); if (r) changePage(r > 0 ? 1 : -1); return; }
        if (d1 === 3) { if (d2 > 0) { if (PAGES[ui.page].menu) menuClick(); else MOD.jogClick(); } return; }
        if (d1 === 49) { ui.shift = d2 > 0; return; }
        return;
    }
    if ((st === 0x90 || st === 0x80) && d1 <= 7) {
        if (st === 0x90 && d2 > 0) {
            ui.touched = d1; var pgT = PAGES[ui.page], k = pgT.k[d1]; if (k && DEF[k]) ui.focus = d1;
            else if (pgT.live && pgT.live[d1] && DEF[pgT.live[d1]]) { ui.popKey = pgT.live[d1]; ui.popUntil = now() + 1500; }   /* touching a live knob on an art page shows its value */
        }
        else ui.touched = -1;
    }
}
function drawParamPage() {
    var pg = PAGES[ui.page];
    fill_rect(0, 0, 128, 9, 1);
    drawTitleCat(2, 1);
    txt(12, 1, MOD.pageTitle(pg), 0);
    var pn = ui.page + "/" + (PAGES.length - 1);
    txt(126 - tw(pn), 1, pn, 0);
    drawSpotlight(pg);                              /* Spotlight layout (common/knob_ui.js) */
}
function uiInit() {
    for (var i = 0; i < P_DEFS.length; i++) DEF[P_DEFS[i].k] = P_DEFS[i];
    if (globalThis.shadow_component_trailing_menus && !PAGES.some(function (p) { return p.menu; }))
        PAGES.push({ t: "PRESETS & MODULE", k: [], menu: true });     /* only inside the Schwung chain */
    ui.t0 = now(); ui.nextBlink = ui.t0 + 2500;
    if (typeof host_set_refresh_rate === "function") { try { host_set_refresh_rate(12); } catch (e) { } }
    clear_screen();
    MOD.init();
}
function uiTick() {
    var t = now();
    if (!UI_EVERY_TICK && t - ui.lastDraw < 80) return;    /* in the chain the host expects a full frame every tick */
    ui.lastDraw = t;
    MOD.poll();
    clear_screen();
    var pg = PAGES[ui.page];
    if (pg.menu) drawMenuPage(); else if (pg.scene) drawScenePage(pg); else drawParamPage();
}

/* SPACE CAT pages: the same full-screen designs as the in-chain canvas pages, drawn on all 128x64 pixels.
   four fixed designs per module (pg.scene = 1..4) with no Graphics Controls; nothing follows the music. */
/* 1.4.3: the live knob of an art page (knob 3 = Energy on Play it, Cat!) shows its name, value and a thin bar in a title strip for a moment after you touch or turn it */
function drawLivePop(pg) {
    var k = ui.popKey; if (!k || !DEF[k] || !pg.live || pg.live.indexOf(k) < 0 || now() >= ui.popUntil) return;
    var d = DEF[k], raw = gp(k), s = fmtLong(d, raw), frac = clampi(norm(d, raw), 0, 1);
    fill_rect(0, 0, 128, 9, 1); txt(2, 1, d.n.toUpperCase(), 0); txt(126 - tw(s), 1, s, 0);
    fill_rect(0, 9, 128, 1, 0); fill_rect(0, 9, Math.round(128 * frac), 1, 1);
}
function drawScenePage(pg) {
    if (!FS.buf || FS.W !== 128 || FS.H !== 64) fsNew(128, 64);
    fsClear();
    var v = {};
    for (var i = 0; i < MOD.sceneKeys.length; i++) v[MOD.sceneKeys[i]] = gp(MOD.sceneKeys[i]);
    MOD.scene(now(), v, pg.scene);
    for (var y = 0; y < 64; y++) {
        var row = y * 128, x = 0;
        while (x < 128) { if (FS.buf[row + x]) { var s0 = x; while (x < 128 && FS.buf[row + x]) x++; fill_rect(s0, y, x - s0, 1, 1); } else x++; }
    }
    drawLivePop(pg);
}
