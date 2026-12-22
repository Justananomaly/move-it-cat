/* ---- shared cat UI core (Move it, Cat! / Play it, Cat!) ----
 * 128x64 1-bit display. Knobs 1-8 = CC 71-78 (relative), knob touch = notes 0-7,
 * jog = CC 14 (relative), jog click = CC 3, Shift = CC 49.                       */
var DEF = {};
var ui = { page: 0, popKey: null, popUntil: 0, touched: -1, lastDraw: 0, shift: false,
           acc: [0, 0, 0, 0, 0, 0, 0, 0], hitSeen: -1, hitT: 0, hitV: -1, blinkUntil: 0, nextBlink: 0, t0: 0 };

function now() { return Date.now(); }
function clampi(x, a, b) { return x < a ? a : (x > b ? b : x); }
function gp(k) {
    try { var v = host_module_get_param(k); return (v === null || v === undefined) ? "" : String(v); }
    catch (e) { return ""; }
}
function sp(k, v) { try { host_module_set_param(k, String(v)); } catch (e) { } }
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
/* slow, gentle blink: never faster than every ~3 s */
function catFrame(excited) {
    var t = now();
    if (excited) return "hit";
    if (t > ui.nextBlink) { ui.blinkUntil = t + 160; ui.nextBlink = t + 3000 + Math.floor(Math.random() * 3000); }
    return t < ui.blinkUntil ? "blink" : "norm";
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
function turn(i, delta) {
    var pg = PAGES[ui.page], k = pg.k[i];
    if (!k || !DEF[k]) return;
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
        sp(k, clampi(n + delta * step, d.lo, d.hi));
    }
    ui.popKey = k; ui.popUntil = now() + 1200;
}
function changePage(dir) {
    ui.page = clampi(ui.page + dir, 0, PAGES.length - 1);
    ui.popKey = null; ui.touched = -1;
}
function rel(v) { return v < 64 ? v : v - 128; }
function onMidi(data) {
    if (!data || data.length < 3) return;
    var st = data[0] & 0xF0, d1 = data[1], d2 = data[2];
    if (st === 0xB0) {
        if (d1 >= 71 && d1 <= 78) { turn(d1 - 71, rel(d2)); return; }
        if (d1 === 14) { var r = rel(d2); if (r) changePage(r > 0 ? 1 : -1); return; }
        if (d1 === 3) { if (d2 > 0) MOD.jogClick(); return; }
        if (d1 === 49) { ui.shift = d2 > 0; return; }
        return;
    }
    if ((st === 0x90 || st === 0x80) && d1 <= 7) {
        if (st === 0x90 && d2 > 0) { ui.touched = d1; var k = PAGES[ui.page].k[d1]; if (k) { ui.popKey = k; ui.popUntil = now() + 60000; } }
        else { ui.touched = -1; if (ui.popKey) ui.popUntil = now() + 700; }
    }
}
function drawParamPage() {
    var pg = PAGES[ui.page];
    fill_rect(0, 0, 128, 9, 1);
    txt(2, 1, MOD.pageTitle(pg), 0);
    var pn = ui.page + "/" + (PAGES.length - 1);
    txt(126 - tw(pn), 1, pn, 0);
    sprite(SPR.MINI, catFrame(MOD.excited()), 0, 12);
    for (var i = 0; i < 8; i++) {
        var k = pg.k[i]; if (!k || !DEF[k]) continue;
        var d = DEF[k], raw = gp(k), col = i % 4, x = 29 + col * 25, y = i < 4 ? 11 : 32;
        var sel = ui.touched === i, c = sel ? 0 : 1;
        if (sel) fill_rect(x - 1, y - 1, 25, 21, 1);
        txt(x, y, d.s, c);
        txt(x, y + 8, fmt(d, raw), c);
        fill_rect(x, y + 17, 23, 1, c);
        var w = Math.round(clampi(norm(d, raw), 0, 1) * 23);
        if (w > 0) fill_rect(x, y + 16, w, 3, c);
    }
    txt(29, 55, MOD.footer(pg));
}
function drawPopup() {
    var d = DEF[ui.popKey]; if (!d) return;
    var raw = gp(ui.popKey);
    fill_rect(27, 10, 101, 43, 0);
    draw_rect(27, 10, 101, 43, 1);
    txt(31, 13, d.n.toUpperCase());
    txt(31, 25, fmtLong(d, raw));
    draw_rect(31, 39, 93, 7, 1);
    var w = Math.round(clampi(norm(d, raw), 0, 1) * 89);
    if (w > 0) fill_rect(33, 41, w, 3, 1);
    if (d.e) { var idx = d.o.indexOf(raw) + 1, s = idx + "/" + d.o.length; txt(123 - tw(s), 13, s); }
}
function uiInit() {
    for (var i = 0; i < P_DEFS.length; i++) DEF[P_DEFS[i].k] = P_DEFS[i];
    ui.t0 = now(); ui.nextBlink = ui.t0 + 2500;
    if (typeof host_set_refresh_rate === "function") { try { host_set_refresh_rate(12); } catch (e) { } }
    clear_screen();
    MOD.init();
}
function uiTick() {
    var t = now();
    if (t - ui.lastDraw < 80) return;
    ui.lastDraw = t;
    MOD.poll();
    clear_screen();
    var pg = PAGES[ui.page];
    if (pg.scene) drawScenePage(pg); else drawParamPage();
    if (ui.popKey && t < ui.popUntil) drawPopup();
    else if (ui.popKey && t >= ui.popUntil && ui.touched < 0) ui.popKey = null;
}

/* SPACE CAT pages: the same full-screen designs as the in-chain canvas pages, drawn on all 128x64 pixels.
   four fixed designs per module (pg.scene = 1..4) with no Graphics Controls; nothing follows the music. */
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
}
