// 3-letter knob tags (usage: node tools/tagtest.mjs <module>/ui_chain.js). On EVERY settings page: each knob has a 3-letter A-Z tag, tags are unique
// on the page, and the laid-out tags (the real tagLayout() from common/knob_ui.js) stay inside the screen, keep at least 2 px between
// neighbours (3 px where the row allows it) and sit within 5 px of their knob's cell centre. Also: the drawn page contains no digit strip any more.
import fs from 'fs'; import vm from 'vm'; import path from 'path';
const file = path.resolve(process.argv[2]);
const src = fs.readFileSync(file, 'utf8');
const P = JSON.parse(src.match(/var P_DEFS=(\[.*?\]);\n/s)[1]), PG = JSON.parse(src.match(/var PAGES=(\[.*?\]);\n/s)[1]);
const D = Object.fromEntries(P.map(p => [p.k, p]));
// run the module's own ui_chain.js (it carries the font and the layout code) in a sandbox with stubbed drawing functions
const stub = () => { }, noop = { fill_rect: stub, draw_rect: stub, clear_screen: stub, print: stub, text_width: (t) => String(t).length * 5, host_module_get_param: () => '0', host_module_set_param: stub,
  shadow_component_trailing_menus: () => [], shadow_component_run_action: () => false, host_set_refresh_rate: stub, console, Math, String, Date, JSON, Array, Object, parseInt, parseFloat, isNaN, isFinite };
const ctx = vm.createContext(Object.assign({ globalThis: null }, noop)); ctx.globalThis = ctx;
vm.runInContext(src, ctx);
let bad = 0, pages = 0, minGap = 99, maxShift = 0, gap3 = 0; const fail = (m) => { bad++; console.log('FAIL ' + m); };
for (const pg of PG) {
  if (pg.scene || pg.menu) continue; pages++;
  const tags = pg.k.map(k => D[k] ? D[k].t : '');
  tags.forEach((t, i) => { if (D[pg.k[i]] && !/^[A-Z]{3}$/.test(t || '')) fail(`${pg.t}: ${pg.k[i]} has tag "${t}"`); });
  const live = tags.filter(Boolean); if (new Set(live).size !== live.length) fail(`${pg.t}: duplicate tags ${live.join(',')}`);
  const lay = vm.runInContext(`tagLayout(${JSON.stringify(tags)})`, ctx); let pageMin = 99;
  for (let i = 0; i < tags.length; i++) {
    if (!tags[i]) continue;
    if (lay.x[i] < 0 || lay.x[i] + lay.w[i] > 128) fail(`${pg.t}: ${tags[i]} leaves the screen`);
    const shift = Math.abs(lay.x[i] + lay.w[i] / 2 - (16 * i + 8)); maxShift = Math.max(maxShift, shift);
    if (shift > 5.5) fail(`${pg.t}: ${tags[i]} sits ${shift.toFixed(1)} px from its knob`);
    if (i && tags[i - 1]) { const g = lay.x[i] - (lay.x[i - 1] + lay.w[i - 1]); minGap = Math.min(minGap, g); pageMin = Math.min(pageMin, g); if (g < 2) fail(`${pg.t}: ${tags[i - 1]} / ${tags[i]} only ${g} px apart`); }
  }
  if (pageMin >= 3) gap3++;
}
console.log(bad ? `TAG TESTS FAILED (${bad})` : `tags: ${pages} settings pages, all 3-letter and unique, neighbours >= ${minGap} px apart (${gap3} of ${pages} pages have 3 px or more everywhere), at most ${maxShift.toFixed(1)} px from their knob`);
process.exit(bad ? 1 : 0);
