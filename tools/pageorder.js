// checks the standalone UI page strip (the four graphics pages last, no Graphics Controls) and Jog navigation
const fs = require('fs'), vm = require('vm');
let bad = 0;
for (const mod of ['move-it-cat', 'play-it-cat'].filter(m => fs.existsSync(require('path').join(__dirname, '..', m)))) {
  const params = {};
  const g = { Date, Math, console, Uint8Array, Array, Object, String, Number, isFinite, parseInt, JSON, clear_screen() {}, set_pixel() {}, fill_rect() {}, draw_rect() {}, print() {}, text_width: s => s.length * 5,
    host_module_get_param: k => params[k] !== undefined ? params[k] : (k === 'ui_beat' ? '5,0,100,300,-1,50,500,6' : k === 'ui_state' ? '1,2,5,0,0,120,1,1,0,0,50' : k === 'ui_grid' ? 'X...,....,x.x.,....' : '0'),
    host_module_set_param: (k, v) => { params[k] = v; }, host_set_refresh_rate() {} };
  g.globalThis = g; vm.createContext(g);
  vm.runInContext(fs.readFileSync(require('path').join(__dirname, '..') + '/' + mod + '/ui.js', 'utf8'), g);
  g.init();
  const names = vm.runInContext('PAGES.map(function(p){return p.t})', g), cur = () => vm.runInContext('PAGES[ui.page].t', g);
  const n = names.length, last4 = names.slice(-4), scenes = vm.runInContext('PAGES.slice(-4).map(function(p){return p.scene})', g);
  console.log(mod, 'opens on', cur(), '| last four pages:', last4.join(', '), '| pages', n);
  if (cur() !== names[0] || scenes.join() !== '1,2,3,4' || names.some(x => /GFX|CONTROLS/.test(x)) || vm.runInContext('PAGES.slice(0,-4).some(function(p){return p.scene})', g)) { bad++; console.log('  FAIL page order'); }
  /* 1.4: no ui_hierarchy (Schwung would plan its own stock grids beside ours); Schwung loads ui_chain.js instead */
  const mj = JSON.parse(fs.readFileSync(require('path').join(__dirname, '..') + '/' + mod + '/module.json', 'utf8'));
  const hasChain = fs.existsSync(require('path').join(__dirname, '..') + '/' + mod + '/' + mj.ui_chain);
  console.log('  module.json: ui_hierarchy', mj.capabilities.ui_hierarchy ? 'PRESENT' : 'absent', '| ui_chain', mj.ui_chain, hasChain ? 'found' : 'MISSING');
  if (mj.capabilities.ui_hierarchy || !hasChain) { bad++; console.log('  FAIL module.json / ui_chain'); }
  for (let i = 0; i < n; i++) g.onMidiMessageInternal([0xB0, 14, 1]);
  if (cur() !== names[n - 1]) { bad++; console.log('  FAIL jog right does not reach the end', cur()); }
}
process.exit(bad ? 1 : 0);
