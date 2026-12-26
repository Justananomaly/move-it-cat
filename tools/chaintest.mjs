import { pathToFileURL } from 'url';
const file = process.argv[2];  /* ui_chain.js check: loads it as Schwung does (ES module, strict), drives every page, the knobs, the menu page and Back */
let px = 0, reads = 0, store = {}, actions = [];
globalThis.print = (x, y, s, c) => { px += String(s).length; };
globalThis.fill_rect = () => { px++; }; globalThis.draw_rect = () => {}; globalThis.clear_screen = () => {};
globalThis.text_width = (s) => String(s).length * 5;
globalThis.host_module_get_param = (k) => { reads++; return k in store ? store[k] : (k === 'ui_hit' ? '0,-1' : k === 'ui_state' ? '1,0,0,0,0,0,0,0,0' : '50'); };
globalThis.host_module_set_param = (k, v) => { store[k] = v; };
globalThis.shadow_component_trailing_menus = () => [{ name: 'My Presets', entries: [{ label: 'Preset', value: '(none)', action: 'up_load' }, { label: 'Save As', action: 'up_save_as' }] }, { name: 'Module', entries: [{ label: 'Module Help', action: 'module_help' }, { label: 'Swap Module', action: 'swap' }] }];
globalThis.shadow_component_run_action = (a) => { actions.push(a); return false; };
const before = new Set(Object.keys(globalThis));
await import(pathToFileURL(file).href + '?x');
const leaked = Object.keys(globalThis).filter(k => !before.has(k));
const ui = globalThis.chain_ui;
if (!ui || !ui.tick) throw new Error('no chain_ui');
ui.init();
let pages = 0, errs = 0;
const turn = (d) => ui.onMidiMessageInternal([0xB0, 14, d]);
for (let i = 0; i < 80; i++) { try { ui.tick(); ui.onMidiMessageInternal([0xB0, 71 + (i % 8), i & 1 ? 1 : 127]); ui.onMidiMessageInternal([0x90, i % 8, 127]); ui.onMidiMessageInternal([0x80, i % 8, 0]); turn(1); ui.tick(); } catch (e) { errs++; console.log('ERR', e.message); } }
// last page should be menu: open, move, click
for (let i = 0; i < 5; i++) turn(1);
ui.tick(); ui.onMidiMessageInternal([0xB0, 3, 127]); ui.tick(); turn(1); turn(1); ui.tick();
const backConsumed = ui.handleBack(); ui.onMidiMessageInternal([0xB0, 3, 127]); turn(1); ui.onMidiMessageInternal([0xB0, 3, 127]);
const t0 = Date.now(); reads = 0; for (let i = 0; i < 50; i++) ui.tick(); const r50 = reads;
console.log(JSON.stringify({ errs, leaked, backConsumed, actions }));
if (errs || leaked.join() !== 'chain_ui' || !backConsumed || actions.length !== 1) { console.log('FAIL ui_chain'); process.exit(1); }
console.log('ui_chain.js: OK');
