#!/bin/sh
# Memory + undefined-behaviour check: builds the engine with AddressSanitizer and UndefinedBehaviorSanitizer and runs every C test against it.
# Any out-of-bounds access, use-after-free, signed overflow, bad shift, NaN-to-int conversion ... stops the test with a stack trace.  usage: sh tools/sanitize.sh
set -e
cd "$(dirname "$0")/.."
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ASAN=$(gcc -print-file-name=libasan.so); UBSAN=$(gcc -print-file-name=libubsan.so)
export ASAN_OPTIONS=detect_leaks=0:abort_on_error=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
gcc -g -O1 -fno-omit-frame-pointer -fno-sanitize-recover=all -fsanitize=address,undefined -fPIC -shared -Wall -Wextra -o "$T/mc.so" move-it-cat/move_it_cat.c -lm
for t in test_synth test_padfx test_voicing test_humanize test_kits; do cc -O2 -w -o "$T/$t" tools/$t.c -ldl -lm; done
run() { LD_PRELOAD="$ASAN:$UBSAN" "$@" 2>&1 | tail -3; }
echo "sanitizers: test_synth";    run "$T/test_synth" "$T/mc.so"
echo "sanitizers: test_padfx";    run "$T/test_padfx" "$T/mc.so" "$T/mc.so"
echo "sanitizers: test_voicing";  run "$T/test_voicing" "$T/mc.so"
echo "sanitizers: test_kits";     run "$T/test_kits" "$T/mc.so"
echo "sanitizers: test_humanize"; run "$T/test_humanize" "$T/mc.so" "$T/mc.so"
