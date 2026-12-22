/* CONTROL PAGES: the designed Move it, Cat! / Play it, Cat! knob pages (space cat + 4x2 cells: label, value, bar), drawn as Schwung
 * as_page canvases so the level's knobs stay live underneath. CTL_LEVELS (generated) lists [key, title, knobKeys] per level. */
var CTL_DEF = {}; for (var ci = 0; ci < P_DEFS.length; ci++) CTL_DEF[P_DEFS[ci].k] = P_DEFS[ci];
var CTL_SEEN = {};
function ctlRaw(d, v) {                       /* host may give an enum label, an index, or a number */
    if (v === undefined || v === null || v === "") return null;
    if (d.e) { if (d.o.indexOf(String(v)) >= 0) return String(v); var i = parseInt(v, 10); return (i >= 0 && i < d.o.length) ? d.o[i] : String(v); }
    var n = Number(v); return isFinite(n) ? Math.round(n) : null;
}
function ctlNorm(d, r) {
    if (r === null) return 0;
    if (d.e) { var i = d.o.indexOf(r); return d.o.length > 1 && i >= 0 ? i / (d.o.length - 1) : 0; }
    return Math.max(0, Math.min(1, (r - d.lo) / (d.hi - d.lo)));
}
function ctlFmt(d, r) {
    if (r === null) return "--";
    if (d.e) { var i = d.o.indexOf(r); if (d.so && i >= 0) return d.so[i]; var s = String(r).toUpperCase(); return s.length > 5 ? s.substr(0, 5) : s; }
    if (d.u === "ms") return r >= 1000 ? (r / 1000).toFixed(1) + "S" : String(r);
    if (d.u === "st") return (r > 0 ? "+" : "") + r;
    if (d.k.indexOf("_pan") > 0) return r === 0 ? "C" : (r < 0 ? "L" + (-r) : "R" + r);
    return String(r);
}
function ctlDraw(now, v, lv) {
    var W = FS.W, H = FS.H, S = SPR.MINI, keys = lv[2], seen = CTL_SEEN[lv[0]] = CTL_SEEN[lv[0]] || {};
    var top = H >= 60 ? 9 : 0;                /* a full 64-px screen gets our own title bar; in the chain the host draws the header */
    if (top) { fsRect(0, 0, W, 8, 1); fsText(2, 2, lv[1], 0); }
    var body = H - top, ch = Math.floor(body / 2), x0 = Math.max(S.w + 1, W - 4 * 25 + 1);
    fsSprite(S, fsBlink(now) ? "blink" : "norm", Math.floor((x0 - S.w) / 2), top + Math.floor((body - S.h) / 2), true);
    for (var i = 0; i < 8 && i < keys.length; i++) {
        var d = CTL_DEF[keys[i]]; if (!d) continue;
        var r = ctlRaw(d, v[keys[i]]), x = x0 + (i % 4) * 25, y = top + (i < 4 ? 0 : ch);
        if (seen[keys[i]] !== undefined && seen[keys[i]] !== r) seen["@" + keys[i]] = now;     /* turned: highlight the cell briefly */
        seen[keys[i]] = r;
        var hl = now - (seen["@" + keys[i]] || -1e9) < 1200, c = hl ? 0 : 1;
        if (hl) fsRect(x - 1, y, 25, ch - 1, 1);
        fsText(x, y + 1, d.s, c);
        fsText(x, y + 8, ctlFmt(d, r), c);
        var by = y + ch - 5; fsRect(x, by + 1, 23, 1, c);
        var w = Math.round(ctlNorm(d, r) * 23); if (w > 0) fsRect(x, by, w, 3, c);
    }
}
for (var li = 0; li < CTL_LEVELS.length; li++) (function (lv) {
    fsRegisterPage(lv[0], function (now, v) { ctlDraw(now, v, lv); }, lv[0], CTL_MOD, lv[2], CTL_SIG, CTL_OTHER, lv[1]);
})(CTL_LEVELS[li]);
