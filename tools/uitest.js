const fs = require('fs'), vm = require('vm');
for (const mod of ['move-it-cat', 'play-it-cat'].filter(m => fs.existsSync(require('path').join(__dirname, '..', m)))) {
  const params = {}; let px = 0, err = null;
  const g = { Date, Math, console, Uint8Array, Array, Object, String, Number, isFinite, parseInt, JSON,
    clear_screen() {}, set_pixel() { px++; }, fill_rect() { px++; }, draw_rect() {}, print() {}, text_width: s => s.length * 5,
    host_module_get_param: k => params[k] !== undefined ? params[k] : (k === 'ui_beat' ? '5,0,100,300,-1,50,500,6' : k === 'ui_state' ? '1,2,5,0,0,120,1,1,0,0,50,0' : k === 'ui_grid' ? 'X...,....,x.x.,....' : '0'),
    host_module_set_param: (k, v) => { params[k] = v; }, host_set_refresh_rate() {} };
  g.globalThis = g; vm.createContext(g);
  vm.runInContext(fs.readFileSync(`${require('path').join(__dirname, '..')}/${mod}/ui.js`, 'utf8'), g);
  try {
    g.init(); let fake = 0; const realNow = Date.now;
    for (let p = 0; p < 50; p++) {
      for (let i = 0; i < 20; i++) { g.Date.now = () => 1e6 + (fake += 90); g.tick(); }
      g.onMidiMessageInternal([0xB0, 14, 1]);                       // jog -> next page
      g.onMidiMessageInternal([0xB0, 71 + (p % 8), p & 1 ? 1 : 127]); // turn a knob
    }
    Date.now = realNow;
  } catch (e) { err = e.stack; }
  console.log(mod, 'standalone UI: 1000 ticks over 50 pages, pixels drawn', px, err ? 'ERROR ' + err.split('\n').slice(0,2).join(' ') : 'no errors', 'drum page' , mod==='move-it-cat' ? (g.PAGES.some(p=>p.drum && p.k[0]==='pad') ? 'present' : 'MISSING') : '');
}
