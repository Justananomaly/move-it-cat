#!/bin/sh
# Browser test of a module's Remote UI page (needs: pip install playwright; playwright install chromium; cc; python3).
# usage: sh tools/webui_test/run.sh move-it-cat|play-it-cat   (run from the repo root, after ./build.sh or tools/gen.py + tools/webui.py)
set -e
M=${1:?module}; cd "$(dirname "$0")/../.."
T=$(mktemp -d); trap 'kill $SRV 2>/dev/null; rm -rf "$T"' EXIT
case $M in move-it-cat) SRC=move-it-cat/move_it_cat.c; SEED=compact;; *) SRC=play-it-cat/play_it_cat.c; SEED=full;; esac
cc -O2 -fPIC -shared -o "$T/m.so" "$SRC" -lm; cc -O2 -w -o "$T/rs" tools/test_rsnap.c -ldl; if [ "$M" = move-it-cat ]; then "$T/rs" "$T/m.so" "kit=MN Dark Pulse" volume=61 pad=Snare pe_tune=7 > "$T/snap.json"; else "$T/rs" "$T/m.so" style=23 > "$T/snap.json"; fi
mkdir -p "$T/static" "$T/api/remote-ui/module-assets/$M"
python3 tools/webui_test/make_model.py "$M" "$T/snap.json" "$T/model_$M.json"
cp tools/webui_test/parent.html "$T/"; cp "$M/web_ui.html" "$T/api/remote-ui/module-assets/$M/"
SRCJS=${SCHWUNG:-../schwung}/schwung-manager/static/schwung-remote-api.js
[ -f "$SRCJS" ] || { echo "set SCHWUNG=<path to your Schwung checkout> (needs schwung-manager/static/schwung-remote-api.js)"; exit 1; }
cp "$SRCJS" "$T/static/"
PORT=${PORT:-8765}; python3 -m http.server --directory "$T" "$PORT" >/dev/null 2>&1 & SRV=$!; sleep 1
PORT=$PORT python3 tools/webui_test/interact.py "$M" "$SEED"
PORT=$PORT python3 tools/webui_test/contrast.py "$M" "$PORT"
