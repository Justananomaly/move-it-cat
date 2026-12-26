"""MN lab metrics: approximate BS.1770 loudness (K-weighted, ungated) and low-end level of a stereo f32 render."""
import numpy as np, scipy.signal as ss
SR = 44100
def _kw():
    # stage 1: high shelf +4 dB around 1.68 kHz (RBJ), stage 2: 2nd-order high-pass at 38 Hz
    A = 10**(4/40); w = 2*np.pi*1681.97/SR; al = np.sin(w)/2*np.sqrt(2)
    cs = np.cos(w)
    b = [A*((A+1)+(A-1)*cs+2*np.sqrt(A)*al), -2*A*((A-1)+(A+1)*cs), A*((A+1)+(A-1)*cs-2*np.sqrt(A)*al)]
    a = [(A+1)-(A-1)*cs+2*np.sqrt(A)*al, 2*((A-1)-(A+1)*cs), (A+1)-(A-1)*cs-2*np.sqrt(A)*al]
    hp = ss.butter(2, 38, 'high', fs=SR, output='sos')
    return (np.array(b)/a[0], np.array(a)/a[0]), hp
KB, KH = _kw()
def load(p):
    x = np.fromfile(p, np.float32).reshape(-1, 2); return x
def lufs(x):
    y = ss.sosfilt(KH, ss.lfilter(KB[0], KB[1], x, axis=0), axis=0)
    return -0.691 + 10*np.log10(np.mean(np.sum(y**2, axis=1)) + 1e-12)
def low(x, hz=120):
    sos = ss.butter(4, hz, 'low', fs=SR, output='sos'); m = x.mean(axis=1)
    return 20*np.log10(np.sqrt(np.mean(ss.sosfilt(sos, m)**2)) + 1e-12)
def stats(p):
    x = load(p); return dict(lufs=lufs(x), low=low(x), peak=20*np.log10(np.abs(x).max()+1e-12))
