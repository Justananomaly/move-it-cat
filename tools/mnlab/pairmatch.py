"""MN lab pair match: each MN kit with its own MN groove (full chain, kit FX included) is trimmed to the average loudness (K-weighted)
and bass (<120 Hz) of the vintage kit + groove pairs. Kit volume moves the whole kit, the kick level fine-tunes the bass.
Limits: kit volume <= 100, kick level <= 100, kit volume never more than +3 dB / -3 dB from where voice matching left it."""
import sys, os, subprocess, importlib
LAB = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LAB)
import levelmatch as L, survey
REPO = L.REPO
VINT = [("Neon Skyline", "Retro Heart"), ("Autodrive", "Autodrive"), ("After Hours", "After Hours"), ("Mountain Gate", "The Mountain"), ("Sunset Kids", "Sunset Kids"),
        ("Velvet Vice", "Velvet Vice"), ("Speedboat Dusk", "Speedboat Dusk"), ("Endless Summer", "Endless Summer"), ("Darkwave Drive", "Neon Noir"), ("Outrun Chrome", "Chrome Rush")]
MN = [("MN Dark Pulse", "MN Dark Pulse"), ("MN Midnight Run", "MN Midnight Run"), ("MN Chrome Cruise", "MN Pickup Pulse"), ("MN Turbo Ghost", "MN Turbo Ghost"), ("MN Neon Syncopate", "MN Neon Syncopate")]
def rebuild(nk):
    subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'kits.py')], check=True, capture_output=True)
    subprocess.run(['cc', '-O2', '-fPIC', '-shared', '-o', os.path.join(LAB, 'mc.so'), os.path.join(REPO, 'move-it-cat', 'move_it_cat.c'), '-lm'], check=True)
def meas(kitname, style, names):
    k = names.index(kitname); return survey.run(os.path.join(LAB, 'mc.so'), os.path.join(LAB, 'pc.so'), k, style, bars=4)
if __name__ == '__main__':
    K = L.load_kits(); names = [k['name'] for k in K]; rebuild(len(K))
    V = [meas(k, s, names) for k, s in VINT]; TL = sum(v['lufs'] for v in V) / len(V); TB = sum(v['low'] for v in V) / len(V)
    print('vintage targets: LUFS %.2f  low %.2f' % (TL, TB))
    start = {k: (L.load_kits()[names.index(k)]['g'][0]) for k, _ in MN}
    kstart = {k: (L.load_kits()[names.index(k)]['v']['kick'][5]) for k, _ in MN}
    for it in range(4):
        K = L.load_kits()
        for k, st in MN:
            r = meas(k, st, names); dl, db = r['lufs'] - TL, r['low'] - TB
            g0 = K[names.index(k)]['g'][0]; kl = K[names.index(k)]['v']['kick'][5]
            ng = int(round(g0 * 10 ** (-dl / 20 / 1.5))); ng = max(int(start[k] * 10 ** (-3 / 20 / 1.5)), min(100, min(int(start[k] * 10 ** (3 / 20 / 1.5)) + 1, ng)))
            if ng != g0: L.write_g0(k, ng)
            # bass: absolute target. The kit-volume step above already moves the bass by the same amount, so what is left to fix is db - (gain just applied)
            gain_db = 20 * 1.5 * __import__('math').log10(ng / g0) if g0 else 0
            resid = db + gain_db
            nk = max(int(kstart[k] * 10 ** (-1.5 / 20)), min(100, int(kstart[k] * 10 ** (1.5 / 20)) + 1, int(round(kl * 10 ** (-resid / 20))))) if abs(resid) > 0.4 else kl   # kick stays within 1.5 dB of its voice-matched level
            if nk != kl: L.write_voice(k, 'kick', 5, nk)
            if it == 3: print('%-18s with %-18s LUFS %+.2f  bass %+.2f  (kit vol %d, kick %d)' % (k, st, dl, db, ng, nk))
        rebuild(len(K))
