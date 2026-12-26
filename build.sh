#!/bin/sh
# builds the move-it-cat Schwung install file (version: ./VERSION) into ./dist
# Needs: python3 + numpy + Pillow, and either zig (https://ziglang.org, or `pip install ziglang`)
#        or an aarch64-linux-gnu-gcc cross compiler.
set -e
cd "$(dirname "$0")"
VER=$(tr -d ' \r\n' < VERSION)
python3 tools/kits.py
python3 tools/gen.py
python3 tools/sprites.py
python3 tools/build_ui.py
python3 tools/build_canvas.py
python3 tools/webui.py
if command -v zig >/dev/null 2>&1; then CC="zig cc -target aarch64-linux-gnu.2.28 -mcpu=cortex_a72"
elif python3 -c "import ziglang" 2>/dev/null; then CC="python3 -m ziglang cc -target aarch64-linux-gnu.2.28 -mcpu=cortex_a72"
else CC="aarch64-linux-gnu-gcc -mcpu=cortex-a72"; fi
rm -rf dist && mkdir -p dist/move-it-cat
$CC -O2 -fPIC -shared -fvisibility=hidden -Wall -Wextra -s -o dist/move-it-cat/dsp.so move-it-cat/move_it_cat.c -lm
cp move-it-cat/module.json move-it-cat/ui.js move-it-cat/ui_chain.js move-it-cat/help.json move-it-cat/web_ui.html dist/move-it-cat/
(cd dist && tar --owner=0 --group=0 -czf move-it-cat-v$VER.tar.gz move-it-cat)
ls -l dist/*.tar.gz
