import os, sys, json, time
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH','/opt/pw-browsers')
from playwright.sync_api import sync_playwright
mod = sys.argv[1]; out = sys.argv[2]; seed = sys.argv[3] if len(sys.argv) > 3 else 'full'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox']); pg = b.new_page(viewport={'width':1200,'height':900})
    logs = []; pg.on('console', lambda m: logs.append(m.type + ': ' + m.text)); pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)))
    pg.goto('http://127.0.0.1:' + os.environ.get('PORT', '8765') + '/parent.html?mod=%s&seed=%s' % (mod, seed)); pg.wait_for_function('window.subscribed===true', timeout=8000); time.sleep(0.8)
    fr = pg.frame_locator('#f'); tabs = fr.locator('nav button'); n = tabs.count(); print('tabs', n)
    for i in range(n):
        tabs.nth(i).click(); time.sleep(0.35)
        name = tabs.nth(i).inner_text().strip().replace(' ', '_')
        fr.locator('#app').screenshot(path='%s_%d_%s.png' % (out, i, name))
    print('\n'.join(logs) if logs else 'no console messages')
    b.close()
