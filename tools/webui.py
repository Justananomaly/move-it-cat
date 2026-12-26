#!/usr/bin/env python3
"""Builds <module>/web_ui.html (the white helmet cat comes from tools/webcat.py) - the cat-themed Remote UI page of Schwung (http://move.local:7700/remote-ui) - from tools/web_ui_template.html
and the module's own generated files (ui_params.js: every parameter's name / options / range / default and the page layout; ui_sprites.js:
the helmet cat). Run by build.sh after gen.py. Nothing is typed in twice: a new parameter shows up in the browser by being in gen.py."""
import os, re, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from webcat import cat_svg, antenna_pct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = open(os.path.join(ROOT, "VERSION")).read().strip()
CREDIT = "All kits, patterns, and fills tuned personally by AnomalyCat"
def jload(text, start):
    i = text.index(start) + len(start); dec = json.JSONDecoder(); return dec.raw_decode(text[i:])[0]
def backdrop_uri():
    """the still galaxy picture (tools/backdrop.webp, made by tools/make_backdrop.py) as a data URI: the page needs no second file and loads nothing"""
    import base64
    raw = open(os.path.join(ROOT, "tools", "backdrop.webp"), "rb").read()
    assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", "tools/backdrop.webp is not a WebP file"
    return "data:image/webp;base64," + base64.b64encode(raw).decode()
def build(mod):
    d = os.path.join(ROOT, mod)
    if not os.path.isdir(d): return
    up = open(os.path.join(d, "ui_params.js")).read()
    P = {p["k"]: p for p in jload(up, "var P_DEFS=")}; PAGES = jload(up, "var PAGES=")
    pages = [p for p in PAGES if not p.get("scene") and not p.get("menu")]
    cfg = {"id": mod, "version": VERSION, "credit": CREDIT, "browse": [], "tabs": []}
    need = set()
    if mod == "move-it-cat":
        cfg.update(comp="synth", title="MOVE IT, CAT!", sub="synthwave drum machine  \u00b7  %d kits" % len(P["kit"]["o"]))
        for pg in pages[:4]:                                   # KIT, SOUND, FX, BUS
            cfg["tabs"].append({"t": pg["t"], "keys": pg["k"]}); need.update(pg["k"])
        short = jload(up, "var VSHORT=")                           # KICK, SNARE, ... (one per drum, in pad order)
        drums = [[short[i], "v%02d_" % (i + 1)] for i in range(len(P["pad"]["o"]))]
        order = ["level", "pan", "tune", "decay", "tone", "verb", "noise", "sweep", "tape", "lofi"]   # the device DRUM page's order, then the web-only extras
        suffix = sorted([k[4:] for k in P if k.startswith("v01_")], key=lambda x: order.index(x) if x in order else 99)
        for t, px in drums: need.update(px + s for s in suffix)
        labels = {s: P["v01_" + s]["n"].split(" ", 1)[1] for s in suffix}      # "Kick Pitch Sweep" -> "Pitch Sweep"
        cfg["tabs"].append({"t": "DRUMS", "kind": "drums", "drums": drums, "suffix": suffix, "labels": labels})
        cfg["tabs"].append({"t": "MIXER", "kind": "mixer", "drums": drums})
        cfg["browse"].append({"key": "kit", "title": "KIT"})
    else:
        bpm = {m.group(1): m.group(2) for m in re.finditer(r'^ \{ "([^"]+)", (\d+),', open(os.path.join(d, "patterns.h")).read(), re.M)}
        cfg.update(comp="midi_fx1", title="PLAY IT, CAT!", sub="synthwave pattern player  \u00b7  %d grooves  \u00b7  %d fills" % (len(P["style"]["o"]), len(P["filltype"]["o"]) - 1), transport=True)
        for pg in pages:
            cfg["tabs"].append({"t": pg["t"], "keys": pg["k"]}); need.update(pg["k"])
        cfg["browse"].append({"key": "style", "title": "GROOVE", "sub": {k: v for k, v in bpm.items()}})
        cfg["browse"].append({"key": "filltype", "title": "FILL"})
    need.update(b["key"] for b in cfg["browse"])
    cfg["defs"] = {k: {kk: vv for kk, vv in P[k].items() if kk in ("n", "s", "e", "o", "lo", "hi", "d", "u")} for k in sorted(need) if k in P}
    tpl = open(os.path.join(ROOT, "tools", "web_ui_template.html")).read()
    js = json.dumps(cfg, separators=(",", ":")).replace("</", "<\\/")
    assert "/*__CFG__*/null" in tpl
    html = tpl.replace("/*__CFG__*/null", js).replace("__TITLE__", cfg["title"]).replace("<!--__CAT__-->", cat_svg()).replace("__BACKDROP__", backdrop_uri()).replace("/*__ANT__*/", "left:%.2f%%;top:%.2f%%" % antenna_pct())
    open(os.path.join(d, "web_ui.html"), "w").write(html)
    print("%s web_ui.html: %d bytes, %d params, %d tabs" % (mod, len(html), len(cfg["defs"]), len(cfg["tabs"])))
for m in ("move-it-cat", "play-it-cat"): build(m)
