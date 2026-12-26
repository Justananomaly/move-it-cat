"""MN lab: near-duplicate fills - capture each fill's bar (minus the groove bar) and compare velocity-weighted (16th, drum) hits."""
import subprocess, itertools, sys, collections
def cap(pc, style, fill):
    out = subprocess.run(['./fillcap', pc, style, fill], capture_output=True, text=True).stdout.split('\n')
    bars = collections.defaultdict(dict)
    for l in out:
        if not l: continue
        p, n, v = map(int, l.split()); bar, st = p // 96, (p % 96) // 6
        if bar < 4: bars[bar][(st, n)] = max(bars[bar].get((st, n), 0), v)
    g = bars[0]; f = bars[1]
    return {k: v for k, v in f.items() if k not in g}
def sim(a, b):
    ks = set(a) | set(b); den = sum(max(a.get(k, 0), b.get(k, 0)) for k in ks)
    return sum(min(a.get(k, 0), b.get(k, 0)) for k in ks) / den if den else 1
if __name__ == '__main__':
    pc = sys.argv[1]; fills = sys.argv[2].split('|')
    res = {}
    for style in ('Retro Heart', 'Midnight Call', 'Chrome Rush'):
        F = {f: cap(pc, style, f) for f in fills}
        for a, b in itertools.combinations(fills, 2): res.setdefault((a, b), []).append(sim(F[a], F[b]))
    for (a, b), s in sorted(res.items(), key=lambda x: -sum(x[1]))[:14]: print('%.2f  %-18s ~ %s' % (sum(s) / len(s), a, b))
