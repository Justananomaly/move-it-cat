"""MN lab survey: loudness / low end of every kit, full mix and each main voice solo, on a reference groove."""
import subprocess, sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from metrics import stats
D = os.path.dirname(os.path.abspath(__file__))
def run(mc, pc, kit, style="Retro Heart", solo=-1, bars=8, bpm=110):
    out = "/tmp/_mn_%d_%d.f32" % (kit, solo) if os.path.isdir("/tmp") else "x.f32"
    out = os.path.join(D, "_r_%d_%d.f32" % (kit, solo))
    subprocess.run([os.path.join(D, "render_mix"), mc, pc, str(kit), style, str(bpm), str(bars), out, "70", str(solo)], check=True)
    s = stats(out); os.remove(out); return s
VO = {"mix": -1, "kick": 36, "snare": 37, "clap": 38, "chat": 40, "ohat": 41}
def survey(mc, pc, kits, style="Retro Heart"):
    R = {}
    for k in kits:
        R[k] = {n: run(mc, pc, k, style, s) for n, s in VO.items()}
    return R
if __name__ == "__main__":
    mc, pc = sys.argv[1], sys.argv[2]; n = int(sys.argv[3])
    R = survey(mc, pc, range(n)); json.dump(R, open(sys.argv[4], "w"))
    for k in range(n):
        r = R[k]; print("%2d" % k, " ".join("%s %5.1f" % (v, r[v]["lufs"]) for v in VO), "| mixlow %5.1f kicklow %5.1f" % (r["mix"]["low"], r["kick"]["low"]))
