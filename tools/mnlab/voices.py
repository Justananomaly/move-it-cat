"""MN lab: loudness (K-weighted, ungated) and low end (<120 Hz) of every kit voice, one dry hit at vel 110."""
import numpy as np, scipy.signal as ss, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import KB, KH, SR
def voice_stats(path):
    x = np.fromfile(path, np.float32)[:SR]            # first second of the hit
    y = ss.sosfilt(KH, ss.lfilter(KB[0], KB[1], x))
    l = -0.691 + 10 * np.log10(np.mean(y ** 2) * 2 + 1e-12)
    lo = ss.sosfilt(ss.butter(4, 120, 'low', fs=SR, output='sos'), x)
    return l, 10 * np.log10(np.mean(lo ** 2) + 1e-12)
def table(d, nk):
    return [[voice_stats(os.path.join(d, 'k%02d_v%02d.f32' % (k, v))) for v in range(17)] for k in range(nk)]
if __name__ == '__main__':
    T = table(sys.argv[1], int(sys.argv[2])); json.dump(T, open(sys.argv[3], 'w'))
