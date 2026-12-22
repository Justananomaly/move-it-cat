// robustness: random sizes, junk values and odd clocks for every design; internal exceptions are surfaced; draw cost measured.
const { mkCtx, PAGES } = require('./mock.js');
const vm = require('vm'), fs = require('fs'), path = require('path');
const pick = a => a[Math.floor(Math.random() * a.length)];
const junk = [undefined, null, '', 'abc', NaN, -5, 1e9, '3', 'Drummer', '1,2', 'x,y', 0, 15];
let fails = 0;
for (const mod of Object.keys(PAGES)) {
  const g = { Date, Math, console, Uint8Array, Array, Object, String, Number, isFinite, parseInt, JSON }; g.globalThis = g; vm.createContext(g);
  const src = fs.readFileSync(path.join(__dirname, '..', mod, 'canvas.js'), 'utf8').replace('} catch (e) { try { ctx.fillRect(0, 0, 3, 3, 1); } catch (e2) { } }', '} catch (e) { globalThis.__err = (globalThis.__err||0)+1; globalThis.__msg = String(e && e.stack); }');
  vm.runInContext(src, g);
  const [pre, key] = PAGES[mod]; let t = 1e6, slow = 0, tot = 0, n = 0;
  for (let i = 0; i < 4000; i++) {
    const [W, H] = pick([[128, 44], [128, 52], [128, 64], [96, 32], [256, 128], [0, 0]]), ctx = mkCtx(W || 128, H || 44), d = 1 + (i % 4);
    t += pick([0, 5, 66, 100, 2000, -50, 1e7]);
    const ts = process.hrtime.bigint();
    g.canvas_overlay.widgetKinds[`custom:${pre}${d}_page`].drawPage(ctx, { key: key + d, values: { kit: pick(junk), style: pick(junk) }, nowMs: pick([t, t, t, NaN, 'x']), width: W, height: H });
    const ms = Number(process.hrtime.bigint() - ts) / 1e6; tot += ms; n++; if (ms > 8) slow++;
  }
  console.log(mod, '4000 randomized draws over 4 designs: internal exceptions', g.__err || 0, g.__msg ? g.__msg.split('\n')[0] : '', '| avg ms', (tot / n).toFixed(3), '| draws > 8 ms', slow);
  if (g.__err) fails++;
}
// throttle: a 2nd host draw 10 ms later re-sends the cached frame without re-rendering
if (PAGES['move-it-cat']) { const { load } = require('./mock.js'); const o = load('move-it-cat'), ctx = mkCtx(128, 44);
  o.widgetKinds['custom:mcat1_page'].drawPage(ctx, { key: 'mc_screen1', values: {}, nowMs: 1000 });
  ctx.reset(); o.widgetKinds['custom:mcat1_page'].drawPage(ctx, { key: 'mc_screen1', values: {}, nowMs: 1010 });
  console.log('throttle: a 2nd draw 10 ms later re-sends the cached frame (', ctx.calls, 'rect calls)'); }
process.exit(fails ? 1 : 0);
