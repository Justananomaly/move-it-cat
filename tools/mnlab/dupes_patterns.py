"""MN lab: near-duplicate grooves. Similarity = weighted overlap of (bar A/B, step, drum) hits, velocity-weighted."""
import re, sys, itertools
VEL = {'X': 127, 'x': 100, 'o': 72, 'g': 48}
def parse(path):
    s = open(path).read(); out = []
    for m in re.finditer(r'\{ "([^"]+)", (\d+), \{(.*?)\} \} \}', s, re.S):
        hits = {}
        for l in re.finditer(r'\{(\w+),(E|"[^"]*"),(E|"[^"]*")', m.group(3)):
            for bi, pat in enumerate((l.group(2), l.group(3))):
                p = '.' * 16 if pat == 'E' else pat.strip('"')
                for i, ch in enumerate(p):
                    if ch in VEL: hits[(bi, i, l.group(1))] = VEL[ch]
        out.append((m.group(1), int(m.group(2)), hits))
    return out
def sim(a, b):
    ks = set(a) | set(b)
    num = sum(min(a.get(k, 0), b.get(k, 0)) for k in ks); den = sum(max(a.get(k, 0), b.get(k, 0)) for k in ks)
    return num / den if den else 1
if __name__ == '__main__':
    P = parse(sys.argv[1]); print(len(P), 'grooves')
    pairs = sorted(((sim(a[2], b[2]), a[0], b[0], a[1], b[1]) for a, b in itertools.combinations(P, 2)), reverse=True)
    for p in pairs[:18]: print('%.2f  %-20s ~  %-20s  (%d / %d BPM)' % p)
