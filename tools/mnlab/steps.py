"""MN lab: per-16th-step onset spectra (12 bands) on the grid found by transcribe.py -> npz"""
import json, sys, numpy as np, subprocess
SR = 44100
EDGES = [30, 60, 100, 150, 250, 400, 700, 1200, 2000, 3500, 6000, 10000, 16000]
def bands(seg):
    X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=4096)) ** 2; f = np.fft.rfftfreq(4096, 1 / SR)
    return np.array([X[(f >= a) & (f < b)].sum() for a, b in zip(EDGES[:-1], EDGES[1:])])
def run(js, mp3, out):
    r = json.load(open(js))
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-t', '250', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32); p16 = 60 / r['tempo'] / 4; n = r['steps']
    post = np.zeros((n, 12)); pre = np.zeros((n, 12))
    for s in range(n):
        t = r['t0'] + s * p16; a = int((t - 0.005) * SR); c = int((t - 0.065) * SR)
        if c < 0 or a + int(0.075 * SR) > len(y): continue
        post[s] = bands(y[a:a + int(0.075 * SR)]); pre[s] = bands(y[c:c + int(0.055 * SR)])
    np.savez(out, post=post, pre=pre, tempo=r['tempo'])
if __name__ == '__main__': run(*sys.argv[1:4])
