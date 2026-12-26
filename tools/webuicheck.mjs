// Remote UI contract check (usage: node tools/webuicheck.mjs <module-dir> <rsnap.json>)
// web_ui.html must (1) parse, (2) only show parameters the module really reports in its snapshot, with a value that is inside the range the page
// draws, (3) carry every parameter of every device page, (4) be wired to the right chain component.
import fs from 'fs'; import vm from 'vm';
const [dir, snapFile] = process.argv.slice(2); let bad = 0;
const fail = (m) => { bad++; console.log('FAIL ' + m); };
const html = fs.readFileSync(`${dir}/web_ui.html`, 'utf8');
const m = html.match(/var CFG = (\{.*\});\nvar NS =/s); if (!m) { fail('no CFG block'); process.exit(1); }
const CFG = JSON.parse(m[1]); const snap = JSON.parse(fs.readFileSync(snapFile, 'utf8'));
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => x[1]);
try { for (const s of scripts) new vm.Script(s); } catch (e) { fail('script does not parse: ' + e.message); }
if (/https?:\/\/(?!www\.w3\.org)/.test(html.replace(/<!--[\s\S]*?-->/g, ''))) fail('page references an external resource');
let shown = 0;
for (const [k, d] of Object.entries(CFG.defs)) {
  shown++;
  if (!(k in snap)) { fail(`${k}: shown by the page but not in the module's snapshot`); continue; }
  const v = snap[k]; const lo = d.e ? 0 : d.lo, hi = d.e ? d.o.length - 1 : d.hi;
  if (!Number.isInteger(v) || v < lo || v > hi) fail(`${k}: snapshot value ${v} outside ${lo}..${hi}`);
  if (d.e && d.o.some(o => typeof o !== 'string')) fail(`${k}: option labels must be strings`);
}
const need = new Set(); for (const t of CFG.tabs) { (t.keys || []).forEach(k => need.add(k)); if (t.kind) for (const [, px] of t.drums) (t.suffix || ['level', 'pan']).forEach(s => need.add(px + s)); }
CFG.browse.forEach(b => need.add(b.key)); for (const k of need) if (!CFG.defs[k]) fail(`${k}: used by a tab but has no definition`);
const want = CFG.comp === 'synth' ? 'move-it-cat' : 'play-it-cat';
if (CFG.id !== want) fail('wrong module id ' + CFG.id);
if (!/synth|midi_fx1/.test(CFG.comp)) fail('unexpected chain component ' + CFG.comp);
if (!CFG.credit.includes('AnomalyCat')) fail('credit line missing');
if (!html.includes('/static/schwung-remote-api.js')) fail('does not load the Schwung remote API');
// the look + the CPU promise: the helmet cat and the backdrop are there, and nothing animates in JavaScript
if (!html.includes('<svg class="cat"')) fail('the space cat is missing');
if (!html.includes('id="bg"')) fail('the galaxy backdrop element is missing');
const img = html.match(/url\(data:image\/webp;base64,([A-Za-z0-9+\/=]+)\)/);
if (!img) fail('the still galaxy picture (embedded WebP) is missing');
else { const raw = Buffer.from(img[1], 'base64'); if (raw.slice(0, 4).toString() !== 'RIFF' || raw.slice(8, 12).toString() !== 'WEBP') fail('the embedded background is not a WebP'); if (raw.length > 250 * 1024) fail('the background picture is ' + (raw.length >> 10) + ' KB (limit 250 KB)'); }
if (/<canvas/.test(html)) fail('the page must not draw a canvas: the background is a still picture');
if (/class="(sg|sk)"|twinkle/.test(html + scripts.join(''))) fail('star twinkle layers are gone: the background is still');
const js = scripts.join('\n');
if ((js.match(/requestAnimationFrame/g) || []).length !== 1) fail('requestAnimationFrame must be used exactly once (the value refresh), the backdrop is painted once');
if (/setInterval\s*\(/.test(js)) fail('setInterval found: the page must not poll or animate in JavaScript');
const css = (html.match(/<style>([\s\S]*?)<\/style>/) || [, ''])[1];
const kf = [...css.matchAll(/@keyframes\s+([\w-]+)/g)].map(m => m[1]);
if (kf.join() !== 'hover') fail('CSS keyframes must be just the cat\'s hover (stepped), found: ' + kf.join(','));
if (!/#catfloat\{[^}]*steps\(/.test(css)) fail('the hover must be stepped (a frame only when the cat moves a pixel)');
if (/\.sg\{[^}]*animation|\.sk\{[^}]*animation|\.cat[^{]*\{[^}]*animation/.test(css)) fail('stars / sparkles / the cat\'s SVG must not run CSS animations (SVG internals repaint every frame)');
if (!/IntersectionObserver/.test(js) || !/visibilitychange/.test(js)) fail('the motion must sleep when the page is hidden or scrolled out of view');
if ((js.match(/setTimeout\(qmTick/g) || []).length < 1 || /requestAnimationFrame\([^)]*qm/.test(js)) fail('the quiet motion must run from the one low-rate timer');
if (!/prefers-reduced-motion/.test(html)) fail('no reduced-motion rule');
if (CFG.browse.some(b => !CFG.defs[b.key] || !CFG.defs[b.key].e)) fail('a dropdown is declared for a parameter that is not a list');
console.log(bad ? `WEB UI CHECK FAILED (${bad})` : `web_ui.html OK: ${shown} parameters, ${CFG.tabs.length} tabs, all present in the snapshot with valid values`);
process.exit(bad ? 1 : 0);
