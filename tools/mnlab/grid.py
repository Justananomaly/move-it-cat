"""MN lab: turn the per-step flux from transcribe.py into bars of hits, find the main groove (A), its variation (B) and fill bars."""
import json, sys, numpy as np, collections
INST = ['kick', 'snare', 'hat']
def thresh(x):
    # 2-cluster split of log strengths (hits vs bleed / silence)
    v = np.log(np.asarray(x) + 1e-6); lo, hi = np.percentile(v, 30), np.percentile(v, 97)
    for _ in range(30):
        t = (lo + hi) / 2; a = v[v < t]; b = v[v >= t]
        if len(a) == 0 or len(b) == 0: break
        lo, hi = a.mean(), b.mean()
    return np.exp((lo + hi) / 2), np.exp(hi)
def load(p):
    r = json.load(open(p)); F = {k: np.array(r['F'][k]) for k in r['F']}
    T = {}; H = {}; hits = {}
    cand = {k: F[k] > 3.0 for k in INST}
    def top(k, mask):
        lv = F[k + '_lvl'][cand[k] & mask]
        return np.percentile(lv, 97) - 1.5 if len(lv) > 20 else np.percentile(F[k + '_lvl'][cand[k]], 97) - 1.5
    H['kick'] = top('kick', np.ones_like(cand['kick']))
    kickish = cand['kick'] & (F['kick_lvl'] > H['kick'] - 12)
    H['snare'] = top('snare', ~kickish)
    snareish = cand['snare'] & (F['snare_lvl'] > H['snare'] - 12) & ~(kickish & (F['snare_lvl'] < H['snare'] - 4))
    H['hat'] = top('hat', ~snareish & ~kickish)
    for k in INST: T[k] = H[k] - 12.0; hits[k] = cand[k] & (F[k + '_lvl'] > T[k])
    hits['snare'] &= ~(hits['kick'] & (F['snare_lvl'] < H['snare'] - 4))
    # hat under a snare / kick: undecidable from the audio, so a hat there counts only if the hat pulse runs through it
    amb = hits['snare'] | hits['kick']
    hh = hits['hat'] & ~amb
    for j in range(2, len(hh) - 2):
        if amb[j] and hits['hat'][j]: hits['hat'][j] = hh[j - 2] and hh[j + 2]
    best = None
    for ph in range(16):
        n = (len(F['kick']) - ph) // 16
        kk = hits['kick'][ph:ph + n * 16].reshape(n, 16); sn = hits['snare'][ph:ph + n * 16].reshape(n, 16)
        sc = kk[:, 0].sum() + max(sn[:, 4].sum() + sn[:, 12].sum(), 2 * sn[:, 8].sum()) - 0.7 * sn[:, 0].sum() - 0.3 * kk[:, 4].sum() * 0
        if best is None or sc > best[0]: best = (sc, ph, n)
    _, ph, n = best
    bars = []
    for b in range(n):
        s = ph + b * 16; bar = {}
        for k in INST:
            st = ''
            for i in range(16):
                j = s + i
                if not hits[k][j]: st += '.'
                else:
                    d = F[k + '_lvl'][j] - H[k]; st += 'X' if d > 1.5 else 'x' if d > -2.5 else 'o' if d > -7 else 'g'
            bar[k] = st
        bars.append(bar)
    return dict(tempo=r['tempo'], bars=bars, rms=r['rms'], low=r['low'], T=T, H=H)
def key(bar): return tuple(''.join('.' if ch == '.' else '#' for ch in bar[k]) for k in INST)
def nh(bar, k): return sum(c != '.' for c in bar[k])
def ham(a, b): return sum(x != y for k in INST for x, y in zip(key(a)[INST.index(k)], key(b)[INST.index(k)]))
def merge(bars):
    """per step: majority hit/rest, velocity = most common letter among the hits"""
    out = {}
    for k in INST:
        st = ''
        for i in range(16):
            cs = [b[k][i] for b in bars]; hit = [c for c in cs if c != '.']
            st += collections.Counter(hit).most_common(1)[0][0] if len(hit) * 2 > len(cs) else '.'
        out[k] = st
    return out
def extract(p):
    d = load(p); bars = [b for b in d['bars'] if nh(b, 'kick') + nh(b, 'snare') >= 2]
    cnt = collections.Counter(key(b) for b in bars)
    # A: the most common bar shape; group bars within 3 steps of it
    ka = cnt.most_common(1)[0][0]; A = [b for b in bars if ham(b, {k: ''.join(ka[i]) for i, k in enumerate(INST)}) <= 3]
    gA = merge(A)
    rest = [b for b in bars if 3 < ham(b, gA) <= 8 and abs(nh(b, 'snare') - nh(gA, 'snare')) <= 2 and nh(b, 'snare') >= 1 and nh(b, 'kick') >= 2]
    if rest:
        kb = collections.Counter(key(b) for b in rest).most_common(1)[0][0]
        B = [b for b in rest if ham(b, {k: kb[i] for i, k in enumerate(INST)}) <= 2]; gB = merge(B)
    else: gB, B = gA, []
    # fills: busy bars (>= 3 more kick+snare hits than A), merged around the most common busy shape
    busy = [b for b in bars if nh(b, 'snare') + nh(b, 'kick') >= nh(gA, 'snare') + nh(gA, 'kick') + 3]
    if busy:
        kf = collections.Counter(key(b) for b in busy).most_common(1)[0][0]
        Fb = [b for b in busy if ham(b, {k: kf[i] for i, k in enumerate(INST)}) <= 4]; gF = merge(Fb)
    else: gF, Fb = None, []
    return dict(tempo=d['tempo'], A=gA, nA=len(A), B=gB, nB=len(B), F=gF, nF=len(Fb), busy=len(busy), bars=len(bars))
if __name__ == '__main__':
    for p in sys.argv[1:]:
        e = extract(p)
        print('== %s %.1f BPM bars %d  A x%d B x%d fill x%d (busy %d)' % (p, e['tempo'], e['bars'], e['nA'], e['nB'], e['nF'], e['busy']))
        for t in ('A', 'B', 'F'):
            if e[t]: print('  %s K %s  S %s  H %s' % (t, e[t]['kick'], e[t]['snare'], e[t]['hat']))
