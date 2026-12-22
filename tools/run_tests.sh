#!/bin/sh
# builds a desktop copy of the Move it, Cat! engine and runs its tests. usage: tools/run_tests.sh [old_mc.so]
# The optional reference build (an earlier build of the engine) is used for the saved-state checks; without it the current build is compared with itself.
set -e
cd "$(dirname "$0")/.."
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cc -O2 -fPIC -shared -o "$T/mc.so" move-it-cat/move_it_cat.c -lm
OMC=${1:-$T/mc.so}
for t in test_synth test_padfx test_voicing test_humanize; do cc -O2 -w -o "$T/$t" tools/$t.c -ldl -lm; done
"$T/test_synth" "$T/mc.so" | tail -1
"$T/test_padfx" "$T/mc.so" "$OMC" | tail -1
"$T/test_voicing" "$T/mc.so" | tail -1
"$T/test_humanize" "$T/mc.so" "$OMC" | tail -1
node tools/mock.js | tail -2 && rm -f frames.json
node tools/robust.js | tail -3
node tools/uitest.js
node tools/pageorder.js
