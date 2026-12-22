/* ---- full-screen "Space Cat" page engine ----
 * The scene is rendered into a 1-bit off-screen buffer (FS) and painted to the host as horizontal runs.
 * the pages are pure art - four fixed space-cat / synthwave designs per module. Nothing follows the music; the only
 * motion is slow ambient drift (stars twinkle, grids / roads scroll at a constant speed, the cat floats and blinks). */
var FS = { buf: null, W: 0, H: 0 };
var FONT3 = {"A":[2,5,7,5,5],"B":[6,5,6,5,6],"C":[3,4,4,4,3],"D":[6,5,5,5,6],"E":[7,4,6,4,7],"F":[7,4,6,4,4],
 "G":[3,4,5,5,3],"H":[5,5,7,5,5],"I":[7,2,2,2,7],"J":[1,1,1,5,2],"K":[5,5,6,5,5],"L":[4,4,4,4,7],"M":[5,7,7,5,5],
 "N":[6,5,5,5,5],"O":[2,5,5,5,2],"P":[6,5,6,4,4],"Q":[2,5,5,6,3],"R":[6,5,6,5,5],"S":[3,4,2,1,6],"T":[7,2,2,2,2],
 "U":[5,5,5,5,7],"V":[5,5,5,5,2],"W":[5,5,7,7,5],"X":[5,5,2,5,5],"Y":[5,5,2,2,2],"Z":[7,1,2,4,7],
 "0":[7,5,5,5,7],"1":[2,6,2,2,7],"2":[6,1,2,4,7],"3":[6,1,2,1,6],"4":[5,5,7,1,1],"5":[7,4,6,1,6],"6":[3,4,7,5,7],
 "7":[7,1,2,2,2],"8":[7,5,7,5,7],"9":[7,5,7,1,6]," ":[0,0,0,0,0],"!":[2,2,2,0,2],".":[0,0,0,0,2],",":[0,0,0,2,4],
 "-":[0,0,7,0,0],"+":[0,2,7,2,0],"/":[1,1,2,4,4],":":[0,2,0,2,0],"'":[2,2,0,0,0],"%":[5,1,2,4,5],"?":[6,1,2,0,2],"&":[2,5,2,5,3]};
function fsNum(v, d) { v = Number(v); return isFinite(v) ? v : d; }
function fsNew(W, H) { FS.W = W; FS.H = H; FS.buf = new Uint8Array(W * H); }
function fsClear() { FS.buf.fill(0); }
function fsPx(x, y, c) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= FS.W || y >= FS.H) return; FS.buf[y * FS.W + x] = c ? 1 : 0; }
function fsRect(x, y, w, h, c) {
    x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
    var x0 = Math.max(0, x), x1 = Math.min(FS.W, x + w), y0 = Math.max(0, y), y1 = Math.min(FS.H, y + h);
    for (var j = y0; j < y1; j++) for (var i = x0; i < x1; i++) FS.buf[j * FS.W + i] = c ? 1 : 0;
}
function fsLine(x0, y0, x1, y1, c) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    var dx = Math.abs(x1 - x0), sx = x0 < x1 ? 1 : -1, dy = -Math.abs(y1 - y0), sy = y0 < y1 ? 1 : -1, e = dx + dy;
    for (var n = 0; n < 600; n++) { fsPx(x0, y0, c); if (x0 === x1 && y0 === y1) break; var e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
}
function fsEllipse(cx, cy, rx, ry, c, fill) {
    rx = Math.min(256, rx); ry = Math.min(256, ry); if (!(rx >= 0 && ry >= 0)) return;
    if (rx < 0.5 || ry < 0.5) { fsPx(cx, cy, c); return; }
    for (var dy = -Math.ceil(ry); dy <= Math.ceil(ry); dy++) {
        var t = 1 - (dy * dy) / (ry * ry); if (t < 0) continue;
        var hw = rx * Math.sqrt(t), y = Math.round(cy + dy);
        if (fill) fsRect(Math.round(cx - hw), y, Math.round(hw * 2) + 1, 1, c);
        else { fsPx(Math.round(cx - hw), y, c); fsPx(Math.round(cx + hw), y, c); }
    }
    if (!fill) for (var dx = -Math.ceil(rx); dx <= Math.ceil(rx); dx++) {
        var u = 1 - (dx * dx) / (rx * rx); if (u < 0) continue;
        var hh = ry * Math.sqrt(u); fsPx(Math.round(cx + dx), Math.round(cy - hh), c); fsPx(Math.round(cx + dx), Math.round(cy + hh), c);
    }
}
function fsText(x, y, s, c) {
    s = String(s).toUpperCase();
    for (var i = 0; i < s.length; i++) {
        var g = FONT3[s[i]] || FONT3["?"];
        for (var r = 0; r < 5; r++) for (var b = 0; b < 3; b++) if (g[r] & (4 >> b)) fsPx(x + i * 4 + b, y + r, c);
    }
}
function fsTextW(s) { return String(s).length * 4 - 1; }
function fsPlate(x, y, s) { fsRect(x - 1, y - 1, fsTextW(s) + 2, 7, 0); fsText(x, y, s, 1); }
function fsSprite(S, frame, x, y, mask) {
    var r = S[frame] || S.norm; x = Math.round(x); y = Math.round(y);
    if (mask) {              /* black silhouette first so scenery never shows through the cat */
        var mk = "_m_" + (S[frame] ? frame : "norm"), M = S[mk];
        if (!M) {            /* built once per sprite frame instead of every frame */
            var mn = [], mx = []; M = [];
            for (var i = 0; i < r.length; i += 3) { var yy = r[i + 1]; mn[yy] = mn[yy] === undefined ? r[i] : Math.min(mn[yy], r[i]); mx[yy] = mx[yy] === undefined ? r[i] + r[i + 2] : Math.max(mx[yy], r[i] + r[i + 2]); }
            for (var k = 0; k < S.h; k++) if (mn[k] !== undefined) M.push(mn[k], k, mx[k] - mn[k]);
            S[mk] = M;
        }
        for (var q = 0; q < M.length; q += 3) fsRect(x + M[q], y + M[q + 1], M[q + 2], 1, 0);
    }
    for (var j = 0; j < r.length; j += 3) fsRect(x + r[j], y + r[j + 1], r[j + 2], 1, 1);
}
function fsStars(list, t, ymax, skipX0, skipX1) {
    for (var i = 0; i < list.length; i++) {
        var sx = list[i][0] * FS.W, sy = list[i][1] * ymax;
        if (sx > skipX0 && sx < skipX1) continue;
        if (Math.sin(t * (0.7 + (i % 5) * 0.13) + i * 2.3) > -0.35) fsPx(sx, sy, 1);       /* slow twinkle */
    }
}
function fsSun(cx, hy, r, stripePhase) {
    r = Math.max(0, Math.min(64, Math.round(r) || 0)); stripePhase = isFinite(stripePhase) ? stripePhase % 3000 : 0;
    for (var dy = -r; dy <= 0; dy++) {
        var y = hy + dy, half = Math.floor(Math.sqrt(Math.max(0, r * r - dy * dy)));
        var gap = (dy > -r * 0.55) && (((hy - y) + Math.floor(stripePhase)) % 3 === 1);
        if (!gap) fsRect(cx - half, y, half * 2 + 1, 1, 1);
    }
}
var FS_STARS = [[0.03,0.10],[0.09,0.55],[0.14,0.22],[0.21,0.70],[0.27,0.08],[0.33,0.40],[0.38,0.15],[0.45,0.62],[0.52,0.05],[0.57,0.33],
                [0.63,0.72],[0.69,0.18],[0.74,0.50],[0.80,0.09],[0.86,0.66],[0.91,0.28],[0.96,0.58],[0.49,0.85],[0.12,0.90],[0.72,0.88]];

function fsEnum(v, opts, d) {          /* host may hand us the option label or its index */
    if (v === undefined || v === null || v === "") return d;
    var i = opts.indexOf(String(v)); if (i >= 0) return i;
    var n = Number(v); return (isFinite(n) && n >= 0 && n < opts.length) ? Math.floor(n) : d;
}
function fsEnv(now, at, ms) { if (at === null || at === undefined) return 0; var d = now - at; return d < 0 ? 1 : Math.exp(-d / ms); }
var FS_STARS2 = FS_STARS.concat([[0.06,0.35],[0.17,0.05],[0.24,0.45],[0.31,0.75],[0.42,0.27],[0.55,0.52],[0.60,0.12],[0.66,0.42],[0.77,0.30],[0.83,0.45],[0.94,0.10],[0.99,0.80]]);
function fsStarField(t, ymax, amount, skip0, skip1) {
    var n = Math.round(FS_STARS2.length * Math.max(0, Math.min(100, amount)) / 100);
    fsStars(FS_STARS2.slice(0, n), t, ymax, skip0 === undefined ? -1 : skip0, skip1 === undefined ? -1 : skip1);
}
function fsGrid(x0, x1, hy, H, phase) {
    fsRect(x0, hy, x1 - x0, 1, 1);
    var vx = (x0 + x1) / 2, rows = H - hy - 1; if (rows < 3) return;
    for (var k = 0; k < 4; k++) { var p = ((k + phase) % 4) / 4, y = hy + 2 + Math.round(p * p * (rows - 2)); if (y < H) fsRect(x0, y, x1 - x0, 1, 1); }
    for (var j = -3; j <= 3; j++) fsLine(vx + j * 6, hy + 1, vx + j * (x1 - x0) / 5, H - 1, 1);
}

/* full-page Space Cat screen.
 * Schwung paints an as_page canvas through a module-owned page drawer; different host builds reach it
 * through canvas_overlay.drawPage(ctx, ...), canvas_overlay.draw(ctx, ...) (fullscreen view) or the
 * param's widget kind. This answers all three, works out its own size, finds param values wherever the
 * host offers them, and draws through whichever drawing call the context has. */
var FSP = { pages: {}, order: [], vals: {}, last: "", lastAt: 0, renderAt: 0, rkey: "" };
/* CPU: the host only calls these draws while a Space Cat page is on screen, and nothing here uses timers,
 * so the art costs nothing off-screen. On top of that:
 *  - the scene is rendered at most ~15 times a second (the art only drifts slowly); extra host draws re-send the finished frame
 *  - when the page comes back after being away (>1.5 s without a draw) the frame buffer is dropped and rebuilt
 *  - the engines no longer track beats for the screen at all */
var FS_WAKE = [];
function fsOnWake(fn) { FS_WAKE.push(fn); }
function fsSleepReset() {
    FS.buf = null; FS.W = 0; FS.H = 0; FSP.vals = {}; FSP.rkey = "";
    for (var i = 0; i < FS_WAKE.length; i++) { try { FS_WAKE[i](); } catch (e) { } }
}
function fsCtxNum(a, b, c, d) { var x = [a, b, c, d]; for (var i = 0; i < 4; i++) { var n = Number(x[i]); if (isFinite(n) && n > 0) return n | 0; } return 0; }
function fsPaint(ctx, W, H) {
    var fill = null, ox = 0, oy = 0;
    if (ctx && typeof ctx.fillRect === "function") fill = function (x, y, w, h, c) { ctx.fillRect(x, y, w, h, c); };
    else if (ctx && typeof ctx.fill_rect === "function") fill = function (x, y, w, h, c) { ctx.fill_rect(x, y, w, h, c); };
    else if (typeof globalThis.fill_rect === "function") { ox = fsCtxNum(ctx && ctx.x, ctx && ctx.left) ; oy = fsCtxNum(ctx && ctx.y, ctx && ctx.top);
        fill = function (x, y, w, h, c) { globalThis.fill_rect(x + ox, y + oy, w, h, c ? 1 : 0); }; }
    if (!fill) return false;
    fill(0, 0, W, H, 0);
    for (var y = 0; y < H; y++) {
        var row = y * FS.W, x = 0;
        while (x < W) {
            if (FS.buf[row + x]) { var s0 = x; while (x < W && FS.buf[row + x]) x++; fill(s0, y, x - s0, 1, 1); }
            else x++;
        }
    }
    return true;
}
var FS_INFO_KEYS = { width: 1, height: 1, w: 1, h: 1, key: 1, kind: 1, nowMs: 1 };   /* the draw info's own fields, never param values */
function fsGather(ctx, info, keys) {
    var v = FSP.vals, srcs = [info && info.values, ctx && ctx.values, info && info.params, info];
    for (var s = 0; s < srcs.length; s++) { var o = srcs[s]; if (o && typeof o === "object") for (var k = 0; k < keys.length; k++) if (!(s === 3 && FS_INFO_KEYS[keys[k]]) && o[keys[k]] !== undefined && typeof o[keys[k]] !== "function" && typeof o[keys[k]] !== "object") v[keys[k]] = o[keys[k]]; }
    var getters = ["getParam", "get_param", "getValue", "param", "get"];
    for (var g = 0; g < getters.length; g++) {
        var fn = ctx && ctx[getters[g]];
        if (typeof fn !== "function") continue;
        for (var k2 = 0; k2 < keys.length; k2++) { try { var r = fn.call(ctx, keys[k2]); if (r !== undefined && r !== null && r !== "") v[keys[k2]] = r; } catch (e) { } }
        break;
    }
    return v;
}
function fsProbe(ctx, info, key) {             /* does the host's data carry this param? */
    var srcs = [info && info.values, ctx && ctx.values, info && info.params, info];
    for (var s = 0; s < srcs.length; s++) { var o = srcs[s]; if (o && typeof o === "object" && o[key] !== undefined && o[key] !== null && o[key] !== "") return true; }
    var getters = ["getParam", "get_param", "getValue", "param", "get"];
    for (var g = 0; g < getters.length; g++) { var fn = ctx && ctx[getters[g]]; if (typeof fn === "function") { try { var r = fn.call(ctx, key); return r !== undefined && r !== null && r !== ""; } catch (e) { return false; } } }
    return false;
}
/* 1 = this page is ours, -1 = it belongs to another page (ours or the other cat module's), 0 = can't tell.
 * each module has four pages, so a page only claims a draw that names its own key / kind; a draw that names a sibling page
 * is passed down the chain to that page. */
function fsMine(key, ctx, args) {
    var P = FSP.pages[key], other = false, modHit = false;
    for (var i = 0; i < args.length; i++) {
        var a = args[i], cand = [];
        if (typeof a === "string") cand.push(a);
        else if (a && typeof a === "object") { var f = ["key", "param", "paramKey", "kind", "name", "id", "canvas", "module", "moduleId"]; for (var j = 0; j < f.length; j++) if (typeof a[f[j]] === "string") cand.push(a[f[j]]); }
        for (var c = 0; c < cand.length; c++) {
            var x = cand[c];
            if (x === key || x === "custom:" + P.prefix + "_page" || x === P.prefix + "_page") return 1;
            if (x === P.name) return 1;
            for (var k2 in FSP.pages) if (k2 !== key && (x === k2 || x === "custom:" + FSP.pages[k2].prefix + "_page" || x === FSP.pages[k2].prefix + "_page" || x === FSP.pages[k2].name)) other = true;
            if (/_screen\d*$|_page$|movecat|playcat/.test(x)) other = true;
            if (x === P.mod) modHit = true;
            else if (/move-it-cat|play-it-cat/.test(x)) other = true;
        }
    }
    if (other) return -1;
    if (modHit) return 1;
    var info = null; for (var k = 0; k < args.length; k++) if (args[k] && typeof args[k] === "object") { info = args[k]; break; }
    if (fsProbe(ctx, info, P.sig)) return 1;
    if (fsProbe(ctx, info, P.otherSig)) return -1;
    return 0;
}
function fsDrawPage(key, ctx, info) {
    var P = FSP.pages[key]; if (!P) return;
    try {
        var W = fsCtxNum(ctx && ctx.width, ctx && ctx.w, info && info.width, info && info.w) || 128;
        var H = fsCtxNum(ctx && ctx.height, ctx && ctx.h, info && info.height, info && info.h) || 44;
        if (W > 256) W = 256; if (H > 128) H = 128;
        var now = fsNum(info && info.nowMs, Date.now());
        if (!FSP.lastAt || now - FSP.lastAt > 1500 || now < FSP.lastAt) fsSleepReset();     /* page was away: start fresh */
        FSP.lastAt = now;
        var rk = key + ":" + W + "x" + H;
        if (FS.buf && FS.W === W && FS.H === H && FSP.rkey === rk && now - FSP.renderAt < 66 && now >= FSP.renderAt) { fsPaint(ctx, W, H); return; }
        var v = fsGather(ctx, info, P.keys);
        if (!FS.buf || FS.W !== W || FS.H !== H) fsNew(W, H);
        fsClear(); P.scene(now, v);
        FSP.last = key; FSP.rkey = rk; FSP.renderAt = now;
        fsPaint(ctx, W, H);
    } catch (e) { try { ctx.fillRect(0, 0, 3, 3, 1); } catch (e2) { } }
}
function fsRegisterPage(prefix, scene, key, mod, keys, sig, otherSig, name) {
    var o = globalThis.canvas_overlay = globalThis.canvas_overlay || {};
    var k = o.widgetKinds = o.widgetKinds || {};
    FSP.pages[key] = { prefix: prefix, scene: scene, mod: mod, keys: keys || [], sig: sig, otherSig: otherSig, name: name || key };
    if (FSP.order.indexOf(key) < 0) FSP.order.push(key);
    var w = { draw: function (ctx, info) { fsDrawPage(key, ctx, info); }, drawPage: function (ctx, info) { fsDrawPage(key, ctx, info); }, nominal: { w: 128, h: 52 } };
    k["custom:" + prefix + "_page"] = w; k[prefix + "_page"] = w; k[key] = w;
    o.pages = o.pages || {}; o.pages[key] = w;
    o.canvases = o.canvases || {}; o.canvases[key] = w;
    function firstObj(args) { for (var i = 0; i < args.length; i++) if (args[i] && typeof args[i] === "object") return args[i]; return null; }
    var prevPage = o.drawPage, prevDraw = o.draw;
    o.drawPage = function (ctx) {
        var args = Array.prototype.slice.call(arguments, 1), m = fsMine(key, ctx, args);
        if (m < 0 && typeof prevPage === "function") return prevPage.apply(o, arguments);
        fsDrawPage(key, ctx, firstObj(args));
        return true;
    };
    o.draw = function (ctx) {
        var W = fsCtxNum(ctx && ctx.width, ctx && ctx.w) || 128, H = fsCtxNum(ctx && ctx.height, ctx && ctx.h) || 64;
        var args = Array.prototype.slice.call(arguments, 1), m = fsMine(key, ctx, args);
        if ((W < 96 || H < 30 || m < 0) && typeof prevDraw === "function") return prevDraw.apply(o, arguments);
        if (W < 96 || H < 30) return;
        fsDrawPage(key, ctx, firstObj(args));
    };
}

/* ---- scenery helpers (all static or slow constant drift) ---- */
function fsPct(v, d) { var n = Number(v); if (!isFinite(n)) n = d; return Math.max(0, Math.min(100, n)) / 100; }
/* cat blink: a short blink every few seconds, from the clock alone */
function fsBlink(now) { var p = now % 4700; return p < 150 || (p > 2400 && p < 2520 && (Math.floor(now / 4700) & 1)); }
/* a shooting star crosses the sky every `every` ms */
function fsShootingStar(now, every, ymax, seed) {
    var cyc = Math.floor(now / every), ph = (now % every) / 900; if (ph > 1) return;
    var y0 = 2 + ((cyc * 37 + (seed || 0)) % Math.max(4, Math.round(ymax * 0.6))), x0 = FS.W * (0.15 + ((cyc * 53) % 50) / 100);
    var x = x0 + ph * 40, y = y0 + ph * 12;
    fsLine(x - 7, y - 2, x, y, 1); fsPx(x + 1, y, 1);
}
/* planet: outlined disc with horizontal bands; ring = tilted ellipse drawn behind/in front */
function fsPlanet(cx, cy, r, bands, ring) {
    fsEllipse(cx, cy, r, r, 0, true); fsEllipse(cx, cy, r, r, 1, false);
    for (var b = 0; b < bands; b++) {
        var y = Math.round(cy - r + (b + 1) * 2 * r / (bands + 1)), dy = y - cy, hw = Math.floor(Math.sqrt(Math.max(0, r * r - dy * dy))) - 2;
        if (hw > 1) for (var x = -hw; x <= hw; x += (b & 1) ? 2 : 1) fsPx(cx + x, y, 1);
    }
    if (ring) {
        var rx = r * 1.9, ry = Math.max(2, r * 0.38);
        for (var a = 0; a < 64; a++) {
            var th = a / 64 * Math.PI * 2, x2 = cx + Math.cos(th) * rx, y2 = cy + Math.sin(th) * ry;
            var behind = Math.sin(th) < 0, inside = (x2 - cx) * (x2 - cx) + (y2 - cy) * (y2 - cy) < r * r;
            if (!(behind && inside)) fsPx(x2, y2, 1);
        }
    }
}
/* crescent moon */
function fsMoon(cx, cy, r) {
    fsEllipse(cx, cy, r, r, 1, true); fsEllipse(cx + r * 0.45, cy - r * 0.25, r * 0.85, r * 0.85, 0, true);
}
/* wireframe mountain ridge on the horizon (outline only, black behind so the sun sets behind it) */
function fsRidge(hy, peaks, scale) {
    for (var i = 0; i < peaks.length - 1; i++) {
        var x0 = peaks[i][0] * FS.W, x1 = peaks[i + 1][0] * FS.W, h0 = peaks[i][1] * scale, h1 = peaks[i + 1][1] * scale;
        for (var x = Math.floor(x0); x < x1; x++) { var hh = Math.round(h0 + (h1 - h0) * (x - x0) / Math.max(1, x1 - x0)); fsRect(x, hy - hh, 1, hh, 0); fsPx(x, hy - hh, 1); }
    }
}
/* palm tree silhouette: curved trunk from (x, baseY) up to the crown, five drooping fronds; dir = +1 leans right */
function fsPalm(x, baseY, h, dir, sway) {
    var top = null;
    for (var i = 0; i <= h; i++) { var px = x + dir * (i * i) / (h * 3.2) + (sway || 0) * i / h, py = baseY - i; fsRect(Math.round(px), Math.round(py), i < h * 0.4 ? 2 : 1, 1, 1); if (i % 3 === 0 && i > 1) fsPx(Math.round(px) + 1, Math.round(py), 0); top = [px, py]; }
    var fr = [[-1, -0.25], [-0.75, 0.3], [-0.1, 0.6], [0.55, 0.45], [1, -0.15], [0.3, -0.35]];
    for (var f = 0; f < fr.length; f++) {
        var L = h * 0.55, ex = top[0] + fr[f][0] * L, ey = top[1] + fr[f][1] * L * 0.8;
        var mx = (top[0] + ex) / 2, my = Math.min(top[1], ey) - h * 0.14, px0 = top[0], py0 = top[1];
        for (var k = 1; k <= 8; k++) {           /* solid frond: short line segments along a curve, thick near the crown */
            var u = k / 8, bx = (1 - u) * (1 - u) * top[0] + 2 * (1 - u) * u * mx + u * u * ex, by = (1 - u) * (1 - u) * top[1] + 2 * (1 - u) * u * my + u * u * ey;
            fsLine(px0, py0, bx, by, 1); if (k < 5) fsLine(px0, py0 + 1, bx, by + 1, 1);
            px0 = bx; py0 = by;
        }
    }
}
