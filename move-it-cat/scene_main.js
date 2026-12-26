/* Move it, Cat! - SPACE CAT pages: four fixed space-cat / synthwave designs (the helmet cat and his collar exactly as before).
 * None of them follow the music - the only motion is slow ambient drift - and none of them show any controls or text.
 *   1 ZERO-G       the cat floating in zero-g between a banded gas giant and a ringed planet, a shooting star now and then
 *   2 SUNSET GRID  the big close-up cat on the horizon, striped sun behind a wireframe ridge, endless neon grid
 *   3 MIXTAPE      a compact cassette (1.59 : 1, corner screws, paper label with sunset stripes, window, head section) whose two hubs are spinning space-cat heads in round helmets;
 *                  the wound tape moves from one reel to the other and the tape runs along the bottom
 *   4 WARP SPEED   the cat flying head-on through hyperspace, star streaks rushing past */
/* MS_KITS: generated into common/names_gen.js by tools/gen.py */
var MS_RIDGE = [[0, 1], [0.07, 6], [0.15, 3], [0.24, 9], [0.33, 4], [0.40, 7], [0.48, 2], [0.56, 8], [0.64, 3], [0.73, 10], [0.82, 4], [0.91, 7], [1, 2]];
function msFrame(now) { return fsBlink(now) ? "blink" : "norm"; }
/* 1 - ZERO-G */
function mcScene1(now, v) {
    var W = FS.W, H = FS.H, t = now / 1000, S = SPR.MINI;
    fsStarField(t, H - 1, 100);
    fsShootingStar(now, 7300, H * 0.5, 3);
    fsPlanet(Math.round(W * 0.10), Math.round(H * 1.02), Math.round(H * 0.62), 5, false);          /* gas giant rising from the corner */
    fsPlanet(Math.round(W * 0.86), Math.round(H * 0.26), Math.max(5, Math.round(H * 0.13)), 2, true);   /* small ringed planet */
    var x = Math.round(W * 0.52 - S.w / 2 + Math.sin(t * 0.37) * 7), y = Math.round(H * 0.50 - S.h / 2 + Math.sin(t * 0.61) * 3);
    fsSprite(S, msFrame(now), x, y, true);
    /* a tiny jet-pack puff under the collar, drifting away */
    for (var i = 0; i < 3; i++) { var ph = ((t * 0.8 + i / 3) % 1), px = x + S.w / 2 - 2 - ph * 6, py = y + S.h + 1 + ph * 5; if (py < H) fsPx(px, py, 1); }
}
/* 2 - SUNSET GRID */
function mcScene2(now, v) {
    var W = FS.W, H = FS.H, t = now / 1000, S = SPR.BIG;
    var hy = Math.round(H * 0.56);
    fsStarField(t, hy - 2, 70);
    var sunX = Math.round(W * 0.74), sunR = Math.round(H * 0.30);
    fsSun(sunX, hy - 1, sunR, t * 1.2);
    fsRidge(hy, MS_RIDGE, H / 64);
    fsGrid(0, W, hy, H, t * 0.6);
    var x = Math.round(W * 0.08), y = H - S.h + 1;
    fsSprite(S, msFrame(now), x, y, true);
}
/* 3 - MIXTAPE: a compact cassette whose two hubs are space-cat heads in round helmets (no collar), spinning while the tape runs */
function msTri(px, py, ax, ay, bx, by, cx, cy) {
    var d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by), d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy), d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay);
    return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
}
/* one helmet-cat reel: every pixel is sampled in the head's own rotating frame, so the whole head + helmet turns as one piece */
function msCatReel(cx, cy, r, ang) {
    var ca = Math.cos(-ang), sa = Math.sin(-ang), R = Math.ceil(r) + 1;
    for (var j = -R; j <= R; j++) for (var i = -R; i <= R; i++) {
        var d = Math.sqrt(i * i + j * j); if (d > r + 0.35) continue;
        var u = (i * ca - j * sa) / r, w = (i * sa + j * ca) / r, c = 0;       /* local coords, -1..1, up = -w */
        if (d > r - 1.05) c = 1;                                                  /* helmet: a full circle */
        else {
            var hu = u / 0.60, hw = (w - 0.18) / 0.48, head = hu * hu + hw * hw <= 1;
            var ear = msTri(u, w, -0.58, -0.05, -0.18, -0.20, -0.44, -0.62) || msTri(u, w, 0.58, -0.05, 0.18, -0.20, 0.44, -0.62);
            if (head || ear) {
                c = 1;
                var eL = (u + 0.25) * (u + 0.25) + (w - 0.10) * (w - 0.10), eR = (u - 0.25) * (u - 0.25) + (w - 0.10) * (w - 0.10);
                if (eL < 0.016 || eR < 0.016) c = 0;                              /* eyes */
                if (Math.abs(w - 0.36) < 0.07 && Math.abs(u) < 0.17 && Math.abs(Math.abs(u) - 0.09) < 0.07) c = 0;   /* the little "w" mouth */
            }
            else if (u < -0.35 && w < -0.35 && Math.abs(u * u + w * w - 0.56) < 0.07) c = 1;                   /* glint on the visor */
        }
        fsPx(cx + i, cy + j, c);
    }
}
/* a reel of wound tape: an outer wind plus a checker pattern (a 1-bit grey) between the helmet hub and the edge */
function msPack(cx, cy, rp, rh) {
    var R = Math.ceil(rp) + 1;
    for (var j = -R; j <= R; j++) for (var i = -R; i <= R; i++) {
        var d = Math.sqrt(i * i + j * j);
        if (d > rp + 0.35) continue;
        if (d > rp - 0.75) fsPx(cx + i, cy + j, 1);
        else if (d > rh + 1.6 && ((i + j) & 1) === 0) fsPx(cx + i, cy + j, 1);
    }
}
function mcScene3(now, v) {
    var W = FS.W, H = FS.H, t = now / 1000;
    var hy = Math.round(H * 0.62);
    fsStarField(t, hy - 2, 60);
    fsShootingStar(now, 9100, H * 0.4, 11);
    fsGrid(0, W, hy, H, t * 0.5);
    /* a real compact cassette is 1.59 times as wide as it is tall: body, corner screws, paper label with sunset stripes, window with two
       reels of wound tape, writing lines, and the trapezoid head section with its capstan holes. Everything is placed from the body height. */
    var ch = Math.max(20, Math.min(H - 2, Math.round((W - 8) / 1.59))), cw = Math.round(ch * 1.59), s = ch / 62;
    var x0 = Math.round((W - cw) / 2), y0 = Math.round((H - ch) / 2);
    function q(n) { return Math.max(1, Math.round(n * s)); }
    /* body */
    fsRect(x0, y0, cw, ch, 0);
    fsRect(x0 + 2, y0, cw - 4, 1, 1); fsRect(x0 + 2, y0 + ch - 1, cw - 4, 1, 1); fsRect(x0, y0 + 2, 1, ch - 4, 1); fsRect(x0 + cw - 1, y0 + 2, 1, ch - 4, 1);
    fsPx(x0 + 1, y0 + 1, 1); fsPx(x0 + cw - 2, y0 + 1, 1); fsPx(x0 + 1, y0 + ch - 2, 1); fsPx(x0 + cw - 2, y0 + ch - 2, 1);
    if (s > 0.55) for (var sc = 0; sc < 4; sc++) {                           /* four corner screws: a small ring with a dark centre */
        var sx = (sc & 1) ? x0 + cw - 1 - q(5) : x0 + q(5), sy = (sc & 2) ? y0 + ch - 1 - q(5) : y0 + q(5);
        fsEllipse(sx, sy, 1.5, 1.5, 1, true); fsPx(sx, sy, 0);
    }
    /* label: white paper, rounded corners, two sunset stripes along its top */
    var lx = x0 + q(9), lw = cw - 2 * q(9), ly = y0 + q(3), lh = q(46);
    fsRect(lx, ly, lw, lh, 1);
    fsPx(lx, ly, 0); fsPx(lx + lw - 1, ly, 0); fsPx(lx, ly + lh - 1, 0); fsPx(lx + lw - 1, ly + lh - 1, 0);
    fsRect(lx + q(3), ly + q(2), lw - 2 * q(3), 1, 0);
    fsRect(lx + q(3), ly + q(4), Math.round((lw - 2 * q(3)) * 0.72), Math.max(1, q(2)), 0);
    /* window with the two reels */
    var wh = q(27), ww = Math.round(lw * 0.80), wx = lx + Math.round((lw - ww) / 2), wy = ly + q(9);
    fsRect(wx, wy, ww, wh, 0);
    fsPx(wx, wy, 1); fsPx(wx + ww - 1, wy, 1); fsPx(wx, wy + wh - 1, 1); fsPx(wx + ww - 1, wy + wh - 1, 1);
    var pmax = wh / 2 - 1, rh = Math.max(3, Math.round(pmax * 0.60)), pmin = rh + 1.5;
    var ry = wy + Math.floor(wh / 2), rxL = wx + Math.round(ww * 0.26), rxR = wx + ww - 1 - Math.round(ww * 0.26);
    /* the tape moves from one reel to the other over about 90 s, so the two packs trade size (tape area is conserved) and the smaller one turns faster */
    var u = 0.5 + 0.5 * Math.sin(t * 0.07), k2 = pmax * pmax - pmin * pmin;
    var pL = Math.sqrt(pmin * pmin + k2 * (1 - u)), pR = Math.sqrt(pmin * pmin + k2 * u);
    msPack(rxL, ry, pL, rh); msPack(rxR, ry, pR, rh);
    msCatReel(rxL, ry, rh, t * 2.2 * pmax / pL); msCatReel(rxR, ry, rh, t * 2.2 * pmax / pR + 0.9);
    /* the tape runs along the bottom from the lower side of one pack to the other; its dashes crawl so it is clearly running */
    var tx0 = rxL, ty0 = ry + Math.round(pL), tx1 = rxR, ty1 = ry + Math.round(pR);
    for (var xx = tx0; xx <= tx1; xx++) {
        var yy = Math.round(ty0 + (ty1 - ty0) * (xx - tx0) / Math.max(1, tx1 - tx0));
        if (((xx - Math.floor(t * 14)) % 5 + 5) % 5 < 3) fsPx(xx, yy, 1);
    }
    /* writing lines under the window */
    var wl = ly + lh - q(4);
    fsRect(lx + q(3), wl - q(3), lw - 2 * q(3), 1, 0); fsRect(lx + q(3), wl, Math.round((lw - 2 * q(3)) * 0.55), 1, 0);
    /* head section: the trapezoid at the bottom with its two capstan holes, the head opening and the tape across the front */
    var ty = y0 + ch - q(11), xl = x0 + Math.round(cw * 0.17), xr = x0 + cw - 1 - Math.round(cw * 0.17), inset = q(4);
    fsRect(xl, ty, xr - xl + 1, 1, 1);
    fsLine(xl, ty, xl + inset, y0 + ch - 2, 1); fsLine(xr, ty, xr - inset, y0 + ch - 2, 1);
    var hcx = Math.round((xl + xr) / 2), hr = Math.max(1.5, 2 * s);
    fsEllipse(xl + q(9), ty + q(6), hr, hr, 1, false); fsEllipse(xr - q(9), ty + q(6), hr, hr, 1, false);
    fsRect(hcx - q(7), ty + q(2), q(14), 1, 1); fsRect(hcx - q(7), ty + q(2), 1, q(4), 1); fsRect(hcx + q(7) - 1, ty + q(2), 1, q(4), 1);
    for (var tz = xl + q(14); tz <= xr - q(14); tz += 2) fsPx(tz, y0 + ch - q(4), 1);
}
/* 4 - WARP SPEED */
var MS_WARP = [];
for (var mi = 0; mi < 36; mi++) { var hs = Math.sin(mi * 12.9898) * 43758.5453; MS_WARP.push([mi / 36 * Math.PI * 2 + 0.09, hs - Math.floor(hs)]); }
function mcScene4(now, v) {
    var W = FS.W, H = FS.H, t = now / 1000, S = SPR.MINI;
    var cx = W / 2, cy = H / 2;
    fsStarField(t * 0.5, H - 1, 35);
    for (var i = 0; i < MS_WARP.length; i++) {
        var a = MS_WARP[i][0], p = (MS_WARP[i][1] + t * 0.35) % 1, ca = Math.cos(a), sa = Math.sin(a) * 0.62;
        var r0 = 14 + p * p * W * 0.62, r1 = r0 + 1 + p * p * 16;
        fsLine(cx + ca * r0, cy + sa * r0, cx + ca * r1, cy + sa * r1, 1);
    }
    var x = Math.round(cx - S.w / 2 + Math.sin(t * 0.9) * 1.5), y = Math.round(cy - S.h / 2 + Math.sin(t * 1.3) * 1.2);
    fsSprite(S, msFrame(now), x, y, true);
}
var MC_SCENES = [mcScene1, mcScene2, mcScene3, mcScene4];
