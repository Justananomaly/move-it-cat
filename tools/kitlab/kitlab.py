#!/usr/bin/env python3
"""Move it, Cat! kit lab - compare the factory kits against reference drum recordings and tune them toward them.

What it does
  1. builds the module engine (move-it-cat/move_it_cat.c) and a small renderer (render_jobs.c)
  2. loads your reference one-shots (WAV files, one folder per reference drum machine)
  3. renders each Move it, Cat! voice dry (no verb / glue / chorus / FX), one hit at velocity 110
  4. measures both: pitch, pitch drop, decay, brightness (spectral centroid), noisiness (spectral flatness)
     and loudness relative to the kit's kick
  5. 'compare' writes a side-by-side report; 'tune' searches each voice's Tune / Decay / Tone / Pitch Sweep /
     Noise / Level for the closest measured match, writes kits_data_tuned.py, before/after/reference WAVs and a report

It only ever changes the same per-voice values you can edit on the device. Nothing is sampled or copied from the
references: they are measured, and the synth voices are nudged toward the measurements.

usage
  python3 tools/kitlab/kitlab.py compare  config.json
  python3 tools/kitlab/kitlab.py tune     config.json
  python3 tools/kitlab/kitlab.py selftest            # proves the tuner recovers known changes (no references needed)

config.json
  { "references": { "A": "refs/machine_a", "B": "refs/machine_b" },  # folders of WAV one-shots
    "kits": { "Neon Skyline": "A", "Hexagon Sunset": "B" },          # which reference each kit is tuned toward
    "amount": 1.0,                       # 0..1: how far to move from the current kit sound toward the match
    "lock": {"kick": ["decay"]},         # optional: per-voice settings the tuner must leave alone
    "match_level": true,                 # also balance each voice's level against the kit's kick
    "out": "kitlab_out" }
  A folder may hold voices.json ({"kick": "BD.wav", "chat": "HH closed.wav", ...}) to map files explicitly;
  otherwise file names are matched (kick/bd, snare/sd, clap/cp, rim/rs, closed hat/ch, open hat/oh, low/mid/high/floor
  tom, cowbell/cb, tambourine/shaker, conga, crash, ride, snap).
"""
import os, sys, json, re, subprocess, shutil, tempfile, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
SR = 44100
VOICES = ["kick","snare","clap","rim","chat","ohat","ltom","mtom","htom","ftom","cowbell","shaker","conga","crash","zap","snap","ride"]
TONAL = {"kick","snare","rim","ltom","mtom","htom","ftom","cowbell","conga","zap"}
SWEEPY = {"kick","ltom","mtom","htom","ftom","zap","conga"}
SECS = {"chat":0.6,"shaker":0.6,"snap":0.6,"clap":0.8,"rim":0.6,"crash":3.0,"ride":3.0,"ohat":1.5,"kick":1.2,"snare":1.0,"cowbell":0.8}
# kit voice array: hz pitch_env_ms tune decay_ms tone level pan verb sweep noise
IDX = {"tune":2,"decay":3,"tone":4,"level":5,"sweep":8,"noise":9}
LIM = {"tune":(-24,24),"decay":(5,4000),"tone":(0,100),"level":(0,100),"sweep":(0,100),"noise":(0,100)}
STEP = {"tune":2,"decay":1.35,"tone":12,"level":8,"sweep":12,"noise":12}   # decay is multiplicative
ALIASES = [  # (voice, patterns) - checked in order, multi-word first
 ("chat",["closed hat","closed hihat","closed hi hat","hat closed","hihat closed","hi hat closed","hh closed","chh","hhc","ch"]),
 ("ohat",["open hat","open hihat","open hi hat","hat open","hihat open","hi hat open","hh open","ohh","hho","oh"]),
 ("ftom",["floor tom","tom floor","ft"]),
 ("ltom",["low tom","lo tom","tom low","tom lo","lt"]),
 ("mtom",["mid tom","middle tom","tom mid","mt"]),
 ("htom",["high tom","hi tom","tom high","tom hi","ht"]),
 ("rim",["rimshot","rim shot","side stick","sidestick","rim","rs"]),
 ("kick",["bass drum","bassdrum","kick","bd"]),
 ("snare",["snare","sd"]),
 ("clap",["handclap","hand clap","clap","cp"]),
 ("cowbell",["cowbell","cow bell","cb"]),
 ("shaker",["tambourine","tamb","cabasa","shaker"]),
 ("conga",["conga"]),
 ("crash",["crash","cymbal","cy"]),
 ("ride",["ride"]),
 ("snap",["finger snap","snap"]),
]

# ---------------------------------------------------------------- audio io
def read_wav(path):
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    sr, x = wavfile.read(path)
    if x.dtype.kind == "i": x = x.astype(np.float64) / float(np.iinfo(x.dtype).max)
    elif x.dtype.kind == "u": x = (x.astype(np.float64) - 128.0) / 128.0
    else: x = x.astype(np.float64)
    if x.ndim > 1: x = x.mean(axis=1)
    if sr != SR:
        g = math.gcd(int(sr), SR); x = resample_poly(x, SR // g, int(sr) // g)
    return trim(x)

def write_wav(path, x):
    from scipy.io import wavfile
    p = np.max(np.abs(x)) if len(x) else 0
    y = x / p * 0.89 if p > 0 else x
    wavfile.write(path, SR, (np.clip(y, -1, 1) * 32767).astype(np.int16))

def trim(x):
    """start 1 ms before the first sample above -40 dB of the peak"""
    if len(x) == 0: return x
    p = np.max(np.abs(x))
    if p <= 0: return x
    i = int(np.argmax(np.abs(x) > p * 0.01))
    return x[max(0, i - SR // 1000):]

# ---------------------------------------------------------------- features
def env_db(x, win=0.005, hop=0.0025):
    w, h = int(win * SR), int(hop * SR)
    if len(x) < w: x = np.pad(x, (0, w - len(x)))
    c = np.concatenate([[0.0], np.cumsum(x * x)])
    n = (len(x) - w) // h + 1; i = np.arange(n) * h
    e = np.sqrt(np.maximum(c[i + w] - c[i], 0) / w + 1e-20)
    return 20 * np.log10(e + 1e-12), hop

def peak_hz(seg, lo, hi):
    if len(seg) < 32: return None
    n = 1 << 15
    s = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    b = (f >= lo) & (f <= hi)
    if not b.any() or s[b].max() <= 0: return None
    k = np.flatnonzero(b)[np.argmax(s[b])]
    if 0 < k < len(s) - 1:   # parabolic interpolation
        a, bb, c = np.log(s[k-1] + 1e-20), np.log(s[k] + 1e-20), np.log(s[k+1] + 1e-20)
        d = 0.5 * (a - c) / (a - 2 * bb + c) if (a - 2 * bb + c) != 0 else 0
        return max(1.0, float(f[k] + d * (f[1] - f[0])))
    return float(f[k])

def st(hz): return 12 * math.log2(max(hz, 1.0) / 440.0) + 69

def features(x, voice):
    x = trim(np.asarray(x, dtype=np.float64))[: int(SECS.get(voice, 2.0) * SR)]   # same window for reference and render
    e, hop = env_db(x); pk = int(np.argmax(e)); top = e[pk]
    below = np.flatnonzero(e[pk:] > top - 30)
    decay = max(0.003, (below[-1] if len(below) else 0) * hop)
    seg = x[: int(0.2 * SR)]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / SR)
    cen = float(np.sum(fr * sp) / (np.sum(sp) + 1e-20))
    s2 = x[: int(0.1 * SR)]
    p2 = np.abs(np.fft.rfft(s2 * np.hanning(len(s2)))) ** 2; f2 = np.fft.rfftfreq(len(s2), 1 / SR)
    b = (f2 >= 200) & (f2 <= 16000); pb = p2[b] + 1e-20
    flat = float(np.exp(np.mean(np.log(pb))) / np.mean(pb))
    F = {"loud": float(top), "decay": float(decay), "centroid": max(cen, 20.0), "flat": flat,
         "cut": bool(len(x) / SR - decay < 0.02 and e[-1] > top - 24)}   # the file ends while still sounding: decay is a floor
    if voice in TONAL:
        lo, hi = (30, 400) if voice in ("kick","ltom","mtom","htom","ftom") else (60, 1500)
        late = peak_hz(x[int(0.02*SR):int(0.12*SR)], lo, hi)
        early = peak_hz(x[int(0.002*SR):int(0.025*SR)], lo, hi * 3)
        if late: F["pitch"] = st(late)
        if late and early: F["drop"] = st(early) - st(late)
    return F

def loss(o, r, voice, rel=None):
    dd = math.log2(o["decay"] / r["decay"])
    if r.get("cut") and dd > 0: dd = max(0.0, dd - 0.6)   # a reference cut off while loud: "at least this long" (up to ~1.5x is free)
    L = (dd / 0.25) ** 2 + (math.log2(o["centroid"] / r["centroid"]) / 0.25) ** 2 \
        + 0.5 * ((o["flat"] - r["flat"]) / 0.08) ** 2
    if "pitch" in o and "pitch" in r: L += ((o["pitch"] - r["pitch"]) / 1.0) ** 2
    if "drop" in o and "drop" in r and voice in SWEEPY: L += 0.5 * ((o["drop"] - r["drop"]) / 3.0) ** 2
    if rel is not None: L += 0.5 * ((rel[0] - rel[1]) / 1.5) ** 2
    return L

# ---------------------------------------------------------------- engine
class Engine:
    def __init__(self, work):
        self.work = work; os.makedirs(work, exist_ok=True)
        self.so = os.path.join(work, "move_it_cat.so"); self.rj = os.path.join(work, "render_jobs")
        cc = os.environ.get("CC", "cc")
        subprocess.check_call([cc, "-O2", "-fPIC", "-shared", "-o", self.so, os.path.join(ROOT, "move-it-cat", "move_it_cat.c"), "-lm"])
        subprocess.check_call([cc, "-O2", "-o", self.rj, os.path.join(HERE, "render_jobs.c"), "-ldl", "-lm"])
        self.n = 0
    def render(self, jobs):
        """jobs: list of (kit, voice_name, {param: value}) -> list of mono float arrays"""
        d = tempfile.mkdtemp(dir=self.work); lines = []; outs = []
        for i, (k, v, ps) in enumerate(jobs):
            vi = VOICES.index(v); p = os.path.join(d, "j%05d.f32" % i); outs.append(p)
            kv = " ".join("v%02d_%s=%d" % (vi + 1, key, int(round(val))) for key, val in ps.items())
            lines.append("%s %d %d %.2f %s" % (p, k, vi, SECS.get(v, 2.0), kv))
        subprocess.run([self.rj, self.so], input="\n".join(lines) + "\n", text=True, check=True, stderr=subprocess.DEVNULL)
        res = [np.fromfile(p, dtype=np.float32).astype(np.float64) for p in outs]
        shutil.rmtree(d); self.n += len(jobs)
        return res

# ---------------------------------------------------------------- references
def norm_name(s):
    s = os.path.splitext(s)[0].lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"(\D)(\d)", r"\1 \2", s)
    return " " + re.sub(r"\s+", " ", s).strip() + " "

def load_refs(folder):
    m = {}
    vj = os.path.join(folder, "voices.json")
    if os.path.exists(vj):
        for v, f in json.load(open(vj)).items():
            if v in VOICES: m[v] = os.path.join(folder, f)
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(".wav"))
    unmatched = []
    for f in files:
        if os.path.join(folder, f) in m.values(): continue
        n = norm_name(f); hit = None
        for v, pats in ALIASES:
            if any(" " + p + " " in n for p in pats): hit = v; break
        if hit and hit not in m: m[hit] = os.path.join(folder, f)
        elif not hit: unmatched.append(f)
    return {v: read_wav(p) for v, p in m.items()}, {v: os.path.basename(p) for v, p in m.items()}, unmatched

# ---------------------------------------------------------------- kits data
def load_kits():
    import importlib; import kits_data; importlib.reload(kits_data)
    return kits_data.KITS

def params_of(kit, v):
    a = kit["v"][v]; return {k: a[i] for k, i in IDX.items()}

def tunables(v, match_level):
    p = ["tune", "decay", "tone", "noise"] if v in TONAL else ["decay", "tone", "noise"]
    if v in SWEEPY: p.insert(2, "sweep")
    if match_level and v != "kick": p.append("level")
    return p

def write_kits(path, kits_new):
    src = open(os.path.join(ROOT, "tools", "kits_data.py")).read()
    for name, voices in kits_new.items():
        a = src.find('"name":"%s"' % name); assert a >= 0, name
        b = src.find('{"name":', a + 10); b = len(src) if b < 0 else b
        blk = src[a:b]
        for v, arr in voices.items():
            txt = "[" + ",".join(("%g" % x) for x in arr) + "]"
            blk, n = re.subn(r'"%s":\[[^\]]*\]' % v, '"%s":%s' % (v, txt), blk, count=1); assert n == 1, (name, v)
        src = src[:a] + blk + src[b:]
    open(path, "w").write(src)

# ---------------------------------------------------------------- core
def clampv(p, x):
    lo, hi = LIM[p]; return int(round(min(hi, max(lo, x))))

GRID = {"tune": list(range(-24, 25, 3)), "decay": [int(round(10 * 1.45 ** i)) for i in range(14)],
        "tone": list(range(0, 101, 10)), "sweep": list(range(0, 101, 10)), "noise": list(range(0, 101, 10)),
        "level": list(range(0, 101, 10))}
TUNE_RANGE, DECAY_RANGE = 9, 3.0
def candidates(p, cur, scale):
    if scale is None: return sorted(set(GRID[p]) - {int(round(cur))})   # coarse sweep over the whole range
    if p == "decay":
        s = STEP[p] ** scale; c = [cur / s / s, cur / s, cur * s, cur * s * s]
    else:
        s = max(1, STEP[p] * scale); c = [cur - 2 * s, cur - s, cur + s, cur + 2 * s]
    out = sorted({clampv(p, x) for x in c} - {int(round(cur))})
    return out

def run(cfg, mode, log=lambda *a: print(*a, flush=True)):
    out = cfg.get("out", "kitlab_out"); os.makedirs(out, exist_ok=True)
    eng = Engine(os.path.join(out, "_build"))
    kits = load_kits(); names = [k["name"] for k in kits]
    refs = {}
    for key, folder in cfg["references"].items():
        R, files, un = load_refs(folder); refs[key] = (R, {v: features(x, v) for v, x in R.items()}, files)
        log("reference %s: %d voices matched %s%s" % (key, len(R), sorted(R), ("; unmatched: " + ", ".join(un)) if un else ""))
    ml = bool(cfg.get("match_level", True)); amount = float(cfg.get("amount", 1.0))
    targets = []   # (kit index, voice, ref key)
    for kname, key in cfg["kits"].items():
        assert kname in names, "unknown kit: " + kname
        assert key in refs, "unknown reference: " + key
        for v in VOICES:
            if v in refs[key][1]: targets.append((names.index(kname), v, key))
    if not targets: sys.exit("nothing to compare: no kit voices have a matching reference file")
    cur = {(k, v): {p: params_of(kits[k], v)[p] for p in tunables(v, ml)} for k, v, _ in targets}

    def measure(jobs_keys, params):
        xs = eng.render([(k, v, params[i]) for i, (k, v) in enumerate(jobs_keys)])
        return xs, [features(x, v) for x, (k, v) in zip(xs, jobs_keys)]

    keys = [(k, v) for k, v, _ in targets]; refkey = {(k, v): key for k, v, key in targets}
    def rel_target(k, v, F, kickloud):
        R = refs[refkey[(k, v)]][1]
        if not ml or v == "kick" or "kick" not in R or kickloud.get(k) is None: return None
        return (F["loud"] - kickloud[k], R[v]["loud"] - R["kick"]["loud"])
    def lossof(k, v, F, kickloud): return loss(F, refs[refkey[(k, v)]][1][v], v, rel_target(k, v, F, kickloud))

    base_x, base_F = measure(keys, [cur[kv] for kv in keys])
    before = dict(zip(keys, base_F)); before_x = dict(zip(keys, base_x))
    kickloud = {k: F["loud"] for (k, v), F in before.items() if v == "kick"}
    for k in {k for k, _ in keys}:
        if k not in kickloud:   # kit has references but none for its kick: render our kick for level balance
            kickloud[k] = features(eng.render([(k, "kick", {})])[0], "kick")["loud"]
    bestL = {kv: lossof(kv[0], kv[1], before[kv], kickloud) for kv in keys}
    L0 = dict(bestL); bestF = dict(before); bestX = dict(before_x)

    if mode == "tune":
        for scale in cfg.get("passes", (1.0, 0.5, 0.25)):
            for p in ["tune", "decay", "tone", "sweep", "noise", "level"]:
                jk, jp = [], []
                for kv in keys:
                    if p not in cur[kv] or p in cfg.get("lock", {}).get(kv[1], []): continue
                    o = params_of(kits[kv[0]], kv[1])[p]
                    for c in candidates(p, cur[kv][p], scale):
                        if p == "tune" and abs(c - o) > (TUNE_RANGE if kv[1] in ("kick", "snare") else 14): continue          # stay near the kit's own voice:
                        if p == "decay" and not (o / DECAY_RANGE <= c <= o * DECAY_RANGE): continue   # no octave jumps
                        q = dict(cur[kv]); q[p] = c; jk.append(kv); jp.append(q)
                if not jk: continue
                for a in range(0, len(jk), 150):          # in chunks: only the best take of each voice is kept in memory
                    xs, Fs = measure(jk[a:a+150], jp[a:a+150])
                    for kv, q, x, F in zip(jk[a:a+150], jp[a:a+150], xs, Fs):
                        L = lossof(kv[0], kv[1], F, kickloud)
                        if L < bestL[kv] - 1e-9: bestL[kv], bestF[kv], bestX[kv], cur[kv] = L, F, x, q
                    del xs
                for (k, v) in keys:   # the kick may have changed: re-anchor the level balance
                    if v == "kick": kickloud[k] = bestF[(k, v)]["loud"]
                log("  pass %-5s %-6s: total loss %.1f -> %.1f" % ("grid" if scale is None else "x%.2f" % scale, p, sum(L0.values()), sum(bestL.values())))
        if amount < 1.0:   # pull back toward the original sound, then re-measure
            for (k, v) in keys:
                orig = params_of(kits[k], v)
                for p in cur[(k, v)]:
                    o = orig[p]; t = cur[(k, v)][p]
                    cur[(k, v)][p] = clampv(p, math.exp(math.log(o) + amount * (math.log(t) - math.log(o))) if p == "decay" else o + amount * (t - o))
            xs, Fs = measure(keys, [cur[kv] for kv in keys])
            for kv, x, F in zip(keys, xs, Fs): bestX[kv], bestF[kv] = x, F
            for (k, v) in keys:
                if v == "kick": kickloud[k] = bestF[(k, v)]["loud"]
            for kv in keys: bestL[kv] = lossof(kv[0], kv[1], bestF[kv], kickloud)
        new = {}
        if cfg.get("ftom_follows_ltom", True):
            for (k, v) in list(keys):
                if v == "ltom" and (k, "ftom") not in cur:
                    o, t = params_of(kits[k], "ltom"), cur[(k, "ltom")]; f = params_of(kits[k], "ftom"); q = {}
                    for p in t:
                        if p == "decay": q[p] = clampv(p, f[p] * t[p] / max(1, o[p]))
                        elif p != "level": q[p] = clampv(p, f[p] + (t[p] - o[p]))
                    arr = list(kits[k]["v"]["ftom"])
                    for p, val in q.items(): arr[IDX[p]] = int(round(val))
                    new.setdefault(names[k], {})["ftom"] = arr
        for (k, v) in keys:
            arr = list(kits[k]["v"][v])
            for p, val in cur[(k, v)].items(): arr[IDX[p]] = int(round(val))
            new.setdefault(names[k], {})[v] = arr
        write_kits(os.path.join(out, "kits_data_tuned.py"), new)

    wav = os.path.join(out, "wav"); os.makedirs(wav, exist_ok=True)
    rows = []
    for (k, v) in keys:
        key = refkey[(k, v)]; R = refs[key]
        tag = "%02d_%s_%s" % (k + 1, re.sub(r"\W+", "-", names[k]).strip("-"), v)
        write_wav(os.path.join(wav, tag + "_reference.wav"), R[0][v])
        write_wav(os.path.join(wav, tag + "_before.wav"), before_x[(k, v)])
        if mode == "tune": write_wav(os.path.join(wav, tag + "_after.wav"), bestX[(k, v)])
        rows.append({"kit": names[k], "voice": v, "reference": key, "file": R[2][v], "ref": R[1][v], "before": before[(k, v)],
                     "after": bestF[(k, v)] if mode == "tune" else None, "loss_before": L0[(k, v)],
                     "loss_after": bestL[(k, v)] if mode == "tune" else None,
                     "params_before": params_of(kits[k], v), "params_after": cur[(k, v)] if mode == "tune" else None})
    json.dump(rows, open(os.path.join(out, "report.json"), "w"), indent=1)
    write_html(os.path.join(out, "report.html"), rows, mode, refs)
    log("renders: %d   total loss before %.1f%s" % (eng.n, sum(L0.values()), ("   after %.1f" % sum(bestL.values())) if mode == "tune" else ""))
    return rows

def fmt(F):
    if F is None: return "-"
    s = ["decay %d ms" % round(F["decay"] * 1000), "bright %d Hz" % round(F["centroid"]), "noise %.2f" % F["flat"]]
    if "pitch" in F: s.insert(0, "pitch %.0f Hz" % (440 * 2 ** ((F["pitch"] - 69) / 12)))
    if "drop" in F: s.insert(1, "drop %+.1f st" % F["drop"])
    return "<br>".join(s)

def write_html(path, rows, mode, refs):
    h = ["<html><head><meta charset='utf-8'><title>Move it, Cat! kit lab</title><style>body{font-family:sans-serif;background:#14102a;color:#eee}"
         "table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #444;padding:4px 8px;vertical-align:top}th{background:#2a1f4f}"
         ".g{color:#7f7}.b{color:#f88}</style></head><body><h1>Move it, Cat! kit lab - %s</h1>" % mode,
         "<p>Loss = weighted distance between measured features (lower is closer). WAV files for A/B listening are in wav/.</p>",
         "<table><tr><th>kit</th><th>voice</th><th>ref file</th><th>reference</th><th>before</th>"
         + ("<th>after</th><th>params changed</th>" if mode == "tune" else "") + "<th>loss</th></tr>"]
    for r in rows:
        ch = ""
        if mode == "tune":
            ch = "<br>".join("%s %s&rarr;%s" % (p, r["params_before"][p], r["params_after"][p]) for p in r["params_after"] if int(r["params_before"][p]) != int(r["params_after"][p])) or "-"
        lo = "%.1f" % r["loss_before"] + ((" &rarr; <span class='%s'>%.1f</span>" % ("g" if r["loss_after"] < r["loss_before"] else "b", r["loss_after"])) if mode == "tune" else "")
        h.append("<tr><td>%s</td><td>%s</td><td>%s: %s</td><td>%s</td><td>%s</td>%s<td>%s</td></tr>" % (
            r["kit"], r["voice"], r["reference"], r["file"], fmt(r["ref"]), fmt(r["before"]),
            ("<td>%s</td><td>%s</td>" % (fmt(r["after"]), ch)) if mode == "tune" else "", lo))
    h.append("</table></body></html>"); open(path, "w").write("\n".join(h))

# ---------------------------------------------------------------- self test
def selftest():
    """Make a 'reference' by rendering two kits with known changes, then check the tuner finds its way back."""
    out = os.path.join(tempfile.gettempdir() if os.name == "nt" else os.path.expanduser("~"), "kitlab_selftest")
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    eng = Engine(os.path.join(out, "_build")); kits = load_kits()
    shifts = {"kick": {"tune": -3, "decay": 1.6, "tone": -20}, "snare": {"tune": 2, "decay": 0.6, "noise": 25},
              "chat": {"decay": 0.5, "tone": 20}, "ltom": {"tune": -4, "sweep": 20}, "clap": {"decay": 1.4, "tone": -15}}
    refdir = os.path.join(out, "ref"); os.makedirs(refdir)
    truth = {}
    for v, sh in shifts.items():
        p = params_of(kits[0], v); q = {}
        for key, d in sh.items(): q[key] = clampv(key, p[key] * d if key == "decay" else p[key] + d)
        truth[v] = q
        write_wav(os.path.join(refdir, {"kick":"BD","snare":"SD","chat":"CH","ltom":"Low Tom","clap":"Clap"}[v] + ".wav"), eng.render([(0, v, q)])[0])
    cfg = {"references": {"T": refdir}, "kits": {kits[0]["name"]: "T"}, "amount": 1.0, "match_level": False, "out": os.path.join(out, "run")}
    rows = run(cfg, "tune")
    ok = True
    for r in rows:
        a, b = r["after"], r["ref"]
        err = {"decay %": abs(a["decay"] / b["decay"] - 1) * 100, "bright %": abs(a["centroid"] / b["centroid"] - 1) * 100}
        if "pitch" in a and "pitch" in b: err["pitch st"] = abs(a["pitch"] - b["pitch"])
        good = r["loss_after"] < 0.2 * r["loss_before"] + 0.5
        ok &= good
        print("  %-6s loss %.1f -> %.2f  %s  target %s  found %s  %s" % (r["voice"], r["loss_before"], r["loss_after"],
              " ".join("%s=%.1f" % kv for kv in err.items()), truth[r["voice"]], {k: r["params_after"][k] for k in truth[r["voice"]]}, "OK" if good else "FAIL"))
    print("SELFTEST", "PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "selftest": sys.exit(selftest())
    if len(sys.argv) != 3 or sys.argv[1] not in ("compare", "tune"): print(__doc__); sys.exit(2)
    run(json.load(open(sys.argv[2])), sys.argv[1])
