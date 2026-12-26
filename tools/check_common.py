#!/usr/bin/env python3
"""The two modules share common/ (screens, knobs, cat, stars, fonts). The files are copied into both repositories, and in b5 one copy went
stale (Move it, Cat! kept an older knob with eyes). tools/common.md5 lists the agreed hash of every shared file and is identical in both
repositories, so a copy that drifts fails this check in the repository that drifted.
  python3 tools/check_common.py          check
  python3 tools/check_common.py write    after an intended change to common/: update the manifest, then copy common/ + the manifest to the other repo"""
import hashlib, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["common/" + f for f in sorted(os.listdir(os.path.join(ROOT, "common")))] + ["tools/gen.py", "tools/webcat.py", "tools/webui.py", "tools/web_ui_template.html", "tools/bigfont.py", "tools/tinyfont.py", "tools/tagtest.mjs", "tools/spottest.mjs", "tools/webuicheck.mjs", "tools/galaxy_paint.js", "tools/make_backdrop.py", "tools/backdrop.webp", "tools/webui_test/contrast.py", "tools/webui_test/interact.py"]
def digest(p): return hashlib.md5(open(os.path.join(ROOT, p), "rb").read()).hexdigest()
man = os.path.join(ROOT, "tools", "common.md5")
cur = "".join("%s  %s\n" % (digest(p), p) for p in FILES)
if len(sys.argv) > 1 and sys.argv[1] == "write": open(man, "w").write(cur); print("wrote", man); sys.exit(0)
want = dict((l.split("  ", 1)[1].strip(), l.split("  ", 1)[0]) for l in open(man).read().splitlines() if l.strip())
bad = [p for p in FILES if want.get(p) != digest(p)]
if bad: print("SHARED CODE OUT OF SYNC with the manifest (a stale copy, or an edit to only one repository): " + ", ".join(bad)); sys.exit(1)
print("shared code: %d files match the manifest (identical in both modules)" % len(FILES))
