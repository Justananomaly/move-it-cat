"""MN lab: transcribe a drums-only stem to a 16-step grid (kick / snare / closed hat).
Reproducible: python3 transcribe.py file.mp3 -> json with per-bar hits + strengths."""
import sys, json, numpy as np, librosa, scipy.signal as ss
SR = 44100
def band_env(y, lo, hi, hop):
    sos = ss.butter(4, [lo, hi] if lo > 0 else hi, btype='band' if lo > 0 else 'low', fs=SR, output='sos')
    z = ss.sosfilt(sos, y).astype(np.float32)
    e = np.sqrt(np.convolve(z**2, np.ones(hop)/hop, 'same'))[::hop]
    return e
def analyse(path):
    import subprocess
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-t', '250', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).copy(); del raw
    hop = 256
    oenv = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop, n_fft=1024, n_mels=64)
    tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=SR, hop_length=hop, tightness=400, units='frames')
    tempo = float(np.atleast_1d(tempo)[0])
    bt = librosa.frames_to_time(beats, sr=SR, hop_length=hop)
    # regularise: fit a straight beat line through the tracked beats (these are programmed, steady-tempo drums)
    per = 60.0 / tempo
    ph = np.median((bt - bt[0]) % per); t0 = bt[0] + ph
    # refine period by least squares over beat indices
    idx = np.round((bt - t0) / per); A = np.vstack([idx, np.ones_like(idx)]).T
    per, t0 = np.linalg.lstsq(A, bt, rcond=None)[0]
    while t0 - per > 0: t0 -= per
    envs = {'kick': band_env(y, 0, 110, hop), 'snb': band_env(y, 170, 450, hop), 'snn': band_env(y, 3500, 8000, hop),
            'hat': band_env(y, 9000, 16000, hop)}
    fr = SR / hop
    D = {k: np.maximum(0, np.diff(v, prepend=v[0])) for k, v in envs.items()}   # rise per frame (onset strength)
    tot = D['kick'] / (D['kick'].max() + 1e-9) + D['snb'] / (D['snb'].max() + 1e-9) + D['hat'] / (D['hat'].max() + 1e-9)
    # refine the 16th grid: search period (+-0.5%) and offset so the onsets sit on the grid
    best = None
    for pf in np.linspace(0.995, 1.005, 41):
        p16 = per * pf / 4
        n = int((len(tot) / fr) / p16) - 2
        for off in np.linspace(0, p16, 24, endpoint=False):
            idx = np.round((off + np.arange(n) * p16) * fr).astype(int)
            sc = tot[idx].sum() + 0.5 * tot[np.clip(idx + 1, 0, len(tot) - 1)].sum()
            if best is None or sc > best[0]: best = (sc, p16, off, n)
    _, p16, t0, nsteps = best; per = p16 * 4
    def flux(d):   # strongest rise within -12 .. +23 ms of the step
        out = np.zeros(nsteps)
        for s_ in range(nsteps):
            t = t0 + s_ * p16; a_ = max(0, int((t - 0.012) * fr)); b_ = int((t + 0.023) * fr) + 1
            out[s_] = d[a_:b_].max() if a_ < len(d) else 0
        return out
    def rise(e, sustain=False):   # dB jump: loudest 50 ms after the step vs the 50 ms before it (kick tails don't mask the snare / hat)
        out = np.zeros(nsteps); lvl = np.zeros(nsteps); e2 = e.astype(np.float64) ** 2 + 1e-12
        for s_ in range(nsteps):
            t = t0 + s_ * p16; a_ = int((t - 0.010) * fr); b_ = int((t + 0.045) * fr) + 1; c_ = int((t - 0.06) * fr); d_ = int((t - 0.012) * fr)
            if c_ < 0 or b_ >= len(e2): continue
            post = e2[a_:b_].max(); pre = e2[c_:d_].mean()
            out[s_] = 10 * np.log10(post / pre)
            lvl[s_] = 10 * np.log10(e2[a_:int((t + 0.08) * fr) + 1].mean() if sustain else post)   # snare / hat: body over 80 ms, not the click
        return out, lvl
    F = {}
    for k, band in (('kick', 'kick'), ('snare', 'snn'), ('hat', 'hat'), ('body', 'snb')):
        F[k], F[k + '_lvl'] = rise(envs[band], k in ('snare', 'hat'))
    nmf_info = []
    # loudness of the whole stem (for level matching)
    rms = 20*np.log10(np.sqrt(np.mean(y**2)) + 1e-9)
    low = band_env(y, 0, 120, hop); lowdb = 20*np.log10(np.sqrt(np.mean(low**2)) + 1e-9)
    return dict(nmf=nmf_info, tempo=float(60/per), t0=float(t0), steps=nsteps, F={k: v.tolist() for k, v in F.items()}, rms=float(rms), low=float(lowdb))
if __name__ == '__main__':
    r = analyse(sys.argv[1]); json.dump(r, open(sys.argv[2], 'w')); print(sys.argv[1], round(r['tempo'],2), r['steps'], round(r['rms'],1), round(r['low'],1))
