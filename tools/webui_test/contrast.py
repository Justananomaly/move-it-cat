#!/usr/bin/env python3
"""Readability check of the Remote UI page (usage: python3 contrast.py <module> [port]) - runs inside the same mock manager as interact.py.
For every tab at desktop (1200 px) and phone (420 px) width it measures, for EVERY piece of text, the WCAG contrast ratio between the text colour and
the pixels actually behind it (taken from a screenshot with all text made transparent, so the galaxy picture, the scrim and the glass panels are
all included; the brightest 5 % of the pixels behind the text count, i.e. the worst case). Small text must reach 4.5:1, large text 3:1."""
import os, sys, io, re, time, json
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
mod = sys.argv[1]; port = sys.argv[2] if len(sys.argv) > 2 else os.environ.get('PORT', '8765'); seed = 'compact' if mod == 'move-it-cat' else 'full'
def lin(c): c = c / 255.0; return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lum(rgb): r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
JS = """() => { const out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode, t = n.textContent.trim(); if (!t) continue; const el = n.parentElement; if (!el || el.closest('svg,script,style')) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') continue; const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (b.width < 2 || b.height < 2) continue;
    /* only what can really be seen: inside the open list, clip to the list; behind the open list, skip what it covers */
    const pk = document.getElementById('pick'), pr = pk && !pk.hidden ? pk.getBoundingClientRect() : null, inPick = !!el.closest('#pick');
    if (pr) { if (inPick) { if (b.bottom <= pr.top + 1 || b.top >= pr.bottom - 1 || b.right <= pr.left || b.left >= pr.right) continue; }
              else if (b.left >= pr.left && b.right <= pr.right && b.top >= pr.top && b.bottom <= pr.bottom) continue; }
    out.push({ t: t.slice(0, 40), x: b.left, y: b.top + window.scrollY, w: b.width, h: b.height, color: cs.color, size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight) || 400, op: parseFloat(cs.opacity) }); }
  return out; }"""
bad = []; n = 0; worst = (99, '')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox'])
    for width in (1200, 420):
        pg = b.new_page(viewport={'width': width, 'height': 900}); pg.goto('http://127.0.0.1:%s/parent.html?mod=%s&seed=%s' % (port, mod, seed)); pg.evaluate("document.getElementById('f').style.width='%dpx'" % width)
        pg.wait_for_function('window.subscribed===true'); time.sleep(1.2); fr = pg.frame_locator('#f'); tabs = fr.locator('nav button'); count = tabs.count()
        for ti in range(count):
            tabs.nth(ti).click(); time.sleep(0.4)
            h = pg.evaluate('window.heights.slice(-1)[0]') or 900; pg.evaluate("document.getElementById('f').style.height='%dpx'" % (h + 10)); time.sleep(0.5)
            if ti == 0: fr.locator('.dd-main').first.click() if fr.locator('.dd-main').count() else None; time.sleep(0.3)   # first tab: also with the list open
            items = fr.locator('body').evaluate(JS)
            fr.locator('body').evaluate("() => { const s = document.createElement('style'); s.id = '__hide'; s.textContent = '*{color:transparent!important;text-shadow:none!important;-webkit-text-fill-color:transparent!important}'; document.head.appendChild(s); }")
            time.sleep(0.15); shot = Image.open(io.BytesIO(fr.locator('body').screenshot())).convert('RGB'); a = np.asarray(shot).astype(np.float32)
            fr.locator('body').evaluate("() => document.getElementById('__hide').remove()")
            for it in items:
                m = re.match(r'rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)', it['color']); tc = np.array([int(m.group(1)), int(m.group(2)), int(m.group(3))], np.float32); al = float(m.group(4) or 1) * it['op']
                x0, y0, x1, y1 = int(max(0, it['x'])), int(max(0, it['y'])), int(min(a.shape[1], it['x'] + it['w'])), int(min(a.shape[0], it['y'] + it['h']))
                if x1 <= x0 or y1 <= y0: continue
                px = a[y0:y1, x0:x1].reshape(-1, 3); L = lum(px); lb = float(np.percentile(L, 95))
                bg = px[np.argsort(L)[int(len(L) * 0.95)]]; eff = tc * al + bg * (1 - al); lt = float(lum(eff[None, :])[0]); cr = (max(lt, lb) + 0.05) / (min(lt, lb) + 0.05)
                large = it['size'] >= 24 or (it['size'] >= 18.66 and it['weight'] >= 700); need = 3.0 if large else 4.5; n += 1
                if cr < worst[0]: worst = (cr, '%s (%s tab %d, %dpx)' % (it['t'], width, ti, it['size']))
                if cr < need: bad.append((cr, need, it['t'], width, ti))
        pg.close()
    b.close()
groups = {}
for cr, need, t, w, ti in bad:
    key = re.sub(r'\d+', '#', t)[:34]; g = groups.setdefault(key, [99, 0, need]); g[0] = min(g[0], cr); g[1] += 1
for k, (cr, c, need) in sorted(groups.items(), key=lambda kv: kv[1][0])[:14]: print('LOW CONTRAST  worst %.2f:1 (need %.1f)  x%-3d "%s"' % (cr, need, c, k))
print('CONTRAST %s: %d text items on every tab at 1200 and 420 px; lowest ratio %.2f:1 (%s); %s' % (mod, n, worst[0], worst[1], 'ALL PASS' if not bad else '%d BELOW THE LIMIT' % len(bad)))
sys.exit(1 if bad else 0)
