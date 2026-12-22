// Mock Schwung canvas host: drives the real canvas.js page drawers for all four designs of each module and records frames.
const fs = require('fs'), vm = require('vm'), path = require('path');
function load(mod) {
  const g = { Date, Math, console, Uint8Array, Array, Object, String, Number, isFinite, parseInt, JSON };
  g.globalThis = g; vm.createContext(g);
  vm.runInContext(fs.readFileSync(path.join(__dirname, '..', mod, 'canvas.js'), 'utf8'), g);
  return g.canvas_overlay;
}
function mkCtx(W, H) { const buf = new Uint8Array(W * H); let calls = 0;
  return { width: W, height: H, buf, get calls() { return calls; }, reset() { calls = 0; },
    fillRect(x, y, w, h, c) { calls++; for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) if (i >= 0 && j >= 0 && i < W && j < H) buf[j * W + i] = c ? 1 : 0; } }; }
const PAGES = Object.fromEntries(Object.entries({ 'move-it-cat': ['mcat', 'mc_screen'], 'play-it-cat': ['pcat', 'pc_screen'] })
  .filter(([m]) => fs.existsSync(path.join(__dirname, '..', m))));   // split repos hold one module
module.exports = { load, mkCtx, PAGES };
if (require.main === module) {
  const out = {}; let bad = 0;
  for (const mod of Object.keys(PAGES)) for (let n = 1; n <= 4; n++) {
    const [pre, key] = PAGES[mod], o = load(mod), W = 128, H = 44, ctx = mkCtx(W, H), frames = [];
    let maxCalls = 0;
    for (let f = 0; f < 120; f++) {                          // 8 s at 15 fps
      ctx.reset(); o.widgetKinds[`custom:${pre}${n}_page`].drawPage(ctx, { key: key + n, values: { kit: 2, style: 0 }, nowMs: 1e6 + f * 1000 / 15, width: W, height: H });
      maxCalls = Math.max(maxCalls, ctx.calls); frames.push(Array.from(ctx.buf).join(''));
    }
    const lit = frames[0].split('').filter(c => c === '1').length;
    out[`${mod}_${n}`] = { W, H, frames, maxCalls };
    console.log(mod, 'design', n, 'max fillRect calls/frame', maxCalls, 'distinct frames', new Set(frames).size, 'lit px', lit);
    if (lit < 300) { bad++; console.log('  FAIL design looks blank'); }
  }
  // the four pages of one module must be four different pictures, and the global drawPage must route by key
  for (const mod of Object.keys(PAGES)) {
    const [pre, key] = PAGES[mod], o = load(mod), seen = new Set();
    for (let n = 1; n <= 4; n++) { const ctx = mkCtx(128, 44); o.drawPage(ctx, { key: key + n, values: {}, nowMs: 5e6, width: 128, height: 44 }); seen.add(Array.from(ctx.buf).join('')); }
    console.log(mod, 'global drawPage routed by key ->', seen.size, 'different designs');
    if (seen.size !== 4) { bad++; console.log('  FAIL routing'); }
  }
  fs.writeFileSync('frames.json', JSON.stringify(out));
  process.exit(bad ? 1 : 0);
}
