/* Move it, Cat! - SPACE CAT pages: four fixed space-cat / synthwave designs (the helmet cat and his collar exactly as before).
 * None of them follow the music - the only motion is slow ambient drift - and none of them show any controls or text.
 *   1 ZERO-G       the cat floating in zero-g between a banded gas giant and a ringed planet, a shooting star now and then
 *   2 SUNSET GRID  the big close-up cat on the horizon, striped sun behind a wireframe ridge, endless neon grid
 *   3 MIXTAPE      a synthwave cassette whose reels are two spinning space-cat heads in round helmets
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
/* 3 - MIXTAPE: a synthwave cassette whose two reels are space-cat heads in round helmets (no collar), spinning at play speed */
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
function mcScene3(now, v) {
    var W = FS.W, H = FS.H, t = now / 1000;
    var hy = Math.round(H * 0.62);
    fsStarField(t, hy - 2, 60);
    fsShootingStar(now, 9100, H * 0.4, 11);
    fsGrid(0, W, hy, H, t * 0.5);
    /* cassette body, centred, as big as the screen allows */
    var ch = Math.min(H - 4, Math.round((W - 14) * 0.42)), cw = Math.round(ch / 0.42), x0 = Math.round(W / 2 - cw / 2);
    var y0 = H - ch - 2 - Math.round(Math.sin(t * 0.8) * 0.6);
    fsRect(x0, y0, cw, ch, 0);
    fsRect(x0 + 2, y0, cw - 4, 1, 1); fsRect(x0 + 2, y0 + ch - 1, cw - 4, 1, 1); fsRect(x0, y0 + 2, 1, ch - 4, 1); fsRect(x0 + cw - 1, y0 + 2, 1, ch - 4, 1);
    fsPx(x0 + 1, y0 + 1, 1); fsPx(x0 + cw - 2, y0 + 1, 1); fsPx(x0 + 1, y0 + ch - 2, 1); fsPx(x0 + cw - 2, y0 + ch - 2, 1);
    fsPx(x0 + 3, y0 + 3, 1); fsPx(x0 + cw - 4, y0 + 3, 1);              /* screws */
    /* label with synthwave sun stripes along its top */
    var lx = x0 + 5, ly = y0 + 3, lw = cw - 10, lh = Math.round(ch * 0.70);
    fsRect(lx, ly, lw, 1, 1); fsRect(lx, ly + lh, lw, 1, 1); fsRect(lx, ly, 1, lh, 1); fsRect(lx + lw - 1, ly, 1, lh, 1);
    for (var st = 0; st < 2; st++) fsRect(lx + 2 + st * 3, ly + 2 + st * 2, lw - 4 - st * 6, 1, 1);
    /* window: the two reels are spinning helmet-cat heads, centred exactly where the reel hubs sit, tape running between them */
    var wh = lh - 6, wy = ly + 5, ww = Math.round(lw * 0.70), wx = Math.round(x0 + cw / 2 - ww / 2);
    fsRect(wx, wy, ww, wh, 0); fsRect(wx, wy, ww, 1, 1); fsRect(wx, wy + wh - 1, ww, 1, 1); fsRect(wx, wy, 1, wh, 1); fsRect(wx + ww - 1, wy, 1, wh, 1);
    var rr = Math.max(3, Math.floor(wh / 2) - 1.5), ry = wy + Math.floor(wh / 2), ang = t * 2.6;
    var rxL = wx + Math.round(ww * 0.25), rxR = wx + ww - 1 - Math.round(ww * 0.25);
    fsLine(rxL, ry + rr, rxR, ry + rr, 1);
    msCatReel(rxL, ry, rr, ang); msCatReel(rxR, ry, rr, ang + 0.9);
    /* the head-access bay at the bottom, with its two little holes */
    var by = y0 + ch - Math.max(4, Math.round(ch * 0.20)), bw = Math.round(cw * 0.56), bx = Math.round(x0 + cw / 2 - bw / 2);
    if (by > ly + lh + 1) {
        fsLine(bx, y0 + ch - 1, bx + 3, by, 1); fsLine(bx + bw, y0 + ch - 1, bx + bw - 3, by, 1); fsLine(bx + 3, by, bx + bw - 3, by, 1);
        fsRect(bx + Math.round(bw * 0.3), by + 2, 2, 1, 1); fsRect(bx + Math.round(bw * 0.7) - 2, by + 2, 2, 1, 1);
    }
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
