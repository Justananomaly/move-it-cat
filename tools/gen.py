#!/usr/bin/env python3
"""Single source of truth for both modules' parameters.
Generates: <module>/params_gen.h, <module>/module.json, <module>/ui_params.js"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = open(os.path.join(ROOT, "VERSION")).read().strip()   # one version for everything (VERSION file)
AUTHOR = "AnomalyCat"

# 16 kits tuned by AnomalyCat. Slots keep their index so saved sets still load (they are stored by number).
# 1.1: "Rock Room" -> "Velvet Vice", "Arena Rock" -> "Speedboat Dusk", "VHS Dreams" -> "Tape Odyssey";
#      no gear / brand names anywhere ("Hexagon Sunset", "Outrun Chrome", "Moon Caller", "Autodrive").
KITS = ["Neon Skyline","Hexagon Sunset","Outrun Chrome","Palm Vice",
        "Darkwave Drive","Mallsoft Plaza","Tape Odyssey","Laser Cat","Velvet Vice","Speedboat Dusk",
        "Moon Caller","Autodrive","Sunset Kids","Endless Summer","After Hours","Mountain Gate",
        # 1.4: five "MN" (modern) kits tuned against modern drum examples (kits_data.py is the single source of the list)
        "MN Dark Pulse","MN Midnight Run","MN Chrome Cruise","MN Turbo Ghost","MN Neon Syncopate"]
try:   # Move it, Cat! repo: the kit list must match the engine's kit table exactly
    import sys as _sys; _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from kits_data import KITS as _KD
    assert [k["name"] for k in _KD] == KITS, "gen.py KITS and kits_data.py disagree"
except ImportError:
    pass
MACHINES = ["Kit Default","Warm 8-Bit","Crisp 8-Bit","Clean 11-Bit"]   # converter character, tuned by AnomalyCat
VOICES = ["Kick","Snare","Clap","Rimshot","Closed Hat","Open Hat","Low Tom","Mid Tom",
          "High Tom","Floor Tom","Cowbell","Shaker","Conga","Crash","Zap","Snap","Ride"]
VSHORT = ["KICK","SNARE","CLAP","RIM","C.HAT","O.HAT","LO TOM","MID TOM",
          "HI TOM","FLR TOM","COWBELL","SHAKER","CONGA","CRASH","ZAP","SNAP","RIDE"]

# key, name, short(<=4), type, min, max, default, options|unit
MC_GLOBAL = [
 ("kit","Kit","KIT","enum",0,len(KITS)-1,KITS.index("Velvet Vice"),KITS),   # 1.4 final: the default kit is Velvet Vice
 ("volume","Volume","VOL","int",0,100,80,"%"),
 ("tune","Kit Tune","TUNE","int",-12,12,0,"st"),
 ("decay","Kit Decay","DCY","int",25,400,100,"%"),
 ("drive","Drive","DRV","int",0,100,20,"%"),
 ("tone","Tone","TONE","int",0,100,100,"%"),
 ("width","Stereo Width","WIDE","int",0,100,70,"%"),
 ("velsens","Velocity Sens","VEL","int",0,100,60,"%"),
 ("verb","Gated Reverb","VERB","int",0,100,22,"%"),
 ("gate","Gate Time","GATE","int",50,2000,260,"ms"),
 ("size","Room Size","SIZE","int",0,100,45,"%"),
 ("chorus","Chorus","CHOR","int",0,100,0,"%"),
 ("chrate","Chorus Rate","RATE","int",0,100,30,"%"),
 ("lofi","Lo-Fi","LOFI","int",0,100,0,"%"),
 ("wobble","Tape Wobble","WOBL","int",0,100,0,"%"),
 ("dust","Vinyl Dust","DUST","int",0,100,0,"%"),
 ("glue","Bus Glue","GLUE","int",0,100,40,"%"),
 ("pump","Pump (Verb/Hats)","PUMP","int",0,100,8,"%"),
 ("pumprel","Pump Release","PREL","int",40,600,150,"ms"),
 ("predelay","Verb Predelay","PDLY","int",0,80,10,"ms"),
 ("swell","Reverse Swell","SWEL","int",0,100,70,"%"),
 ("swelltone","Swell Tone","STON","int",0,100,60,"%"),
 ("machine","Machine","MACH","enum",0,3,0,MACHINES),          # converter character (default: the kit's own)
 ("tompitch","Tom Pitch","TOMP","int",-12,12,0,"st"),         # all four toms
 ("vhuman","Vel Humanize","VHUM","int",0,100,0,"%"),          # small random velocity variation per hit (0 = off: the kit sound as designed)
 ("clapstack","Clap Stack","CSTK","int",0,100,0,"%"),       # 1.4: every snare also fires the clap at this level (0 = off)
]
VP = [ # suffix, name, short, min, max, unit
 ("tune","Tune","TUNE",-24,24,"st"),
 ("decay","Decay","DCY",5,4000,"ms"),
 ("tone","Tone","TONE",0,100,"%"),
 ("level","Level","LVL",0,100,"%"),
 ("pan","Pan","PAN",-50,50,""),
 ("verb","Verb Send","VERB",0,100,"%"),
 ("sweep","Pitch Sweep","SWP",0,100,"%"),
 ("noise","Noise","NOIS",0,100,"%"),
 ("tape","Tape Filter","TAPE",0,100,"%"),   # per-pad tape: saturation + warm roll-off + head bump
 ("lofi","Lo-Fi Filter","LOFI",0,100,"%"),  # per-pad lo-fi: bit + sample-rate reduction
]
PE = [("pad","Edit Pad","PAD","enum",0,len(VOICES)-1,1,VOICES)] + [("pe_"+s,n,sh,"int",lo,hi,0,u) for (s,n,sh,lo,hi,u) in VP] \
     + [("pe_reset","Reset Pad","RSET","enum",0,1,0,["Off","Reset"])]   # back to the kit sound
# the Graphics Controls (Cat Look, Beat React, Motion, Stars, Sun, Grid/Road, Info, Bounce) are gone. Each module now has four
# fixed space-cat / synthwave designs, each on its own page at the very end of the page strip; nothing on them reacts to the music.
MC_GFX = [("mc_screen1", "Zero-G"), ("mc_screen2", "Sunset Grid"), ("mc_screen3", "Mixtape"), ("mc_screen4", "Warp Speed")]
PC_GFX = [("pc_screen1", "Outrun Highway"), ("pc_screen2", "Neon Booth"), ("pc_screen3", "Palm Beach"), ("pc_screen4", "Vapor Plaza")]
PADS = ["Off"] + [str(i) for i in range(1,17)]
PC_MOVEKIT = [ # play Move's own Drum Rack kits (pads 1-16 = notes 36-51); defaults follow the General MIDI drum map
 ("target","Target","TRGT","enum",0,1,0,["Move it, Cat!","Move Drum Kit"]),
 ("mp_kick","Kick Pad","KICK","enum",0,16,1,PADS), ("mp_snare","Snare Pad","SNR","enum",0,16,3,PADS),
 ("mp_clap","Clap Pad","CLAP","enum",0,16,4,PADS), ("mp_chat","Closed Hat Pad","CHAT","enum",0,16,7,PADS),
 ("mp_ohat","Open Hat Pad","OHAT","enum",0,16,11,PADS), ("mp_crash","Crash Pad","CRSH","enum",0,16,14,PADS),
 ("mp_rim","Rim Pad","RIM","enum",0,16,2,PADS), ("mp_ftom","Floor Tom Pad","FTOM","enum",0,16,6,PADS),
 ("mp_ltom","Low Tom Pad","LTOM","enum",0,16,10,PADS), ("mp_mtom","Mid Tom Pad","MTOM","enum",0,16,12,PADS),
 ("mp_htom","High Tom Pad","HTOM","enum",0,16,15,PADS), ("mp_perc","Perc Pad","PERC","enum",0,16,0,PADS),
 ("mp_ride","Ride Pad","RIDE","enum",0,16,16,PADS),
]
PC_SONG = [ # song helpers (the Melodic Break section is gone - the Energy knob thins the groove instead)
 ("introfill","Start With Fill","INTR","enum",0,1,0,["Off","On"]),
 ("startcrash","Start Crash","SCRS","enum",0,1,0,["Off","On"]),   # crash on the first downbeat after Play
 ("filltune","Fill Tom Pitch","FTOM","int",-12,12,0,"st"),       # pitch of the toms in fills (sent to Move it, Cat! on CC 102)
]
SONG_KEYS = [p[0] for p in PC_SONG if p[0] != "filltune"]
MK_KEYS = [p[0] for p in PC_MOVEKIT]
def mc_params():
    ps = list(MC_GLOBAL)
    for v in range(len(VOICES)):
        for (s,n,sh,lo,hi,u) in VP:
            ps.append(("v%02d_%s"%(v+1,s), "%s %s"%(VOICES[v],n), sh, "int", lo, hi,
                       {"decay":200,"level":80,"verb":0}.get(s,0) if s!="tone" else 50, u))
    return ps + PE

# 1.1: the rock / funk grooves are gone - "Future Funk" -> "Vapor Glide", "Straight Rock" -> "Velvet Vice",
#      "Driving Rock" -> "Speedboat Dusk", "Oddball Funk" -> "Lo-Fi Odyssey" (same slots, so saved sets still load)
STYLES = ["Midnight Call", "Neon Lights", "Sunset Ballad", "Retro Heart", "Neon Noir", "Chrome Rush", "Grave Rave", "Hyperdrive", "Mallsoft", "Plaza Dream", "VHS Memories", "Vapor Glide", "Pulse Drive", "Skyline", "Black Car", "Velvet Vice", "Speedboat Dusk",
          "Lo-Fi Odyssey", "Autodrive", "Sunset Kids", "Endless Summer", "After Hours", "The Mountain",
          # 1.4: nine "MN" (modern) grooves, transcribed from modern drum examples supplied by AnomalyCat (two near-duplicates were merged away)
          "MN Dark Pulse", "MN Midnight Run", "MN Turbo Ghost", "MN Laser Highway",
          "MN Neon Syncopate", "MN Sunset Drive", "MN Pickup Pulse", "MN Mall Shuffle", "MN Plaza Glide"]
# synthwave / retrowave / darkwave / vaporwave fills only. 1.1: "Gated Stomp" (rock unisons) -> "Speedboat Wake",
# "Flam Run" (rock flams) -> "Vice Slam", the old tom-cascade name -> "Hex Cascade". "Random" stays last.
# 1.4: "Stutter Gate" removed (sets that used it load Snare Riser; the engine remaps saved slots).
# 1.4 final: "Drive Gate" removed too (sets that used it load Mountain Thunder; saved-state version 19).
FILLS = ["Classic Drop","Hex Cascade","Speedboat Wake","Snare Riser",
         "Laser Drop","Sunset Triplets","Neon Pulse Roll","Mountain Thunder",
         "Vice Slam","Mall Echo",
         # 1.4: ten "MN" (modern) fills from the same examples. Inserted before Random (the engine remaps saved sets).
         "MN Dark Syncopate","MN Kick Climb","MN Backbeat Drag","MN Snare Run","MN Kick Rush",
         "MN Neon Scatter","MN Thunder Roll","MN Flam Pickup","MN Mall Skip","MN Tape Flutter","Random"]
DROPS = ["Riser Lift","Snare Build","Tom Avalanche","Short Stop","Random"]
ONOFF = ["Off","On"]
PC = [
 ("play","Play","PLAY","enum",0,1,1,ONOFF),
 ("style","Style","STYL","enum",0,len(STYLES)-1,STYLES.index("MN Pickup Pulse"),STYLES),   # 1.4 final: the default groove is MN Pickup Pulse
 ("energy","Energy","NRG","int",0,100,50,"%"),   # 1.4 curve: default 50; 70 = groove as written, 70-100 builds; <=42 snare out, <=14 kick out too
 ("autofill","Auto Fill","AFIL","enum",0,7,5,["Off","Every Bar","Every 2 Bars","Every 4 Bars","Every 8 Bars","Every 16 Bars","Every 32 Bars","Every 64 Bars"]),
 ("variation","Variation","VAR","enum",0,3,3,["A","B","A/B","Auto"]),
 ("swing","Swing","SWNG","int",0,100,0,"%"),
 ("filltype","Fill Type","FTYP","enum",0,len(FILLS)-1,len(FILLS)-1,FILLS),   # b7: default Random (the last entry); Auto Fill defaults to Every 16 Bars
 ("filllen","Fill Length","FLEN","enum",0,2,1,["1 Beat","2 Beats","Full Bar"]),
 ("density","Density","DENS","int",0,100,70,"%"),
 ("humanize","Humanize","HUMN","int",0,100,15,"%"),
 ("halftime","Half Time","HALF","enum",0,1,0,ONOFF),
 ("velocity","Velocity","VELO","int",30,127,110,""),
 ("crash","Crash After Fill","CRSH","enum",0,1,1,ONOFF),
 ("fillnow","Fill Next Bar","FNOW","enum",0,1,0,ONOFF),
 ("thru","MIDI Thru","THRU","enum",0,1,1,ONOFF),
 ("kick","Kick Part","KICK","enum",0,1,1,ONOFF),
 ("snare","Snare Part","SNR","enum",0,1,1,ONOFF),
 ("hats","Hats Part","HATS","enum",0,1,1,ONOFF),
 ("perc","Perc+Toms Part","PERC","enum",0,1,1,ONOFF),
 ("channel","Out Channel","CHAN","int",1,16,1,""),
 ("dropevery","Drop Every","DEVR","enum",0,4,0,["Off","4 Bars","8 Bars","16 Bars","32 Bars"]),
 ("droptype","Drop Type","DTYP","enum",0,len(DROPS)-1,0,DROPS),
 ("dropnow","Drop Next Bar","DNOW","enum",0,1,0,ONOFF),
 ("swell","Swell Into Fills","SWEL","enum",0,1,1,ONOFF),
] + PC_MOVEKIT + PC_SONG + [
 ("rate","Rate","RATE","enum",0,6,3,["1/4","1/8","1/8T","1/16","1/16T","1/32","1/32T"]),
 ("offhats","Offbeat Hats","OFFH","enum",0,1,0,ONOFF),
]
SHORT_OPTS={"kit":["NEON","HEXA","CHRM","PALM","DARK","MALL","ODYS","LASR","VICE","BOAT","MOON","AUTO","SUNK","SUMR","HOUR","MGAT","MDRK","MRUN","MCRU","MTRB","MSYN"],
 "machine":["KIT","WARM","CRSP","CLEN"],
 "style":["MIDN","NEON","SUNS","RETR","NOIR","CHRM","GRAV","HYPR","MALL","PLZA","VHS","GLID","PULS","SKYL","BCAR","VICE","BOAT","ODYS","AUTO","SKID","SUMR","HOUR","MNTN","MDRK","MRUN","MTRB","MLSR","MSYN","MSUN","MPCK","MSHF","MGLD"],
 "filltype":["DROP","CASC","WAKE","RISE","LASR","TRIP","PULS","MNTN","VICE","ECHO","MDSY","MKCL","MDRG","MSRN","MKRS","MSCT","MTHR","MFLM","MSKP","MFLT","RAND"],
 "autofill":["OFF","1BAR","2BAR","4BAR","8BAR","16BR","32BR","64BR"],"filllen":["1BT","2BT","BAR"],"variation":["A","B","A/B","AUTO"],
 "dropevery":["OFF","4BAR","8BAR","16BR","32BR"],
 "target":["MCAT","MOVE"],**{k:["OFF"]+["P%d"%i for i in range(1,17)] for k in ["mp_kick","mp_snare","mp_clap","mp_chat","mp_ohat","mp_crash","mp_rim","mp_ftom","mp_ltom","mp_mtom","mp_htom","mp_perc","mp_ride"]},"droptype":["LIFT","SNRB","AVAL","STOP","RAND"]}

def c_header(prefix, params, extra=""):
    out = ["/* generated by tools/gen.py - do not edit */","#pragma once",
           "typedef struct { const char *key, *name, *shortn; int is_enum; int min, max, def; const char *const *opts; const char *unit; } ParamDef;"]
    for i,p in enumerate(params):
        if p[3]=="enum":
            out.append("static const char *const %s_OPTS_%d[] = {%s};"%(prefix,i,",".join(json.dumps(o) for o in p[7])))
    out.append("#define %s_NPARAMS %d"%(prefix,len(params)))
    out.append("static const ParamDef %s_PARAMS[%d] = {"%(prefix,len(params)))
    for i,p in enumerate(params):
        k,n,sh,t,lo,hi,d,ou = p
        if t=="enum": out.append('  {"%s","%s","%s",1,%d,%d,%d,%s_OPTS_%d,""},'%(k,n,sh,lo,hi,d,prefix,i))
        else: out.append('  {"%s","%s","%s",0,%d,%d,%d,0,"%s"},'%(k,n,sh,lo,hi,d,ou))
    out.append("};")
    out.append(extra)
    return "\n".join(out)+"\n"

def chain_params(params, viz=None, skip=()):
    cp=[]
    viz = viz or {}
    for k,n,sh,t,lo,hi,d,ou in params:
        if any(k.startswith(x) for x in skip): continue
        if t=="enum": cp.append({"key":k,"name":n,"type":"enum","options":list(ou),"default":ou[d]})
        else:
            e={"key":k,"name":n,"type":"int","min":lo,"max":hi,"default":d,"step":1}
            if ou: e["unit"]=ou
            cp.append(e)
        if k in viz: cp[-1]["viz"]=viz[k]
    return cp

def canvas_param(prefix, key, keys, name="Space Cat"):
    """full-page module-drawn screen (Schwung type:"canvas", as_page). canvas.js answers drawPage / draw / widget kind."""
    viz={"kind":"custom:%s_page"%prefix,"extra_keys":keys}
    return {"key":key,"name":name,"type":"canvas","as_page":True,"kind":viz["kind"],"viz":viz}
def gfx_levels(levels, gfx):
    """one level per design, each holding just its full-page canvas (no knobs) - appended last."""
    for i, (k, n) in enumerate(gfx):
        levels["gfx%d" % (i + 1)] = {"name": n, "knobs": [], "params": [k]}
    return [{"level": "gfx%d" % (i + 1), "label": "Graphics %d: %s" % (i + 1, n)} for i, (k, n) in enumerate(gfx)]

def write(path, txt):
    if not os.path.isdir(os.path.join(ROOT, path.split("/")[0])): return   # split repos hold one module
    with open(os.path.join(ROOT,path),"w") as f: f.write(txt)

CTL_TITLES = {"root": "MAIN"}
def ctl_pages(levels, prefix, mod, sig, other):
    """1.3: no custom control pages. Every settings level uses Schwung's own knob grid (one page per level, no duplicates);
    the space-cat art stays only on the four graphics pages at the end. Writes an empty <mod>/ctl_gen.js."""
    write("%s/ctl_gen.js" % mod, "/* generated by tools/gen.py */\nvar CTL_MOD = %s, CTL_SIG = %s, CTL_OTHER = %s;\nvar CTL_LEVELS = [];\n" % (
        json.dumps(mod), json.dumps(sig), json.dumps(other)))
    return []
def _old_ctl_pages(levels, prefix, mod, sig, other):
    """puts a designed control page (as_page canvas, knobs live underneath) first in every knob level; writes <mod>/ctl_gen.js"""
    cps, rows = [], []
    for lk, lv in levels.items():
        if not lv.get("knobs"): continue
        key = "%s_ctl_%s" % (prefix, lk); title = CTL_TITLES.get(lk, lv["name"].upper())
        # page_first: every level opens on this space-cat control page.
        # replaces_grid: the space-cat page carries the level's knobs, so Schwung should not plan a second stock grid of the
        # same knobs ("<level> - 2"). Honoured by a page_plan.mjs that supports it; an older one ignores it (grid stays as page 2).
        cps.append({"key": key, "name": lv["name"] if lk != "root" else "Main", "type": "canvas", "as_page": True, "page_first": True, "replaces_grid": True, "kind": "custom:%s_page" % key,
                    "viz": {"kind": "custom:%s_page" % key, "extra_keys": lv["knobs"]}})
        lv["params"] = [key] + [q for q in lv["params"] if not isinstance(q, str)]   # only our page + level links: no stock knob page
        rows.append([key, title, lv["knobs"]])
    write("%s/ctl_gen.js" % mod, "/* generated by tools/gen.py */\nvar CTL_MOD = %s, CTL_SIG = %s, CTL_OTHER = %s;\nvar CTL_LEVELS = %s;\n" % (
        json.dumps(mod), json.dumps(sig), json.dumps(other), json.dumps(rows)))
    return cps


# ---------------- Move it, Cat! ----------------
mp = mc_params()
levels = {"root":{"name":"Move it, Cat!",
     "knobs":["kit","volume","tune","decay","machine","tompitch","drive","tone"],
     "params":["kit","volume","tune","decay","machine","tompitch","drive","tone",
               {"level":"sound","label":"Sound: Width / Velocity / Humanize"},{"level":"pads","label":"Pads: Edit Each Drum"},{"level":"padfx","label":"Pads: Tape / Lo-Fi Per Drum"},{"level":"fx","label":"FX: Verb / Vapor"},{"level":"bus","label":"Bus: Glue / Pump / Swell"},
               ]},
   "pads":{"name":"Pads","knobs":["pad","pe_tune","pe_decay","pe_tone","pe_level","pe_pan","pe_verb","pe_noise"],
         "params":["pad","pe_tune","pe_decay","pe_tone","pe_level","pe_pan","pe_verb","pe_noise"]},
   "padfx":{"name":"Pad Tape / Lo-Fi","knobs":["pad","pe_tape","pe_lofi","pe_sweep","pe_noise","pe_reset"],
         "params":["pad","pe_tape","pe_lofi","pe_sweep","pe_noise","pe_reset"]},
   "sound":{"name":"Sound","knobs":["width","velsens","vhuman","drive","tone","clapstack"],"params":["width","velsens","vhuman","drive","tone","clapstack"]},
   "fx":{"name":"FX","knobs":["verb","gate","size","chorus","chrate","lofi","wobble","dust"],
         "params":["verb","gate","size","chorus","chrate","lofi","wobble","dust"]},
   "bus":{"name":"Bus","knobs":["glue","pump","pumprel","predelay","swell","swelltone"],
          "params":["glue","pump","pumprel","predelay","swell","swelltone"]}}
# Page strip: MAIN (live controls, opens here) > settings pages ... > the four graphics pages (always the very last pages,
# so they are never in the way of the live controls or the settings).
mc_ctl = ctl_pages(levels, "mc", "move-it-cat", "kit", "style")
mc_hier={"levels":levels}
MC_VIZ = {"kit": {"extra_keys": ["rsnap"]}}   # b5: the manager keeps re-reading "rsnap" (a full snapshot) for the Remote UI; no art on control pages
# control pages carry no art at all - the art lives only on the Space Cat page
# 1.4: the module draws its own screens (ui_chain.js), so chain_params carries only real parameters - no canvas pages
mc_cp = chain_params(mp, MC_VIZ, skip=["v0","v1"])
# size guard: Play it, Cat!'s chain_params was ~7.6 KB in 1.0 and loads fine on the Move, so both modules stay under 8 KB
assert len(json.dumps(mc_cp,separators=(",",":"))) < 8000, len(json.dumps(mc_cp,separators=(",",":")))
extra = "#define CAT_VERSION \"%s\"\n" % VERSION + "static const char MC_CHAIN_PARAMS_JSON[] = %s;\nstatic const char MC_UI_HIER_JSON[] = %s;\n"%(
    json.dumps(json.dumps(mc_cp,separators=(",",":"))), json.dumps(json.dumps(mc_hier,separators=(",",":"))))
write("move-it-cat/params_gen.h", c_header("MC", mp, extra))
mc_module = {"id":"move-it-cat","name":"Move it, Cat!","version":VERSION,"abbrev":"MvCat",
  "description":"Synthwave, retrowave, darkwave & vaporwave drum machine: 21 kits tuned by AnomalyCat (incl. 5 modern MN kits), per-pad tape & lo-fi, tom pitch. Gated room, bus glue, reverse swell. Spotlight cat-knob screens and a cat-themed Remote UI.",
  "author":AUTHOR,"ui":"ui.js","ui_chain":"ui_chain.js","dsp":"dsp.so","api_version":2,
  # 1.4: no ui_hierarchy. Schwung then loads ui_chain.js, so every settings page is our own space-cat page (one page
  # per settings level - no second stock grid). The same hierarchy is served as "ui_pages" for external control surfaces.
  "capabilities":{"audio_out":True,"audio_in":False,"midi_in":True,"midi_out":False,"chainable":True,
                  "component_type":"sound_generator"}}
mj = json.dumps(mc_module,separators=(",",":"))
assert len(mj) < 8000, len(mj)
write("move-it-cat/module.json", mj+"\n")

# ---------------- Play it, Cat! ----------------
pc_levels={"root":{"name":"Play it, Cat!",
   "knobs":["play","style","energy","autofill","variation","swing","filltype","filllen"],
   "params":["play","style","energy","autofill","variation","swing","filltype","filllen",
             {"level":"groove","label":"Groove / Fill Tom Pitch"},{"level":"drops","label":"Drops & Swell"},{"level":"song","label":"Song: Start Fill / Start Crash"},{"level":"parts","label":"Parts & MIDI"},{"level":"movekit","label":"Move Drum Kit Mode"},{"level":"movekit2","label":"Move Drum Kit: Toms / Perc / Ride"},{"level":"timing","label":"Rate & Offbeat Hats"},
             ]},
  "groove":{"name":"Groove","knobs":["density","humanize","halftime","velocity","crash","fillnow","filltune","thru"],
            "params":["density","humanize","halftime","velocity","crash","fillnow","filltune","thru"]},
  "drops":{"name":"Drops & Swell","knobs":["dropevery","droptype","dropnow","swell"],
           "params":["dropevery","droptype","dropnow","swell"]},
  "parts":{"name":"Parts & MIDI","knobs":["kick","snare","hats","perc","channel"],
           "params":["kick","snare","hats","perc","channel"]}}
pc_levels["song"]={"name":"Song","knobs":SONG_KEYS,"params":SONG_KEYS}
pc_levels["movekit"]={"name":"Move Drum Kit","knobs":MK_KEYS[:8],"params":MK_KEYS[:8]}
pc_levels["movekit2"]={"name":"Move Drum Kit 2","knobs":MK_KEYS[8:],"params":MK_KEYS[8:]}
pc_levels["timing"]={"name":"Rate","knobs":["rate","offhats"],"params":["rate","offhats"]}
pc_ctl = ctl_pages(pc_levels, "pc", "play-it-cat", "style", "kit")
pc_hier={"levels":pc_levels}
PC_VIZ = {"play": {"extra_keys": ["rsnap"]}}   # b5: same, for the Remote UI (values + transport status)
# no art on control pages
pc_cp=chain_params(PC, PC_VIZ)
assert len(json.dumps(pc_cp,separators=(",",":"))) < 8000, len(json.dumps(pc_cp,separators=(",",":")))
print("chain_params sizes", len(json.dumps(mc_cp,separators=(",",":"))), len(json.dumps(pc_cp,separators=(",",":"))))
extra = "#define CAT_VERSION \"%s\"\n" % VERSION + "static const char PC_CHAIN_PARAMS_JSON[] = %s;\nstatic const char PC_UI_HIER_JSON[] = %s;\n"%(
    json.dumps(json.dumps(pc_cp,separators=(",",":"))), json.dumps(json.dumps(pc_hier,separators=(",",":"))))
write("play-it-cat/params_gen.h", c_header("PC", PC, extra))
pc_module={"id":"play-it-cat","name":"Play it, Cat!","version":VERSION,"abbrev":"PlCat",
  "description":"Synthwave, retrowave, darkwave & vaporwave pattern player for Move it, Cat!: 32 slow/fast grooves (incl. 9 modern MN), 20 synthwave / retrowave / darkwave / vaporwave fills with fill tom pitch, intro fill, breakdowns, pattern Rate from 1/4 to 1/32T, Offbeat Hats, and an Energy knob (70 = groove as written, up to 100 builds, snare out at 42, kick out at 14). Plays with Move transport at Move tempo. Spotlight cat-knob screens and a cat-themed Remote UI.",
  "author":AUTHOR,"ui":"ui.js","ui_chain":"ui_chain.js","dsp":"dsp.so","api_version":1,
  "capabilities":{"audio_out":False,"audio_in":False,"midi_in":True,"midi_out":True,"chainable":True,
                  "component_type":"midi_fx"}}
pj=json.dumps(pc_module,separators=(",",":")); assert len(pj)<8000
write("play-it-cat/module.json", pj+"\n")

# ---------------- JS param tables ----------------
# b7: a 3-letter TAG for every parameter - shown under the small knobs of the Spotlight pages (Tamzen-style 4x5 font, 15 px max).
# Unique within each page (checked below). Avoid M / V / W where a synonym exists: those glyphs are 6 px wide.
TAGS = {
 # Move it, Cat!
 "kit":"KIT","volume":"VOL","tune":"TUN","decay":"DCY","machine":"BIT","tompitch":"PIT","drive":"DRI","tone":"TON",
 "width":"WID","velsens":"SEN","vhuman":"RND","clapstack":"CLP","verb":"REV","gate":"GAT","size":"SIZ","chorus":"CHO","chrate":"RAT",
 "lofi":"LOF","wobble":"FLT","dust":"DST","glue":"GLU","pump":"DUK","pumprel":"REL","predelay":"DLY","swell":"SWL","swelltone":"TNE",
 "pad":"PAD","pe_level":"LVL","pe_pan":"PAN","pe_tune":"TUN","pe_decay":"DCY","pe_tone":"TON","pe_verb":"REV","pe_noise":"NOS",
 "pe_sweep":"SWP","pe_tape":"TAP","pe_lofi":"LOF","pe_reset":"RST",
 # Play it, Cat!
 "play":"PLY","style":"STY","energy":"NRG","autofill":"AUT","variation":"VAR","swing":"SHF","filltype":"FIL","filllen":"LEN",
 "density":"DEN","humanize":"FEL","halftime":"HLF","velocity":"VEL","crash":"CRS","fillnow":"FNB","filltune":"FTP","thru":"THR",
 "kick":"KIK","snare":"SNR","hats":"HAT","perc":"PRC","channel":"CHN","dropevery":"DRP","droptype":"TYP","dropnow":"DNB",
 "introfill":"INT","startcrash":"SCR","target":"TGT","mp_kick":"KIK","mp_snare":"SNR","mp_clap":"CLP","mp_chat":"CHT","mp_ohat":"OHT",
 "mp_crash":"CRS","mp_rim":"RIM","mp_ftom":"FTM","mp_ltom":"LTM","mp_mtom":"MTM","mp_htom":"HTM","mp_perc":"PRC","mp_ride":"RDE",
 "rate":"RTE","offhats":"OFH",
}
def tag_of(k, sh):
    if k in TAGS: return TAGS[k]
    m = re.match(r"v\d\d_(.+)$", k)                      # a drum's own setting (v02_tune ...) uses the pad setting's tag
    if m and "pe_" + m.group(1) in TAGS: return TAGS["pe_" + m.group(1)]
    return sh[:3]
def js_table(params):
    rows=[]
    for k,n,sh,t,lo,hi,d,ou in params:
        r={"k":k,"n":n,"s":sh,"t":tag_of(k,sh),"e":1 if t=="enum" else 0,"lo":lo,"hi":hi,"d":d}
        if t=="enum":
            r["o"]=list(ou)
            if k in SHORT_OPTS: r["so"]=SHORT_OPTS[k]
        else: r["u"]=ou
        rows.append(r)
    return json.dumps(rows,separators=(",",":"))
# page strip: live controls first, settings next, then the pad pages, and Graphics / Graphics Controls as the very last pages
# b6: ONE drum page instead of 22 settings pages. Knob 1 chooses the drum (Edit Pad), knobs 2-8 shape it: Level, Pan, Tune, Decay,
# Tone, Verb Send, Noise. Dropped from the device page (still in the web UI): Pitch Sweep, Tape Filter, Lo-Fi Filter, Reset Pad.
DRUM_KEYS = ["pad", "pe_level", "pe_pan", "pe_tune", "pe_decay", "pe_tone", "pe_verb", "pe_noise"]
mc_pages=[{"t":"KIT","k":levels["root"]["knobs"]},
          {"t":"SOUND","k":levels["sound"]["knobs"]},{"t":"FX","k":levels["fx"]["knobs"]},{"t":"BUS","k":levels["bus"]["knobs"]},
          {"t":"DRUM","drum":True,"k":DRUM_KEYS}]+[{"t":n.upper(),"scene":i+1,"k":[]} for i,(k,n) in enumerate(MC_GFX)]
write("move-it-cat/ui_params.js","var P_DEFS=%s;\nvar PAGES=%s;\nvar VSHORT=%s;\n"%(js_table(mp),json.dumps(mc_pages),json.dumps(VSHORT)))
pc_pages=[{"t":"MAIN","k":pc_levels["root"]["knobs"]},
          {"t":"GROOVE","k":pc_levels["groove"]["knobs"]},{"t":"DROPS","k":pc_levels["drops"]["knobs"]},{"t":"SONG","k":SONG_KEYS},
          {"t":"PARTS","k":pc_levels["parts"]["knobs"]},{"t":"MOVE KIT","k":MK_KEYS[:8]},{"t":"MOVE KIT 2","k":MK_KEYS[8:]},{"t":"RATE","k":pc_levels["timing"]["knobs"]},
         ]+[{"t":n.upper(),"scene":i+1,"k":[],"live":[None,None,"energy"]} for i,(k,n) in enumerate(PC_GFX)]   # 1.4.3: knob 3 = Energy on the four art pages
write("play-it-cat/ui_params.js","var P_DEFS=%s;\nvar PAGES=%s;\n"%(js_table(PC),json.dumps(pc_pages)))
print("params:",len(mp),len(PC),"module.json sizes",len(mj),len(pj))
# kit / style names for the screens come from here, so the JS can never drift from the engines
write("common/names_gen.js", "/* generated by tools/gen.py */\nvar CAT_KITS = %s;\nvar MS_KITS = CAT_KITS;\nvar PS_STYLES = %s;\nvar PC_STYLES = PS_STYLES;\n" % (json.dumps(KITS), json.dumps(STYLES)))

# launch guard: the Move shortens long labels to the first letters of each word (e.g. 3+3). Make sure no
# shortened form of any label can read as a slur or rude word. Fails the build if one ever slips in.
import re as _re
_BAD = ("nig", "tit", "fag", "cum", "ass", "sex", "rap", "coc", "dic", "cun", "fuc", "shi", "pus", "jew", "gay", "kkk", "nazi", "spic", "chink", "kike", "slut", "whor", "twat", "wank", "porn")
def _check(label):
    words = [w for w in _re.split(r"[^A-Za-z0-9]+", label) if w]
    for n in (2, 3, 4):
        for w in words:
            if w[:n].lower() in _BAD: raise SystemExit("gen.py: label %r abbreviates to %r - rename it" % (label, w[:n]))
        joined = "".join(w[:n] for w in words).lower()
        for b in _BAD:
            if len(b) >= 4 and b in joined: raise SystemExit("gen.py: label %r abbreviates to %r - rename it" % (label, joined))
for _p in mp + PC:
    _check(_p[1])
    if _p[3] == "enum":
        for _o in _p[7]: _check(str(_o))
for _g in MC_GFX + PC_GFX: _check(_g[1]); _check("Graphics %s" % _g[1])
for _k, _v in SHORT_OPTS.items():
    for _o in _v: _check(_o)
# b7: every device settings page: each knob has a unique 3-letter tag
for _mod, _pages in (("Move it, Cat!", mc_pages), ("Play it, Cat!", pc_pages)):
    for _pg in _pages:
        _t = [TAGS.get(k) or tag_of(k, k) for k in _pg["k"]]
        if len(set(_t)) != len(_t) or any(not x or len(x) != 3 or not x.isalpha() or not x.isupper() for x in _t):
            raise SystemExit("gen.py: %s page %s has bad / duplicate tags %s" % (_mod, _pg["t"], _t))
print("label check: ok; tags: ok")
