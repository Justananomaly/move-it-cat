// The consolidated DRUM page of Move it, Cat! (usage: node tools/drumtest.mjs move-it-cat/ui_chain.js):
//  - exactly one drum page; knob 1 = Edit Pad, knob 2 = Level, knob 3 = Pan, then Tune, Decay, Tone, Verb Send, Noise
//  - turning knob 1 changes the pad and the values shown for the new pad are re-read at once (no stale cache)
//  - Shift + hitting a pad jumps to the DRUM page with that drum selected; the jog click auditions the selected drum
import { pathToFileURL } from 'url'; import path from 'path'; import fs from 'fs';
const file = path.resolve(process.argv[2]); let bad = 0; const fail = (m) => { bad++; console.log('FAIL ' + m); };
const px = () => { }; globalThis.fill_rect = px; globalThis.draw_rect = px; globalThis.clear_screen = px; globalThis.print = px; globalThis.text_width = (s) => String(s).length * 6;
const P = ['Kick', 'Snare', 'Clap', 'Rimshot', 'Closed Hat', 'Open Hat', 'Low Tom', 'Mid Tom', 'High Tom', 'Floor Tom', 'Cowbell', 'Shaker', 'Conga', 'Crash', 'Zap', 'Snap', 'Ride'];
const perPad = { Kick: { pe_level: 53, pe_tune: -6 }, Snare: { pe_level: 64, pe_tune: 2 }, 'Closed Hat': { pe_level: 24, pe_tune: 0 } };
let vals = { pad: 'Kick', ui_hit: '0,-1' }, sets = [];
globalThis.host_module_get_param = (k) => { if (k.startsWith('pe_')) return String((perPad[vals.pad] || {})[k] ?? 50); return vals[k] !== undefined ? String(vals[k]) : '0'; };
globalThis.host_module_set_param = (k, v) => { sets.push([k, v]); vals[k] = v; };
globalThis.shadow_component_trailing_menus = () => []; globalThis.shadow_component_run_action = () => false;
let T = 1e6; Date.now = () => T;
await import(pathToFileURL(file).href); const ui = globalThis.chain_ui; ui.init();
const src = fs.readFileSync(file, 'utf8'); const PG = JSON.parse(src.match(/var PAGES=(\[.*?\]);\n/s)[1]);
const drum = PG.map((p, i) => [p, i]).filter(([p]) => p.drum);
if (drum.length !== 1) fail('expected exactly one DRUM page, found ' + drum.length);
const [dp, di] = drum[0];
const want = ['pad', 'pe_level', 'pe_pan', 'pe_tune', 'pe_decay', 'pe_tone', 'pe_verb', 'pe_noise'];
if (JSON.stringify(dp.k) !== JSON.stringify(want)) fail('DRUM page knobs are ' + dp.k.join(','));
const settings = PG.filter(p => !p.scene && !p.menu).length; if (settings !== 5) fail('expected 5 settings pages (KIT SOUND FX BUS DRUM), found ' + settings);
for (let i = 0; i < di; i++) ui.onMidiMessageInternal([0xB0, 14, 1]);                 // jog to the DRUM page
T += 400; ui.tick();
ui.onMidiMessageInternal([0x90, 0, 127]);                                             // touch knob 1, turn it two steps (3 detents each)
for (let n = 0; n < 6; n++) ui.onMidiMessageInternal([0xB0, 71, 1]); ui.onMidiMessageInternal([0x80, 0, 0]);
const padSet = sets.filter(s => s[0] === 'pad').map(s => s[1]);
if (padSet.join() !== 'Snare,Clap') fail('turning knob 1 twice should select Snare then Clap, got ' + padSet.join());
vals.pad = 'Snare'; T += 50;                                                          // back to the Snare and check the values are re-read
let seen = {}; const g = globalThis.host_module_get_param; globalThis.host_module_get_param = (k) => { const r = g(k); seen[k] = r; return r; };
ui.onMidiMessageInternal([0x90, 1, 127]); T += 400; ui.tick();
if (seen.pe_level !== '64') fail('after choosing the Snare the Level should read 64, read ' + seen.pe_level);
globalThis.host_module_get_param = g;
// click auditions the selected drum (Snare = index 1)
sets = []; vals.pad = 'Snare'; T += 400; ui.onMidiMessageInternal([0xB0, 3, 127]);
if (!sets.some(s => s[0] === 'audition' && s[1] === '1')) fail('click should audition drum 1 (Snare), set ' + JSON.stringify(sets));
// Shift + pad hit: jump to the DRUM page with that drum
for (let i = 0; i < PG.length; i++) ui.onMidiMessageInternal([0xB0, 14, 127]);       // back to page 0
T += 400; vals.ui_hit = '1,-1'; ui.tick(); sets = [];
ui.onMidiMessageInternal([0xB0, 49, 127]); vals.ui_hit = '2,5'; T += 400; ui.tick();   // shift held, pad 6 (Open Hat) hit
if (!sets.some(s => s[0] === 'pad' && s[1] === 'Open Hat')) fail('Shift + pad 6 should select Open Hat, set ' + JSON.stringify(sets));
sets = []; ui.onMidiMessageInternal([0xB0, 3, 127]); if (!sets.some(s => s[0] === 'audition' && s[1] === '5')) fail('after the jump the click should audition Open Hat (5), set ' + JSON.stringify(sets));
console.log(bad ? 'DRUM PAGE TESTS FAILED (' + bad + ')' : 'drum page: 1 page (Edit Pad + Level, Pan, Tune, Decay, Tone, Verb, Noise), pad change re-reads values, click auditions, Shift + pad jumps to it');
process.exit(bad ? 1 : 0);
