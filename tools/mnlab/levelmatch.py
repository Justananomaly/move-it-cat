"""MN lab level match: makes every MN kit's voices as loud as the same voices in its vintage base kit (one dry hit at vel 110,
K-weighted), and the MN kick's low end (<120 Hz) flush with the base kick. Only MN kits are touched. Re-run after any MN edit.
usage: python3 levelmatch.py <move-it-cat repo>"""
import sys, os, json, subprocess, importlib, re
REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); LAB = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, LAB); sys.path.insert(0, os.path.join(REPO, 'tools'))
from voices import voice_stats
VOICES = ["kick","snare","clap","rim","chat","ohat","ltom","mtom","htom","ftom","cowbell","shaker","conga","crash","zap","snap","ride"]
def build():
    subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'kits.py')], check=True, capture_output=True)
    subprocess.run(['cc', '-O2', '-fPIC', '-shared', '-o', os.path.join(LAB, 'mc.so'), os.path.join(REPO, 'move-it-cat', 'move_it_cat.c'), '-lm'], check=True)
    d = os.path.join(LAB, 'rv'); os.makedirs(d, exist_ok=True)
    subprocess.run([os.path.join(LAB, 'render_voices'), os.path.join(LAB, 'mc.so'), d, str(len(load_kits()))], check=True)
    return [[voice_stats(os.path.join(d, 'k%02d_v%02d.f32' % (k, v))) for v in range(17)] for k in range(len(load_kits()))]
def load_kits():
    import kits_data; importlib.reload(kits_data); return kits_data.KITS
def write_voice(name, voice, idx, val):
    p = os.path.join(REPO, 'tools', 'kits_data.py'); s = open(p).read()
    a = s.index('{"name":"%s"' % name); b = s.index('{"name":', a + 5) if '{"name":' in s[a + 5:] else len(s)
    blk = s[a:b]; m = re.search(r'"%s":\[([^\]]*)\]' % voice, blk); arr = m.group(1).split(',')
    arr[idx] = str(val); blk = blk[:m.start(1)] + ','.join(arr) + blk[m.end(1):]
    open(p, 'w').write(s[:a] + blk + s[b:])
BASE = {16: 4, 17: 2, 18: 8, 19: 11, 20: 7}   # MN kit -> the vintage kit it was built from
def write_g0(name, val):
    p = os.path.join(REPO, 'tools', 'kits_data.py'); s = open(p).read()
    a = s.index('{"name":"%s"' % name); m = re.search(r'"g":\[(\d+),', s[a:]); i = a + m.start(1)
    open(p, 'w').write(s[:i] + str(val) + s[i + len(m.group(1)):])
def base_of(K, k):
    for j in range(16):
        if K[j]['g'] == K[k]['g']: return j
    return None
if __name__ == '__main__' and len(sys.argv) == 2:
    for it in range(5):
        T = build(); K = load_kits(); worst = 0
        for k in range(16, 21):
            b = BASE.setdefault(k, base_of(K, k)); assert b is not None, K[k]['name']; bumped = False
            for vi, v in enumerate(VOICES):
                L, lo = T[k][vi]; Lb, lob = T[b][vi]
                d = (0.5 * (L - Lb) + 0.5 * (lo - lob)) if v == 'kick' else (L - Lb)
                worst = max(worst, abs(d))
                if abs(d) < 0.3: continue
                lvl = K[k]['v'][v][5]; want = lvl * 10 ** (-d / 20); new = max(1, min(100, int(round(want))))
                if want > 100.5 and not bumped:        # a voice can't go past 100: lift the kit volume, the others follow down next pass
                    g0 = K[k]['g'][0]; ng = min(100, int(round(g0 * (want / 100.0) ** (1 / 1.5) + 0.5)))
                    if ng > g0: write_g0(K[k]['name'], ng); bumped = True
                if new != lvl: write_voice(K[k]['name'], v, 5, new)
            # kick tail: if the low end is still off by > 1.5 dB once the level sits between the two, shape the decay
            L, lo = T[k][0]; Lb, lob = T[b][0]
            if it >= 1 and abs((lo - lob) - (L - Lb)) > 3.0:
                dec = K[k]['v']['kick'][3]; nd = int(round(max(0.6, min(1.6, 2 ** (-((lo - lob) - (L - Lb)) / 12))) * dec))
                if nd != dec: write_voice(K[k]['name'], 'kick', 3, nd)
        print('pass', it, 'worst voice diff %.2f dB' % worst)
    T = build(); K = load_kits(); rep = {}
    for k in range(16, 21):
        b = BASE[k]
        rep[K[k]['name']] = dict(base=K[b]['name'], voice_db={v: round(T[k][i][0] - T[b][i][0], 2) for i, v in enumerate(VOICES)},
                                  kick_low_db=round(T[k][0][1] - T[b][0][1], 2))
    json.dump(rep, open(os.path.join(LAB, 'levelmatch_report.json'), 'w'), indent=1)
    for n, r in rep.items(): print('%-18s vs %-15s worst %.1f dB  kick low %+.1f dB' % (n, r['base'], max(abs(x) for x in r['voice_db'].values()), r['kick_low_db']))

def mix_stage(passes=2):
    """stage 2: on a full groove through each kit's own FX / bus, trim the MN kick so the mix's low end (<120 Hz) sits with the
    base kit (kick level moves at most 1.5 dB from stage 1), then the MN kit volume so the whole mix is as loud."""
    import survey
    K = load_kits(); start = {k: K[k]['v']['kick'][5] for k in BASE}
    for it in range(passes):
        build(); K = load_kits()
        for k, b in BASE.items():
            rm = survey.run(os.path.join(LAB, 'mc.so'), os.path.join(LAB, 'pc.so'), k); rb = survey.run(os.path.join(LAB, 'mc.so'), os.path.join(LAB, 'pc.so'), b)
            dl, dm = rm['low'] - rb['low'], rm['lufs'] - rb['lufs']
            lvl = K[k]['v']['kick'][5]
            new = int(round(min(start[k] * 1.0, max(start[k] * 10 ** (-1.5 / 20), lvl * 10 ** (-dl / 20)))))
            if new != lvl: write_voice(K[k]['name'], 'kick', 5, new)
            g0 = K[k]['g'][0]; ng = int(round(g0 * 10 ** (-(dm - 0.0) / 20 / 1.5)))
            if abs(dm) > 0.3 and ng != g0: write_g0(K[k]['name'], max(40, min(100, ng)))
            print('mix pass %d  %-18s low %+.1f  LUFS %+.1f' % (it, K[k]['name'], dl, dm))
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'mix':
    mix_stage()
