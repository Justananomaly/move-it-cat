/* galaxy_paint.js - the Galaxy Meow scene of the Space Cat Visualizer, painted once onto a 2D canvas (no 3D, no animation).
 * It is NOT part of the web page any more: tools/make_backdrop.py runs it in headless Chromium and saves the picture as tools/backdrop.webp,
 * which tools/webui.py embeds into every web_ui.html as the still background. Normal builds need no browser (the .webp is in the repository). */
function clamp(x, a, b) { return x < a ? a : (x > b ? b : x); }
function paintGalaxy(cv, W, H, BG) {
  var CY = [26, 230, 255], VI = [148, 82, 255], PK = [255, 56, 209], WH = [255, 255, 255];
  function rng(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function mixc(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
  function rgba(c, a) { return "rgba(" + (c[0] | 0) + "," + (c[1] | 0) + "," + (c[2] | 0) + "," + a + ")"; }
  function grad(t) { t = clamp(t, 0, 1); return t < 0.5 ? mixc(CY, VI, t * 2) : mixc(VI, PK, (t - 0.5) * 2); }
  var SPR = {};
  function sprite(c) {                              /* one soft glow disc per quantised colour, drawn scaled (the same profile the per-star gradients had) */
    var key = ((c[0] >> 4) << 8) | ((c[1] >> 4) << 4) | (c[2] >> 4), s = SPR[key]; if (s) return s;
    s = document.createElement("canvas"); s.width = s.height = 64; var g = s.getContext("2d"), q = g.createRadialGradient(32, 32, 0, 32, 32, 32), cc = [(c[0] >> 4) * 17, (c[1] >> 4) * 17, (c[2] >> 4) * 17];
    q.addColorStop(0, rgba(cc, 1)); q.addColorStop(0.35, rgba(cc, 0.42)); q.addColorStop(1, rgba(cc, 0)); g.fillStyle = q; g.fillRect(0, 0, 64, 64); SPR[key] = s; return s;
  }
  function glow(g, x, y, r, c, a) { g.globalAlpha = a > 1 ? 1 : a; g.drawImage(sprite(c), x - r, y - r, 2 * r, 2 * r); g.globalAlpha = 1; }
  function sparkle(g, x, y, L, rot, c, a) {
    g.save(); g.translate(x, y); g.rotate(rot); g.fillStyle = rgba(c, a);
    for (var k = 0; k < 2; k++) { g.beginPath(); if (k) { g.moveTo(0, -L); g.quadraticCurveTo(L * 0.07, 0, 0, L); g.quadraticCurveTo(-L * 0.07, 0, 0, -L); } else { g.moveTo(-L, 0); g.quadraticCurveTo(0, -L * 0.07, L, 0); g.quadraticCurveTo(0, L * 0.07, -L, 0); } g.fill(); }
    g.restore(); glow(g, x, y, L * 0.55, c, a * 0.5);
  }
  function cloud(w, h, seed) {                     /* soft fractal noise -> a white cloud with alpha (the visualizer's nebula textures) */
    var c = document.createElement("canvas"); c.width = w; c.height = h; var g = c.getContext("2d"), im = g.createImageData(w, h), r = rng(seed), N = 64, T = [];
    for (var i = 0; i < N * N; i++) T.push(r());
    function lat(x, y) { return T[((y & (N - 1)) * N) + (x & (N - 1))]; }
    function sm(t) { return t * t * (3 - 2 * t); }
    function noise(x, y) { var xi = Math.floor(x), yi = Math.floor(y), fx = sm(x - xi), fy = sm(y - yi); var a = lat(xi, yi), b = lat(xi + 1, yi), c2 = lat(xi, yi + 1), d = lat(xi + 1, yi + 1); return a + (b - a) * fx + (c2 - a) * fy + (a - b - c2 + d) * fx * fy; }
    for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
      var n = 0, amp = 0.5, f = 1 / 40; for (var o = 0; o < 5; o++) { n += noise(x * f, y * f) * amp; f *= 2; amp *= 0.5; }
      var a2 = clamp((n - 0.36) * 2.4, 0, 1), p = (y * w + x) * 4; im.data[p] = im.data[p + 1] = im.data[p + 2] = 255; im.data[p + 3] = Math.round(Math.pow(a2, 1.4) * 255);
    }
    g.putImageData(im, 0, 0); return c;
  }
  function tint(src, c) { var o = document.createElement("canvas"); o.width = src.width; o.height = src.height; var g = o.getContext("2d"); g.fillStyle = rgba(c, 1); g.fillRect(0, 0, o.width, o.height); g.globalCompositeOperation = "destination-in"; g.drawImage(src, 0, 0); return o; }
  var clouds = null, g, cx, cy;
  cv.width = W; cv.height = H;
  g = cv.getContext("2d"); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = "#000"; g.fillRect(0, 0, W, H);
    var rnd = rng(20261225), sc = clamp(W / 1920 * 1.2, 0.26, 1), i; cx = W * 0.5; cy = H * GAL_Y;
    /* 1. the background: nebula + faint stars at 60 % brightness */
    if (!clouds) clouds = [tint(cloud(256, 144, 11), mixc(VI, PK, 0.3)), tint(cloud(256, 144, 29), mixc(CY, VI, 0.35))];
    g.globalCompositeOperation = "lighter"; g.imageSmoothingEnabled = true;
    g.globalAlpha = 0.42 * BG; g.drawImage(clouds[0], 0, 0, W, H); g.globalAlpha = 0.27 * BG; g.drawImage(clouds[1], -W * 0.08, H * 0.05, W * 1.16, H * 1.0); g.globalAlpha = 1;
    var ns = Math.min(1300, Math.round(W * H / 1900));
    for (i = 0; i < ns; i++) {
      var x = rnd() * W, y = rnd() * H, d = [1, 0.6, 0.3][i % 3], big = rnd() < 0.04, a = (0.25 + 0.6 * d) * (0.55 + 0.45 * rnd()), sz = (1.1 + 1.8 * d + (big ? 2.2 : 0)) * Math.max(0.8, sc);
      glow(g, x, y, sz * 2.4, mixc(WH, CY, 0.2), a * 0.9 * BG);
      if (big) sparkle(g, x, y, 5 + 5 * rnd(), 0, WH, 0.5 * BG);
    }
    glow(g, cx, cy, 760 * sc, VI, 0.2 * BG); glow(g, cx, cy, 980 * sc, mixc(VI, PK, 0.5), 0.06 * BG);                       /* the atmosphere around the galaxy belongs to the background: 60 % */
    /* 2. dark dust lanes trail each arm (they darken the background under the galaxy: more contrast = more pop) */
    var tilt = -0.22, ct = Math.cos(tilt), st = Math.sin(tilt), rot = 0.6, NG = 7000;
    g.globalCompositeOperation = "source-over";
    for (i = 0; i < 180; i++) {
      var arm = i % 3, rr = 0.14 + Math.floor(i / 3) / 60 * 0.8, aa = arm * 2 * Math.PI / 3 + rr * 4.6 - 0.32 + rot, px = Math.cos(aa) * rr * 780 * sc, py = Math.sin(aa) * rr * 780 * sc * 0.46;
      glow(g, cx + px * ct - py * st, cy + px * st + py * ct, 70 * (1 - rr * 0.5) * sc, [3, 0, 8], 0.3);
    }
    /* 3. the galaxy on its own layer: halo, 3 spiral arms (cyan core -> violet -> pink rim) with bright pin-point cores, hot core, clusters, sparkles */
    var gc = document.createElement("canvas"); gc.width = cv.width; gc.height = cv.height; var q = gc.getContext("2d"); q.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0); q.globalCompositeOperation = "lighter";
    for (i = 0; i < NG; i++) {
      var arm2 = i % 3, rad = Math.pow(rnd(), 0.75) * 0.97 + 0.03, scat = (rnd() + rnd() + rnd() - 1.5) * 0.45 * (1.1 - rad * 0.5), a0 = arm2 * 2 * Math.PI / 3 + rad * 4.6 + scat + rot;
      var sx = Math.cos(a0) * rad * 780 * sc, sy = Math.sin(a0) * rad * 780 * sc * 0.46, size = (2 + rnd() * 4.5) * sc * 0.5, X = cx + sx * ct - sy * st, Y = cy + sx * st + sy * ct, c = grad(rad);
      glow(q, X, Y, size * 3.1 + 1.5, c, 0.36);
      if (i % 2 === 0) glow(q, X, Y, size * 1.3 + 0.8, mixc(c, WH, 0.6), 0.7);                     /* the pin-point cores that make the arms sparkle */
    }
    glow(q, cx, cy, 210 * sc, mixc(CY, WH, 0.5), 0.8); glow(q, cx, cy, 80 * sc, WH, 0.7);
    for (i = 0; i < 6; i++) {
      var r2 = 0.32 + 0.1 * i, a2 = (i % 3) * 2 * Math.PI / 3 + r2 * 4.6 + rot, qx = Math.cos(a2) * r2 * 780 * sc, qy = Math.sin(a2) * r2 * 780 * sc * 0.46, X2 = cx + qx * ct - qy * st, Y2 = cy + qx * st + qy * ct;
      glow(q, X2, Y2, 24 * sc + 6, mixc(grad(r2), WH, 0.5), 0.85); sparkle(q, X2, Y2, 18 * sc + 6, Math.PI / 4, WH, 0.7);
    }
    var FS = [[-640, -330], [700, -280], [-560, 330], [610, 360], [120, -430]];
    for (i = 0; i < 5; i++) sparkle(q, cx + FS[i][0] * sc, cy + FS[i][1] * sc, (10 + 6 * rnd()) * Math.max(sc, 0.5) + 4, Math.PI / 4 * (i & 1), WH, 0.6);
    sparkle(q, cx, cy, 120 * sc, 0, mixc(CY, WH, 0.6), 0.34); sparkle(q, cx, cy, 75 * sc, Math.PI / 4, WH, 0.24);
    g.globalCompositeOperation = "lighter"; g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(gc, 0, 0);
    /* bloom: the galaxy shrunk and stretched back (bilinear = a blur), twice at two scales */
    var bw = Math.max(8, Math.round(cv.width / 6)), bh = Math.max(8, Math.round(cv.height / 6)), sm = document.createElement("canvas"); sm.width = bw; sm.height = bh; var sg = sm.getContext("2d");
    sg.drawImage(gc, 0, 0, bw, bh); g.imageSmoothingQuality = "high"; g.globalAlpha = 0.5; g.drawImage(sm, 0, 0, cv.width, cv.height);
    var bw2 = Math.max(6, Math.round(cv.width / 16)), bh2 = Math.max(6, Math.round(cv.height / 16)); sm.width = bw2; sm.height = bh2; sg = sm.getContext("2d"); sg.drawImage(gc, 0, 0, bw2, bh2); g.globalAlpha = 0.22; g.drawImage(sm, 0, 0, cv.width, cv.height); g.globalAlpha = 1;
    /* 4. vignette */
    g.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0); g.globalCompositeOperation = "source-over";
    var vg = g.createRadialGradient(W / 2, cy, Math.min(W, H) * 0.32, W / 2, cy, Math.max(W, H) * 0.72); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.62)"); g.fillStyle = vg; g.fillRect(0, 0, W, H);
}
var GAL_Y = 0.40;      /* where the galaxy sits vertically (fraction of the picture height) */
