// Spotlight pages: every page x every focus x min / middle / max (and every option of an enum) must draw without errors, the
// text must stay in its column (x 33-126, above the divider at y 40) and the big knob must really turn (usage: node tools/spottest.mjs ui_chain.js)
import { pathToFileURL } from 'url'; import path from 'path';
const file = path.resolve(process.argv[2]);
const W = 128, H = 64; let fb = new Uint8Array(W * H), vals = {}, prints = [];
const px = (x, y, c) => { if (x >= 0 && y >= 0 && x < W && y < H) fb[y * W + x] = c ? 1 : 0; };
globalThis.fill_rect = (x, y, w, h, c) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) px(x + i, y + j, c); };
globalThis.draw_rect = () => { }; globalThis.clear_screen = () => fb.fill(0);
globalThis.print = (x, y, s, c) => { prints.push([x, y, String(s)]); const t = String(s); for (let n = 0; n < t.length; n++) for (let r = 0; r < 7; r++) for (let b = 0; b < 5; b++) px(x + n * 6 + b, y + r, c); };
globalThis.text_width = (s) => String(s).length * 6;
globalThis.host_module_get_param = (k) => k === 'ui_state' ? '1,0,3,0,0,120,1,0,0,0,50,125,0' : (vals[k] !== undefined ? String(vals[k]) : '0');
globalThis.host_module_set_param = (k, v) => { vals[k] = v; };
globalThis.shadow_component_trailing_menus = () => [{ entries: [{ label: 'Preset', value: '(none)', action: 'a' }] }];
globalThis.shadow_component_run_action = () => false;
let T = 1e6; Date.now = () => T;
await import(pathToFileURL(file).href); const ui = globalThis.chain_ui; ui.init();
const defs = JSON.parse(JSON.stringify(globalThis.__defs || {}));
let bad = 0, draws = 0, errs = 0;
const src = (await import('fs')).readFileSync(file, 'utf8');
const P = JSON.parse(src.match(/var P_DEFS=(\[.*?\]);\n/s)[1]), PG = JSON.parse(src.match(/var PAGES=(\[.*?\]);\n/s)[1]);
const D = Object.fromEntries(P.map(p => [p.k, p]));
const values = (d) => d.e ? d.o.map((o) => o) : [d.lo, Math.round((d.lo + d.hi) / 2), d.hi];
let page = 0;
for (let pi = 0; pi < PG.length; pi++) {
  const pg = PG[pi]; if (pg.scene || pg.menu) { ui.onMidiMessageInternal([0xB0, 14, 1]); page++; continue; }
  for (let f = 0; f < 8; f++) {
    const k = pg.k[f]; if (!k || !D[k]) continue;
    ui.onMidiMessageInternal([0x90, f, 127]);
    for (const v of values(D[k])) {
      vals[k] = v; prints = []; T += 300;
      try { ui.tick(); draws++; } catch (e) { errs++; console.log('ERROR', pg.t, k, v, e.message); }
      for (const [x, y, s] of prints) if (x === 33 && y + 7 > 40) { bad++; console.log('OVERFLOW', pg.t, k, JSON.stringify(v), y, s); }
    }
    ui.onMidiMessageInternal([0x80, f, 0]);
  }
  ui.onMidiMessageInternal([0xB0, 14, 1]); page++;
}
// the big knob must turn: same parameter at two values must not draw the same pixels
vals = {}; const pg0 = PG[0], k0 = pg0.k.find((k) => D[k] && !D[k].e && !(D[k].hi - D[k].lo < 3));
for (let i = 0; i < PG.length; i++) ui.onMidiMessageInternal([0xB0, 14, 127]);
ui.onMidiMessageInternal([0x90, pg0.k.indexOf(k0), 127]);
const shot = (v) => { vals[k0] = v; T += 300; ui.tick(); return fb.slice(); };
const a = shot(D[k0].lo), b = shot(D[k0].hi), mid = shot(Math.round((D[k0].lo + D[k0].hi) / 2));
let turned = 0; for (let y = 10; y < 38; y++) for (let x = 2; x < 30; x++) if (a[y * W + x] !== b[y * W + x] || a[y * W + x] !== mid[y * W + x]) turned++;
if (turned < 60) { bad++; console.log('KNOB DOES NOT TURN', turned); }
console.log(bad || errs ? `SPOTLIGHT TESTS FAILED (${bad + errs})` : `spotlight: ${draws} page / focus / value draws, no errors, no overflow, big knob turns (${turned} pixels differ end to end)`);
process.exit(bad || errs ? 1 : 0);
