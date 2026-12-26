"""MN lab: near-duplicate kits. Each voice: log-mel envelope of the first 400 ms of one hit (level included); kit distance =
mean voice distance in dB over the 17 voices."""
import numpy as np, librosa, itertools, sys, os, json
SR = 44100
def feat(p):
    x = np.fromfile(p, np.float32)[:int(0.4 * SR)]
    M = librosa.feature.melspectrogram(y=x, sr=SR, n_fft=2048, hop_length=1024, n_mels=40)
    return 10 * np.log10(M + 1e-10)
def kitfeats(d, nk):
    return [[feat(os.path.join(d, 'k%02d_v%02d.f32' % (k, v))) for v in range(17)] for k in range(nk)]
def dist(a, b):
    out = []
    for x, y in zip(a, b):
        m = np.maximum(x, y) > (max(x.max(), y.max()) - 60)          # ignore the silence both share
        out.append(np.abs(x - y)[m].mean() if m.any() else 0)
    return float(np.mean(out)), out
if __name__ == '__main__':
    names = json.loads(sys.argv[3]); F = kitfeats(sys.argv[1], int(sys.argv[2]))
    D = sorted(((dist(F[a], F[b])[0], names[a], names[b]) for a, b in itertools.combinations(range(len(F)), 2)))
    for d in D[:14]: print('%5.2f dB  %-18s ~ %s' % d)
    print('median pair distance %.2f dB' % np.median([d[0] for d in D]))
