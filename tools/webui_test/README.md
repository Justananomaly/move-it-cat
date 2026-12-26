# Remote UI browser test
A stand-in for Schwung Manager's Remote UI page (`parent.html`) embeds the module's real `web_ui.html` in the same sandboxed iframe, with Schwung's
own `schwung-remote-api.js`, replays values the way the manager does (including the compact-state case of Move it, Cat!) and records every
`setParam`. `interact.py` then drags knobs, clicks chips and cat switches, uses the keyboard and the list picker, changes values "on the Move" and
checks what was sent and what the page shows. Run `sh tools/webui_test/run.sh move-it-cat` (or `play-it-cat`) with `SCHWUNG=<your Schwung checkout>`.
