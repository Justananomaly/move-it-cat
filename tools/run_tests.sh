#!/bin/sh
# builds a desktop copy of the Move it, Cat! engine and runs its tests. usage: tools/run_tests.sh [old_mc.so]
# The optional reference build (an earlier build of the engine) is used for the saved-state checks; without it the current build is compared with itself.
# 1.4.1: pass the 1.4.0 build and "b141" to check that only the toms changed:  tools/run_tests.sh old_mc.so b141
# 1.4.3: pass the 1.4.2 build and "b143" to check that only the toms changed (4 semitones lower):  tools/run_tests.sh old_mc.so b143
# 1.4.2: pass the 1.4.1 build and "b142" to check that only the hats and toms changed (Level 15):  tools/run_tests.sh old_mc.so b142
set -e
cd "$(dirname "$0")/.."
python3 tools/check_common.py
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cc -O2 -fPIC -shared -o "$T/mc.so" move-it-cat/move_it_cat.c -lm
OMC=${1:-$T/mc.so}; HAT07=${2:-}   # 2nd argument: "b143" when the reference is the 1.4.2 build (toms 4 semitones lower), "b142" when the reference is the 1.4.1 build (hat + tom Level 15), "b141" when it is the 1.4.0 build (only the toms differ), "hat07" when it is a 1.3 build
for t in test_synth test_padfx test_voicing test_humanize test_kits test_tomtune test_v142 test_v143; do cc -O2 -w -o "$T/$t" tools/$t.c -ldl -lm; done
"$T/test_synth" "$T/mc.so" | tail -1
"$T/test_padfx" "$T/mc.so" "$OMC" | tail -1
"$T/test_voicing" "$T/mc.so" | tail -1
"$T/test_humanize" "$T/mc.so" "$OMC" $HAT07 | tail -1
"$T/test_kits" "$T/mc.so" | tail -1
[ "$HAT07" = b141 ] && "$T/test_tomtune" "$T/mc.so" "$OMC" | tail -1   # needs the 1.4.0 build as the reference
[ "$HAT07" = b142 ] && "$T/test_v142" "$T/mc.so" "$OMC" | tail -1     # needs the 1.4.1 build as the reference
[ "$HAT07" = b143 ] && "$T/test_v143" "$T/mc.so" "$OMC" | tail -1     # needs the 1.4.2 build as the reference
node tools/mock.js | tail -2 && rm -f frames.json
node tools/robust.js | tail -3
node tools/uitest.js
node tools/pageorder.js
cc -O2 -w -o "$T/test_rsnap" tools/test_rsnap.c -ldl
"$T/test_rsnap" "$T/mc.so" > "$T/snap.json" && node tools/webuicheck.mjs move-it-cat "$T/snap.json"
node tools/spottest.mjs move-it-cat/ui_chain.js
node tools/tagtest.mjs move-it-cat/ui_chain.js
node tools/drumtest.mjs move-it-cat/ui_chain.js
for m in move-it-cat play-it-cat; do [ -f $m/ui_chain.js ] && node tools/chaintest.mjs $m/ui_chain.js | tail -1; done; true
