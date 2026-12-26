#!/usr/bin/env python3
"""Renders the still galaxy picture used as the web UI's background: tools/backdrop.webp (checked into the repository, so normal builds do not need
a browser; run this only when you change galaxy_paint.js or the darkness).
  needs:  pip install playwright && playwright install chromium
  usage:  python3 tools/make_backdrop.py [dim]      dim = 0..1, how much of the galaxy's brightness is kept (default 0.62)"""
import os, sys, base64, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.62
W, H, QUALITY = 2400, 1500, 0.8
SCRIPT = open(os.path.join(ROOT, "tools", "galaxy_paint.js")).read()
PAGE = "<!doctype html><body style='margin:0;background:#000'><canvas id=c></canvas><script>%s</script></body>" % SCRIPT
def main(out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H}); pg.set_content(PAGE)
        data = pg.evaluate("""([W, H, DIM, Q]) => { const c = document.getElementById('c'); paintGalaxy(c, W, H, 0.67);
            const g = c.getContext('2d'); g.globalCompositeOperation = 'source-over'; g.fillStyle = 'rgba(0,0,0,' + (1 - DIM) + ')'; g.fillRect(0, 0, W, H);
            return c.toDataURL('image/webp', Q); }""", [W, H, DIM, QUALITY])
        b.close()
    raw = base64.b64decode(data.split(",", 1)[1]); open(out, "wb").write(raw); print("backdrop: %dx%d webp, %d KB, dim %.2f -> %s" % (W, H, len(raw) // 1024, DIM, out))
if __name__ == "__main__": main(os.path.join(ROOT, "tools", "backdrop.webp"))
