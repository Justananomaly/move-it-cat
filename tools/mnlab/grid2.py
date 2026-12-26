"""MN lab: classify every 16th step of a drum stem as kick / snare / hat from its onset spectrum, then find bars."""
import sys, numpy as np, collections
import grid
INST = grid.INST
def vel(d): return 'X' if d > -2 else 'x' if d > -6 else 'o' if d > -11 else 'g'
def load(p):
    d = np.load(p); post, pre = d['post'], d['pre']
    L = 10 * np.log10(post + 1e-9); Lr = L - np.percentile(L, 99, axis=0); R = 10 * np.log10((post + 1e-9) / (pre + 1e-9))
    lo, mid, hi = slice(0, 3), slice(5, 10), slice(10, 12)
    kL, mL, hL = Lr[:, lo].mean(1), Lr[:, mid].mean(1), Lr[:, hi].mean(1)
    kR, mR, hR = R[:, lo].mean(1), R[:, mid].mean(1), R[:, hi].mean(1)
    kick = (kR > 9) & (kL > -14)
    snare = (mR > 9) & (mL > -12) & ~(kick & (mL < np.percentile(mL[kick], 50) + 4))   # a kick's own mids aren't a snare
    hatc = (hR > 8) & (hL > -42)
    hs = hatc & ~kick & ~snare
    hat = hs.copy()
    for j in range(2, len(hat) - 2):                          # a hat under a kick / snare: only if the hat pulse runs through
        if hatc[j] and (kick[j] or snare[j]): hat[j] = (hs[j - 2] and hs[j + 2]) or (hs[j - 1] and hs[j + 1])
    hv = hL - (np.median(hL[hat]) if hat.sum() > 10 else 0) - 4   # median hat = 'x'
    hits = {'kick': kick, 'snare': snare, 'hat': hat}
    lv = {'kick': kL, 'snare': mL - (np.percentile(mL[snare], 90) if snare.sum() > 10 else 0), 'hat': hv}
    best = None
    for ph in range(16):
        n = (len(kick) - ph) // 16
        kk = kick[ph:ph + n * 16].reshape(n, 16); sn = snare[ph:ph + n * 16].reshape(n, 16)
        sc = kk[:, 0].sum() + max(sn[:, 4].sum() + sn[:, 12].sum(), 2 * sn[:, 8].sum()) - 0.7 * sn[:, 0].sum()
        if best is None or sc > best[0]: best = (sc, ph, n)
    _, ph, n = best
    bars = []
    for b in range(n):
        s = ph + b * 16
        bars.append({k: ''.join(vel(lv[k][s + i]) if hits[k][s + i] else '.' for i in range(16)) for k in INST})
    return dict(tempo=float(d['tempo']), bars=bars)
grid.load = load
if __name__ == '__main__' and sys.argv[1] != '-2':
    for p in sys.argv[1:]:
        e = grid.extract(p)
        print('== %s %.1f BPM bars %d  A x%d B x%d fill x%d (busy %d)' % (p, e['tempo'], e['bars'], e['nA'], e['nB'], e['nF'], e['busy']))
        for t in ('A', 'B', 'F'):
            if e[t]: print('  %s K %s  S %s  H %s' % (t, e[t]['kick'], e[t]['snare'], e[t]['hat']))

def ks(b): return b['kick'].replace('X','#').replace('x','#').replace('o','#').replace('g','#') + '|' + ''.join('.' if c == '.' else '#' for c in b['snare'])
def hamks(a, b): return sum(x != y for x, y in zip(a, b))
def extract2(p):
    d = load(p); bars = [b for b in d['bars'] if grid.nh(b, 'kick') + grid.nh(b, 'snare') >= 3 and grid.nh(b, 'snare') >= 1]
    cnt = collections.Counter(ks(b) for b in bars)
    ka = cnt.most_common(1)[0][0]; A = [b for b in bars if hamks(ks(b), ka) <= 1]; gA = grid.merge(A)
    nA = grid.nh(gA, 'kick') + grid.nh(gA, 'snare')
    kb = [(k, n) for k, n in cnt.most_common() if 2 <= hamks(k, ka) <= 5 and n >= 2]
    if kb: B = [b for b in bars if hamks(ks(b), kb[0][0]) <= 1]; gB = grid.merge(B)
    else: B, gB = [], gA
    busy = [b for b in bars if grid.nh(b, 'kick') + grid.nh(b, 'snare') >= nA + 3]
    if busy:
        kf = collections.Counter(ks(b) for b in busy).most_common(1)[0][0]
        Fb = [b for b in busy if hamks(ks(b), kf) <= 3]; gF = grid.merge(Fb)
    else: Fb, gF = [], None
    return dict(tempo=d['tempo'], A=gA, nA=len(A), B=gB, nB=len(B), F=gF, nF=len(Fb), busy=len(busy), bars=len(bars), all=bars)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == '-2':
    for p in sys.argv[2:]:
        e = extract2(p)
        print('== %s %.1f BPM bars %d  A x%d B x%d fill x%d (busy %d)' % (p, e['tempo'], e['bars'], e['nA'], e['nB'], e['nF'], e['busy']))
        for t in ('A', 'B', 'F'):
            if e[t]: print('  %s K %s  S %s  H %s' % (t, e[t]['kick'], e[t]['snare'], e[t]['hat']))
def phrase_ends(p, e):
    """turnaround bars: bars just before a phrase boundary (every 4 bars, phase found from where the bars change most)"""
    d = load(p); bars = d['bars']; gA = e['A']
    diff = [grid.nh(b, 'kick') + grid.nh(b, 'snare') - (grid.nh(gA, 'kick') + grid.nh(gA, 'snare')) for b in bars]
    best = max(range(4), key=lambda ph: sum(diff[i] for i in range(ph, len(bars), 4)))
    ends = [bars[i] for i in range(best, len(bars), 4) if diff[i] >= 1]
    return ends
