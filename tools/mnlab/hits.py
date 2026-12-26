"""MN lab: one median reference hit per drum (kick / snare / closed hat) from a drums-only stem. Uses grid2's per-step
classification: kick = kick-only steps, snare = snare steps without a kick, hat = hat-only steps. Each hit is aligned on its
onset (peak of the rise) and the sample-wise median of up to 60 hits is written as a WAV one-shot (kitlab reference)."""
import sys, os, json, numpy as np, subprocess, wave
import grid2
SR = 44100
def write_wav(p, x):
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.9, -1, 1); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
def classify(npz):
    d = np.load(npz); post, pre = d['post'], d['pre']
    L = 10 * np.log10(post + 1e-9); Lr = L - np.percentile(L, 99, axis=0); R = 10 * np.log10((post + 1e-9) / (pre + 1e-9))
    kL, mL, hL = Lr[:, 0:3].mean(1), Lr[:, 5:10].mean(1), Lr[:, 10:12].mean(1)
    kR, mR, hR = R[:, 0:3].mean(1), R[:, 5:10].mean(1), R[:, 10:12].mean(1)
    kick = (kR > 9) & (kL > -14); sn = (mR > 9) & (mL > -12)
    hat = (hR > 8) & (hL > -42) & ~kick & ~(mR > 6)
    big = kick | sn
    kick_only = kick & ~sn & ~np.roll(big, -1) & ~np.roll(big, -2)  # kick with a clean tail (hats may tick over it)
    snare_only = sn & ~kick & ~np.roll(big, -1)
    kick_snare = kick & sn & (mL > np.percentile(mL[sn], 60) if sn.any() else False) & ~np.roll(big, -1)
    return kick_only, snare_only, hat & ~np.roll(big, -1), kick_snare
def run(name, mp3, outdir):
    r = json.load(open(name + '.json')); p16 = 60 / r['tempo'] / 4
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-t', '250', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32)
    K, S, H, KS = classify(name + '.npz'); os.makedirs(outdir, exist_ok=True); info = {}
    def median_hit(m, secs, low_align=False):
        idx = np.where(m)[0]; segs = []
        for s in idx[np.linspace(0, len(idx) - 1, min(60, len(idx))).astype(int)] if len(idx) else []:
            t = r['t0'] + s * p16; a = int((t - 0.02) * SR); seg = y[a:a + int((secs + 0.04) * SR)]
            if len(seg) < int((secs + 0.04) * SR): continue
            e = np.abs(seg[:int(0.06 * SR)]); on = int(np.argmax(e > 0.3 * e.max()))
            seg = y[a + on - 40:a + on - 40 + int(secs * SR)]
            if len(seg) == int(secs * SR): segs.append(seg)
        return (np.median(np.array(segs), axis=0), len(segs)) if len(segs) >= 5 else (None, len(segs))
    if S.sum() < 10 and KS.sum() >= 10:      # 4-on-the-floor: every snare sits on a kick - take (kick + snare) minus the kick
        ks, n1 = median_hit(KS, 0.45); kk, n2 = median_hit(K, 0.45)
        if ks is not None and kk is not None:
            # programmed drums: the kick is the same sample every time; align by cross-correlation of the first 30 ms, subtract
            w = int(0.03 * SR); c = np.correlate(ks[:w * 2], kk[:w], 'valid'); sh = int(np.argmax(c))
            kk2 = np.zeros_like(ks); kk2[sh:] = kk[:len(ks) - sh]; g = np.dot(ks, kk2) / (np.dot(kk2, kk2) + 1e-9)
            snr = ks - min(1.0, max(0.0, g)) * kk2
            write_wav(os.path.join(outdir, 'snare.wav'), snr); info['snare'] = 'kick+snare %d minus kick %d' % (n1, n2); S = S & False
    for lab, m, secs in (('kick', K, 0.5), ('snare', S, 0.45), ('closed hat', H, 0.12)):
        idx = np.where(m)[0]; segs = []
        for s in idx[np.linspace(0, len(idx) - 1, min(60, len(idx))).astype(int)] if len(idx) else []:
            t = r['t0'] + s * p16; a = int((t - 0.02) * SR); seg = y[a:a + int((secs + 0.04) * SR)]
            if len(seg) < int((secs + 0.04) * SR): continue
            e = np.abs(seg[:int(0.06 * SR)]); on = int(np.argmax(e > 0.3 * e.max()))
            seg = y[a + on - 40:a + on - 40 + int(secs * SR)]
            if len(seg) == int(secs * SR): segs.append(seg)
        if len(segs) >= 5:
            M = np.median(np.array(segs), axis=0); write_wav(os.path.join(outdir, lab + '.wav'), M); info[lab] = len(segs)
    json.dump(info, open(os.path.join(outdir, 'hits.json'), 'w')); return info
if __name__ == '__main__': print(sys.argv[1], run(sys.argv[1], sys.argv[2], sys.argv[3]))
