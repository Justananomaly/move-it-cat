import os, sys, json, time
from playwright.sync_api import sync_playwright
mod = sys.argv[1]; seed = sys.argv[2] if len(sys.argv) > 2 else 'full'
comp = 'synth' if mod == 'move-it-cat' else 'midi_fx1'
res = []
def check(name, ok, info=''): res.append((name, ok)); print(('PASS ' if ok else 'FAIL ') + name + ((' - ' + str(info)) if info != '' else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--no-sandbox']); pg = b.new_page(viewport={'width':1200,'height':1000})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'favicon' not in m.text and '404' not in m.text else None)
    pg.goto('http://127.0.0.1:' + os.environ.get('PORT', '8765') + '/parent.html?mod=%s&seed=%s' % (mod, seed)); pg.wait_for_function('window.subscribed===true', timeout=8000); time.sleep(0.9)
    fr = pg.frame_locator('#f')
    def sent(): return pg.evaluate('window.sent')
    def clear(): pg.evaluate('window.sent.length=0')
    def card(name): return fr.locator('.card', has=pg.locator('xpath=//*[1]')).filter(has_text=name).first
    def val_of(name): return fr.locator('.card').filter(has=fr.locator('.nm', has_text=name)).first.locator('.val').inner_text()
    def knob_of(name): return fr.locator('.card').filter(has=fr.locator('.nm', has_text=name)).first.locator('svg.knob')
    def dd(label): return fr.locator('.dd').filter(has=fr.locator('.dd-label', has_text=label)).first
    def dd_text(label): return dd(label).locator('.dd-main').inner_text().replace('\n', ' ')
    def pick_from(label, option):
        dd(label).locator('.dd-main').click(); time.sleep(0.25); fr.locator('#pick button', has_text=option).first.click(); time.sleep(0.3)
    def drag(loc, dy, shift=False):
        bb = loc.bounding_box(); x = bb['x'] + bb['width'] / 2; y = bb['y'] + bb['height'] / 2
        pg.mouse.move(x, y); pg.mouse.down(); 
        if shift: pg.keyboard.down('Shift')
        steps = 12
        for i in range(1, steps + 1): pg.mouse.move(x, y - dy * i / steps)
        if shift: pg.keyboard.up('Shift')
        pg.mouse.up(); time.sleep(0.45)
    if mod == 'play-it-cat':
        v0 = val_of('ENERGY'); check('Energy starts at its default 50 (read from the module snapshot)', v0 == '50%', v0)
        clear(); drag(knob_of('ENERGY'), 50); s = sent(); e = [x for x in s if x['key'] == 'midi_fx1:energy']
        check('dragging the Energy knob up sends midi_fx1:energy', len(e) > 0, [x['value'] for x in e][-3:])
        check('values are plain numbers 0-100 and rise', all(0 <= int(x['value']) <= 100 for x in e) and int(e[-1]['value']) > 50, e[-1]['value'] if e else None)
        check('UI shows the new value after the echo', val_of('ENERGY') == e[-1]['value'] + '%', val_of('ENERGY'))
        n_sent = len(e); check('throttled to ~30 Hz (<= 40 writes for a 12-step drag)', n_sent <= 40, n_sent)
        clear(); drag(knob_of('ENERGY'), 8, shift=True); e2 = [x for x in sent() if x['key'] == 'midi_fx1:energy']; check('Shift gives fine control (smaller change)', len(e2) == 0 or abs(int(e2[-1]['value']) - int(e[-1]['value'])) <= 2, e2[-1]['value'] if e2 else 'no change')
        check('groove dropdown shows the current groove with its BPM (from the snapshot)', 'Dark Pulse' in dd_text('GROOVE') and '105 BPM' in dd_text('GROOVE'), dd_text('GROOVE'))
        clear(); pick_from('GROOVE', 'Neon Noir'); s = [x for x in sent() if x['key'] == 'midi_fx1:style']
        check('choosing Neon Noir from the groove dropdown sends style index 4', len(s) == 1 and s[0]['value'] == '4', s[0]['value'] if s else None)
        check('dropdown label updates to the choice', 'Neon Noir' in dd_text('GROOVE') and '108 BPM' in dd_text('GROOVE'), dd_text('GROOVE'))
        clear(); dd('GROOVE').locator('.dd-step').nth(1).click(); time.sleep(0.25); s = [x for x in sent() if x['key'] == 'midi_fx1:style']
        check('the next-arrow steps to the next groove (5)', len(s) == 1 and s[0]['value'] == '5', s[0]['value'] if s else None)
        dd('GROOVE').locator('.dd-main').click(); time.sleep(0.25)
        check('the list has all 32 grooves in two groups (vintage-style, MN)', fr.locator('#pick button').count() == 32 and fr.locator('#pick .grp').count() == 2, (fr.locator('#pick button').count(), fr.locator('#pick .grp').count()))
        pg.keyboard.press('ArrowDown'); pg.keyboard.press('Enter'); time.sleep(0.3); s = [x for x in sent() if x['key'] == 'midi_fx1:style']
        check('keyboard: Arrow Down + Enter in the list chooses the next groove (6)', s and s[-1]['value'] == '6', s[-1]['value'] if s else None)
        check('the list closes after choosing', fr.locator('#pick').is_hidden())
        dd('FILL').locator('.dd-main').click(); time.sleep(0.25)
        check('the fill list has all 20 fills + Random (21) in vintage / MN groups', fr.locator('#pick button').count() == 21 and fr.locator('#pick .grp').count() == 2, (fr.locator('#pick button').count(), fr.locator('#pick .grp').count()))
        pg.keyboard.press('Escape'); time.sleep(0.2); check('Escape closes the list', fr.locator('#pick').is_hidden())
        pick_from('GROOVE', 'Dark Pulse')
        clear(); fr.locator('.card').filter(has=fr.locator('.nm', has_text='PLAY')).first.locator('svg.sw').click(); time.sleep(0.3); s = [x for x in sent() if x['key'] == 'midi_fx1:play']
        check('clicking the cat switch toggles Play (1 -> 0)', len(s) == 1 and s[0]['value'] == '0', s[0]['value'] if s else None)
        check('switch label shows OFF', fr.locator('.card').filter(has=fr.locator('.nm', has_text='PLAY')).first.locator('.val').inner_text() == 'OFF')
        pg.evaluate("window.hw('energy', 30)"); time.sleep(0.5); check('a change made on the Move shows up (Energy 30%)', val_of('ENERGY') == '30%', val_of('ENERGY'))
        pg.evaluate("window.hw('style', 4)"); time.sleep(0.5); check('the groove dropdown follows the Move (Neon Noir)', 'Neon Noir' in dd_text('GROOVE'), dd_text('GROOVE'))
        # keyboard
        kn = knob_of('ENERGY'); kn.focus(); clear(); pg.keyboard.press('ArrowUp'); pg.keyboard.press('ArrowUp'); time.sleep(0.2); e3 = [x for x in sent() if x['key'] == 'midi_fx1:energy']
        check('arrow keys step the knob', len(e3) >= 1 and e3[-1]['value'] == '32', e3[-1]['value'] if e3 else None)
        # picker
        clear(); fr.locator('.card').filter(has=fr.locator('.nm', has_text='STYLE')).first.locator('.val').click(); time.sleep(0.2)
        check('big enums open a list', fr.locator('#pick button').count() == 32, fr.locator('#pick button').count())
        fr.locator('#pick button', has_text='Skyline').first.click(); time.sleep(0.3); s = [x for x in sent() if x['key'] == 'midi_fx1:style']; check('picking from the list writes the index', len(s) == 1 and s[0]['value'] == '13', s[0]['value'] if s else None)
        # tab switching + rate page
        fr.locator('nav button', has_text='RATE').click(); time.sleep(0.3)
        check('RATE tab shows Rate + Offbeat Hats', fr.locator('.card .nm').all_inner_texts() == ['RATE', 'OFFBEAT HATS'], fr.locator('.card .nm').all_inner_texts())
        check('status pill shows transport', 'PLAYING' in fr.locator('#status').inner_text() or 'STOPPED' in fr.locator('#status').inner_text(), fr.locator('#status').inner_text())
    else:
        v = val_of('VOLUME'); check('compact-state seed: Volume comes from the snapshot', v == '61%', v)
        check('kit dropdown shows the kit from the snapshot', 'Dark Pulse' in dd_text('KIT'), dd_text('KIT'))
        clear(); drag(knob_of('VOLUME'), -40); e = [x for x in sent() if x['key'] == 'synth:volume']
        check('dragging Volume down sends synth:volume < 61', len(e) > 0 and int(e[-1]['value']) < 61, e[-1]['value'] if e else None)
        clear(); dd('KIT').locator('.dd-main').click(); time.sleep(0.25)
        check('the kit list has 21 kits in two groups', fr.locator('#pick button').count() == 21 and fr.locator('#pick .grp').count() == 2, (fr.locator('#pick button').count(), fr.locator('#pick .grp').count()))
        fr.locator('#pick button', has_text='Turbo Ghost').first.click(); time.sleep(0.3); s = [x for x in sent() if x['key'] == 'synth:kit']
        check('choosing MN Turbo Ghost from the kit dropdown sends kit index 19', len(s) == 1 and s[0]['value'] == '19', s[0]['value'] if s else None)
        check('the KIT page has no kit chips any more (one dropdown instead)', fr.locator('.chips .chip').count() == 0, fr.locator('.chips .chip').count())
        pg.evaluate("window.hw('volume', 90)"); time.sleep(0.5); check('a change made on the Move shows up (Volume 90%)', val_of('VOLUME') == '90%', val_of('VOLUME'))
        fr.locator('nav button', has_text='DRUMS').click(); time.sleep(0.3)
        check('DRUMS tab shows 10 drum parameters', fr.locator('.card').count() == 10, fr.locator('.card').count())
        check('drum parameters follow the device DRUM page order (Level, Pan, Tune ...) with short names', fr.locator('.card .nm').all_inner_texts()[:3] == ['LEVEL', 'PAN', 'TUNE'], fr.locator('.card .nm').all_inner_texts()[:3])
        clear(); fr.locator('.chip', has_text='SNARE').first.click(); time.sleep(0.2); drag(knob_of('LEVEL'), 30); e = [x for x in sent() if x['key'] == 'synth:v02_level']
        check('selecting SNARE then turning Level writes v02_level', len(e) > 0, [x['key'] for x in sent()][-2:])
        fr.locator('nav button', has_text='MIXER').click(); time.sleep(0.3)
        check('MIXER shows 17 strips', fr.locator('.strip').count() == 17, fr.locator('.strip').count())
        clear(); fd = fr.locator('.strip').nth(0).locator('svg.fader'); bb = fd.bounding_box(); pg.mouse.move(bb['x'] + 20, bb['y'] + 70); pg.mouse.down(); pg.mouse.move(bb['x'] + 20, bb['y'] + 20, steps=8); pg.mouse.up(); time.sleep(0.3)
        e = [x for x in sent() if x['key'] == 'synth:v01_level']; check('dragging the KICK fader writes v01_level upward', len(e) > 0 and int(e[-1]['value']) > 53, e[-1]['value'] if e else None)
    check('no JavaScript errors in the page', len(errs) == 0, errs[:3])
    heights = pg.evaluate('window.heights'); check('page reports its height to the manager', len(heights) > 0, heights[-1] if heights else None)
    b.close()
print('%d/%d checks passed' % (sum(1 for r in res if r[1]), len(res)))
