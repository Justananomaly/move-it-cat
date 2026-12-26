/* SPOTLIGHT parameter pages (b5): the parameter you touch or turn is one big cat knob (or cat slider) with its name and a large
 * value; the page's eight parameters are a numbered strip of small cat knobs underneath, the space cat hovers on the left.
 *
 * The knob is a scalloped white disc with a cat face (nose + whiskers + eyes) and a short dark FOREHEAD LINE (half as long as in b7). The whole knob turns:
 * body, face and forehead line are drawn rotated by the parameter's position over a 270 degree sweep (7:30 -> 4:30, straight up =
 * the middle), so the line - and the face - point at the value. Rotated shapes are rendered per pixel from the shape itself (not by
 * rotating a bitmap) and cached per size and step. Drawing uses only fill_rect, so it works in the Schwung chain and standalone. */
var KNOB_STEPS = 48, KNOB_CACHE = {};
function kSeg(px, py, ax, ay, bx, by) {            /* distance from a point to a segment */
    var dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy, t = l2 ? ((px - ax) * dx + (py - ay) * dy) / l2 : 0;
    t = t < 0 ? 0 : (t > 1 ? 1 : t);
    var qx = ax + t * dx - px, qy = ay + t * dy - py; return Math.sqrt(qx * qx + qy * qy);
}
/* segments [ax, ay, bx, by, half-width] and dots [x, y, radius] in knob-local pixels (y down, origin = centre pixel); the face is
 * mirrored left / right by the "mirror" flag on a segment */
var KNOB_SHAPE = {
    25: { R: 12.45, L: 12, A: 1.6,
          seg: [[0, -10.0, 0, -7.6, 0.95],                                        /* forehead line = the position mark (half its b7 length) */
                [-1.3, 1.7, 1.3, 1.7, 0.85], [0, 1.7, 0, 3.0, 0.7],                /* nose */
                [3.7, 0.5, 7.9, -1.0, 0.62, 1], [3.7, 3.1, 8.1, 3.5, 0.62, 1]],   /* whiskers (mirrored) */
          dot: [] },
    17: { R: 8.45, L: 8, A: 0.9,
          seg: [[0, -6.5, 0, -4.9, 0.85],
                [-0.9, 1.1, 0.9, 1.1, 0.7], [0, 1.1, 0, 2.1, 0.55],
                [2.9, 0.4, 5.6, -0.6, 0.6, 1], [2.9, 2.5, 5.6, 2.9, 0.6, 1]],
          dot: [] },
    9:  { R: 4.45, L: 1, A: 0,
          seg: [[0, -3.0, 0, -1.95, 0.62]],
          dot: [[0, 1.9, 0.6]] }
};
function knobRuns(d, step) {
    var key = d * 100 + step, hit = KNOB_CACHE[key]; if (hit) return hit;
    var sh = KNOB_SHAPE[d], o = (d - 1) >> 1, phi = (-135 + 270 * step / (KNOB_STEPS - 1)) * Math.PI / 180, cs = Math.cos(phi), sn = Math.sin(phi), runs = [];
    for (var j = 0; j < d; j++) {
        var x0 = -1;
        for (var i = 0; i <= d; i++) {
            var lit = false;
            if (i < d) {
                var x = i - o, y = j - o, u = x * cs + y * sn, v = -x * sn + y * cs, r = Math.sqrt(u * u + v * v);
                var th = Math.atan2(v, u), edge = sh.R - sh.A * (0.5 - 0.5 * Math.cos(sh.L * th));
                lit = r <= edge;
                if (lit) {
                    for (var a = 0; a < sh.seg.length && lit; a++) {
                        var s = sh.seg[a];
                        if (kSeg(u, v, s[0], s[1], s[2], s[3]) <= s[4]) lit = false;
                        else if (s[5] && kSeg(u, v, -s[0], s[1], -s[2], s[3]) <= s[4]) lit = false;
                    }
                    for (var b = 0; b < sh.dot.length && lit; b++) { var q = sh.dot[b], dx = u - q[0], dy = v - q[1]; if (dx * dx + dy * dy <= q[2] * q[2]) lit = false; }
                }
            }
            if (lit && x0 < 0) x0 = i;
            else if (!lit && x0 >= 0) { runs.push(x0, j, i - x0); x0 = -1; }
        }
    }
    KNOB_CACHE[key] = runs; return runs;
}
function drawKnob(cx, cy, d, frac) {
    var step = Math.round((frac < 0 ? 0 : (frac > 1 ? 1 : frac)) * (KNOB_STEPS - 1)), runs = knobRuns(d, step), o = (d - 1) >> 1;
    for (var i = 0; i < runs.length; i += 3) fill_rect(cx - o + runs[i], cy - o + runs[i + 1], runs[i + 2], 1, 1);
}

/* cat-head slider for on / off switches: hollow track + lit cat head on the left = OFF, lit track + dark cat head on the right = ON */
var CS_TRACK = { xs: [9, 5, 3, [1, 0, 0, 0, 1], 2], l: [25, 15, 11, [5, 3, 2, 1, 1, 0, 0, 0, 0, 0, 1, 1, 2, 3, 5], 3] };
var CS_HEAD = {
    3: ["#.#", "###", ".#."],
    11: ["#.........#", "##.......##", "###########", "###########", "##oo###oo##", "##oo###oo##", "###########", "####oOo####", "###########", ".#########.", "..#######.."]
};
function drawCatSlider(x, y, on, size) {
    var T = CS_TRACK[size], w = T[0], h = T[1], t = T[2], ins = T[3], mg = T[4], j, i;
    for (j = 0; j < h; j++) fill_rect(x + ins[j], y + j, w - 2 * ins[j], 1, 1);
    if (!on) for (j = 1; j < h - 1; j++) fill_rect(x + ins[j] + 1, y + j, Math.max(0, w - 2 * ins[j] - 2), 1, 0);
    var tx = x + (on ? w - t - mg : mg), ty = y + ((h - t) >> 1), head = CS_HEAD[t];
    for (j = 0; j < head.length; j++) {
        var row = head[j], run = -1, col = -2;
        for (i = 0; i <= row.length; i++) {
            var ch = i < row.length ? row.charAt(i) : "", c = ch === "#" ? (on ? 0 : 1) : (ch === "o" || ch === "O" ? (on ? 1 : 0) : -1);
            if (c !== col || i === row.length) { if (run >= 0 && col >= 0) fill_rect(tx + run, ty + j, i - run, 1, col); run = i; col = c; }
        }
    }
}

/* large value text (Tamzen 10x20, 10 px capitals) */
function bigW(s) { return String(s).length * 10; }
function drawBig(x, y, s) {
    s = String(s).toUpperCase();
    for (var n = 0; n < s.length; n++) {
        var g = BIGF[s.charAt(n)] || BIGF["?"], px = x + n * 10;
        for (var r = 1; r < g.length; r++) {
            var dy = g[r][0], m = g[r][1], k = 0;
            while (k < 10) { if ((m >> (9 - k)) & 1) { var k0 = k; while (k < 10 && ((m >> (9 - k)) & 1)) k++; fill_rect(px + k0, y + dy, k - k0, 1, 1); } else k++; }
        }
    }
}
function wrapLines(s, maxW, maxLines) {                /* word wrap with the 5x7 host font; the last line is cut when it still does not fit */
    var words = String(s).split(" "), lines = [], cur = "";
    for (var i = 0; i < words.length; i++) {
        var t = cur ? cur + " " + words[i] : words[i];
        if (tw(t) <= maxW || !cur) cur = t; else { lines.push(cur); cur = words[i]; }
    }
    if (cur) lines.push(cur);
    while (lines.length > maxLines) { lines[maxLines - 1] += " " + lines.pop(); }
    for (var q = 0; q < lines.length; q++) while (tw(lines[q]) > maxW && lines[q].length > 1) lines[q] = lines[q].substr(0, lines[q].length - 1);
    return lines;
}
function isSwitch(d) { return !!d.e && d.o.length === 2 && d.o[0] === "Off"; }
function fmtBig(d, raw) {
    if (d.e) return String(raw).toUpperCase();
    var n = parseInt(raw, 10); if (isNaN(n)) return "--";
    if (d.k.indexOf("_pan") > 0) return n === 0 ? "CENTER" : (n < 0 ? "L " + (-n) : "R " + n);
    if (d.k === "gate" && n >= 2000) return "OPEN";
    if (d.u === "ms") return n >= 1000 ? (n / 1000).toFixed(1) + " S" : n + " MS";
    if (d.u === "st") return (n > 0 ? "+" : "") + n + " ST";
    if (d.u === "%") return n + "%";
    if (d.u === "bpm") return n + " BPM";
    return String(n);
}
function focusIndex(pg) {
    var f = ui.focus;
    if (f !== null && f !== undefined && pg.k[f] && DEF[pg.k[f]]) return f;
    for (var i = 0; i < 8; i++) if (pg.k[i] && DEF[pg.k[i]]) return i;
    return -1;
}
/* 3-letter knob tags (Schwung's 4x5 font, common/tinyfont_gen.js): 3 letters are at most 15 px, so eight of them fit the 16 px cells */
function tinyW(s) {
    s = String(s); var w = 0;
    for (var i = 0; i < s.length; i++) { var g = TINYF[s.charAt(i)] || TINYF["?"]; w += (i < s.length - 1) ? g[0] : g[1]; }
    return w;
}
function drawTiny(x, y, s, c) {
    s = String(s); var px = x;
    for (var n = 0; n < s.length; n++) {
        var g = TINYF[s.charAt(n)] || TINYF["?"];
        for (var r = 0; r < 5; r++) {
            var m = g[2 + r], k = 0;
            while (k < g[1]) { if ((m >> k) & 1) { var k0 = k; while (k < g[1] && ((m >> k) & 1)) k++; fill_rect(px + k0, y + r, k - k0, 1, c); } else k++; }
        }
        px += g[0];
    }
}
/* Tag positions: each tag sits under its own knob (16 px cells), then neighbours are nudged apart until at least `gap` px separate
 * any two tags - a gap of 1 px is the same as the gap between letters and the tags would read as one long word. 3 px leaves room for the
 * inverted box of the selected tag (1 px each side) with a clear pixel to the next tag; when a row is too tight for that (all wide tags) 2 px is used. */
function tagLayoutGap(tags, gap) {
    var n = tags.length, w = [], x = [], i, pass;
    for (i = 0; i < n; i++) { w[i] = tags[i] ? tinyW(tags[i]) : 0; x[i] = 16 * i + ((16 - w[i]) >> 1); }
    for (pass = 0; pass < 8; pass++) for (i = 1; i < n; i++) {
        if (!w[i] || !w[i - 1]) continue;
        var need = x[i - 1] + w[i - 1] + gap - x[i];
        if (need > 0) { x[i] += (need + 1) >> 1; x[i - 1] -= need >> 1; }
    }
    for (i = 0; i < n; i++) x[i] = clampi(x[i], 0, 128 - w[i]);
    return { x: x, w: w };
}
function tagLayout(tags) {
    var L = tagLayoutGap(tags, 3), i, ok = true;
    for (i = 0; i < tags.length; i++) {
        if (!tags[i]) continue;
        if (Math.abs(L.x[i] + L.w[i] / 2 - (16 * i + 8)) > 5.5) ok = false;
        if (i && tags[i - 1] && L.x[i] - (L.x[i - 1] + L.w[i - 1]) < 3) ok = false;
    }
    return ok ? L : tagLayoutGap(tags, 2);
}
/* the small cat head in the title bar (dark on the light bar; the eyes stay light) - the space cat lives on the full-screen pages and in
 * the web UI; the settings pages give his column to the knob tags */
var TITLE_CAT = ["#.....#", "##...##", "#######", "#o###o#", "#######", "#######", ".#####."];
function drawTitleCat(x, y) {
    for (var j = 0; j < 7; j++) { var row = TITLE_CAT[j], i = 0; while (i < 7) { if (row.charAt(i) === "#") { var i0 = i; while (i < 7 && row.charAt(i) === "#") i++; fill_rect(x + i0, y + j, i - i0, 1, 0); } else i++; } }
}
/* Spotlight page (b7): the touched / turned parameter is one big cat knob + name + large value across the full width; the eight
 * parameters are a strip of small cat knobs with their 3-letter tags, the selected tag inverted */
var SP_X = 33, SP_W = 93;
function drawSpotlight(pg) {
    var fi = focusIndex(pg); if (fi < 0) return;
    var d = DEF[pg.k[fi]], raw = gp(pg.k[fi]), frac = clampi(norm(d, raw), 0, 1), sw = isSwitch(d), on = sw && String(raw) !== "Off" && String(raw) !== "0";
    if (sw) drawCatSlider(3, 17, on, "l"); else drawKnob(15, 24, 25, frac);
    var name = wrapLines(d.n.toUpperCase(), SP_W, 2), val = fmtBig(d, raw), vy = name.length === 1 ? 24 : 29, i;
    for (i = 0; i < name.length; i++) txt(SP_X, name.length === 1 ? 12 : 11 + i * 8, name[i]);
    if (bigW(val) <= SP_W) drawBig(SP_X, vy, val);
    else { var vl = wrapLines(val, SP_W, name.length === 1 ? 3 : 2); for (i = 0; i < vl.length; i++) txt(SP_X, (name.length === 1 ? 22 : 29) + i * 8, vl[i]); }
    fill_rect(2, 40, 124, 1, 1);
    var tags = [], lay;
    for (i = 0; i < 8; i++) { var kk = pg.k[i]; tags.push(kk && DEF[kk] ? (DEF[kk].t || String(DEF[kk].s).substr(0, 3)) : ""); }
    lay = tagLayout(tags);
    for (i = 0; i < 8; i++) {
        var k = pg.k[i]; if (!k || !DEF[k]) continue;
        var dd = DEF[k], rr = gp(k), cx = 8 + 16 * i;
        if (isSwitch(dd)) drawCatSlider(cx - 4, 44, String(rr) !== "Off" && String(rr) !== "0", "xs");
        else drawKnob(cx, 46, 9, clampi(norm(dd, rr), 0, 1));
        if (i === fi) {                                   /* the selected tag: an inverted box with its four corner pixels cut off */
                var hx = Math.max(0, lay.x[i] - 1), hw = Math.min(128, lay.x[i] + lay.w[i] + 1) - hx;
                fill_rect(hx, 53, hw, 9, 1); fill_rect(hx, 53, 1, 1, 0); fill_rect(hx + hw - 1, 53, 1, 1, 0); fill_rect(hx, 61, 1, 1, 0); fill_rect(hx + hw - 1, 61, 1, 1, 0);
                drawTiny(lay.x[i], 55, tags[i], 0); } else drawTiny(lay.x[i], 55, tags[i], 1);
    }
}
