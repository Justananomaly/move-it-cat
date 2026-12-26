#!/usr/bin/env python3
"""The web UI's space cat: the white helmet cat of the Space Cat Visualizer (cat_head() in SpaceCatVisualizer.c), as one inline SVG.

Every number below is that function's own geometry (design unit s = 100): the bongo head outline with its small rounded ear tips, the pink
inner ears, black dot eyes and w mouth, the glass dome with its collar (violet stripe, bolts, status lamps, nameplate with a paw, air-hose
ports) and the antenna with its glowing ball. Only the blinking, a slow hover and the lamps are animated (CSS, compositor only)."""
import math

CYAN, VIOLET, PINK = (0.10, 0.90, 1.00), (0.58, 0.32, 1.00), (1.00, 0.22, 0.82)
def hexc(c, k=1.0):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v * k * 255)))) for v in c)
def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
WHITE = (1.0, 1.0, 1.0)

S = 100.0
YC = 0.545 * S; RIN = 0.9 * S; HY = YC - 0.52 * S; R = math.hypot(YC - HY, RIN)
CRX, CRY = 1.1 * S, 0.27 * S; RIY = CRY * RIN / CRX; SIDE = 0.2 * S
TB = math.asin((YC - HY) / R)
SX, SY = 0.86 * S, 0.72 * S; HC = YC - 0.62 * SY
INK = (0.06, 0.06, 0.08); LINE = (0.20, 0.20, 0.24); FUR = (0.96, 0.96, 0.98)
METAL_HI, METAL_LO = (0.93, 0.94, 0.99), (0.42, 0.44, 0.58)

def f(v): return ("%.2f" % v).rstrip("0").rstrip(".")
def P(x, y): return "%s %s" % (f(x), f(y))
def arc_path(cx, cy, rx, ry, t0, t1, n=24):
    pts = ["%s,%s" % (f(cx + math.cos(t0 + (t1 - t0) * i / n) * rx), f(cy + math.sin(t0 + (t1 - t0) * i / n) * ry)) for i in range(n + 1)]
    return "M" + " L".join(pts)

# the bongo head outline (bongo_outline in the visualizer): six quadratic segments, mirrored
L = [(-0.84, 1.30, -0.99, 0.80, -0.98, 0.18), (-0.98, 0.18, -0.97, -0.10, -0.90, -0.30), (-0.90, -0.30, -0.86, -0.68, -0.77, -0.99),
     (-0.77, -0.99, -0.72, -1.09, -0.64, -1.01), (-0.64, -1.01, -0.48, -0.80, -0.24, -0.62), (-0.24, -0.62, 0.00, -0.70, 0.24, -0.62)]
def head_path():
    d = "M" + P(L[0][0] * SX, HC + L[0][1] * SY)
    for q in L: d += " Q" + P(q[2] * SX, HC + q[3] * SY) + " " + P(q[4] * SX, HC + q[5] * SY)
    for k in range(4, -1, -1):
        q = L[k]; d += " Q" + P(-q[2] * SX, HC + q[3] * SY) + " " + P(-q[0] * SX, HC + q[1] * SY)
    return d + " Z"
IE = [(-0.77, -0.44), (-0.73, -0.64), (-0.675, -0.83), (-0.645, -0.85), (-0.55, -0.74), (-0.42, -0.62), (-0.60, -0.53)]
def ear_path(sign):
    pts = [(sign * (-x) * SX if sign > 0 else x * SX, HC + y * SY) for x, y in IE]
    return "M" + " L".join("%s,%s" % (f(x), f(y)) for x, y in pts) + " Z"

def antenna_pct():
    """where the antenna ball sits as a percentage of the cat's viewBox (the web page puts a pulsing glow overlay there)"""
    t = -1.05; x1, y1 = math.cos(t) * R * 1.24, HY + math.sin(t) * R * 1.24
    vx, vy, vw, vh = VB
    return (x1 - vx) / vw * 100, (y1 - vy) / vh * 100
VB = (-122, -142, 244, 250)
def cat_svg(uid="c"):
    g = lambda n: "%s%s" % (uid, n)
    o = []
    A = o.append
    vb = VB
    A('<svg class="cat" viewBox="%d %d %d %d" role="img" aria-label="Space cat in a glass helmet" xmlns="http://www.w3.org/2000/svg">' % vb)
    A("<defs>")
    A('<radialGradient id="%s" cx="0" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#0f1733" stop-opacity=".22"/><stop offset="1" stop-color="#080d21" stop-opacity=".5"/></radialGradient>' % (g("dome"), f(HY - R * .25), f(R)))
    A('<linearGradient id="%s" x1="-110" x2="110" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="%s"/><stop offset=".4" stop-color="#b3b8d9"/><stop offset="1" stop-color="%s"/></linearGradient>' % (g("side"), hexc(METAL_LO), hexc((0.3, 0.32, 0.45))))
    A('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#8c91b8"/><stop offset="1" stop-color="#383d5c"/></radialGradient>' % (g("under"), f(-.3 * CRX * .6), f(YC + SIDE + .2 * CRY), f(CRX)))
    A('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></radialGradient>' % (g("top"), f(-.4 * CRX * .5), f(YC - .6 * CRY * .5), f(CRX), hexc(METAL_HI), hexc(METAL_LO)))
    A('<radialGradient id="%s" cx="0" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#050510"/><stop offset="1" stop-color="#1a1c33"/></radialGradient>' % (g("open"), f(YC + RIY * .5), f(RIN)))
    A('<linearGradient id="%s" x1="-110" x2="110" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d8dbec"/><stop offset="1" stop-color="%s"/></linearGradient>' % (g("lip"), hexc(METAL_LO)))
    A('<radialGradient id="%s" cx="0" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset=".86" stop-color="%s" stop-opacity="0"/><stop offset="1" stop-color="%s" stop-opacity=".22"/></radialGradient>' % (g("ring"), f(HY), f(R), hexc(CYAN), hexc(mix(CYAN, WHITE, .5))))
    A('<linearGradient id="%s" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#f7f7ff"/><stop offset="1" stop-color="#9ea1c4"/></linearGradient>' % g("plate"))
    A('<radialGradient id="%s"><stop offset="0" stop-color="%s" stop-opacity=".85"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (g("glow"), hexc(PINK), hexc(PINK)))
    A('<radialGradient id="%s"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>' % g("lampglow"))
    A('<linearGradient id="%s" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#e8ebf8"/><stop offset="1" stop-color="#6b7094"/></linearGradient>' % g("port"))
    A('<clipPath id="%s"><path d="M%s A%s %s 0 1 1 %s Z"/><ellipse cx="0" cy="%s" rx="%s" ry="%s"/></clipPath>' % (
        g("clip"), P(-math.sqrt((R * .965) ** 2 - (YC - HY) ** 2), YC), f(R * .965), f(R * .965), P(math.sqrt((R * .965) ** 2 - (YC - HY) ** 2), YC), f(YC), f(RIN), f(RIY)))
    A('<linearGradient id="%s" x1="0" x2="0" y1="%s" y2="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fbfbff"/><stop offset=".62" stop-color="#f6f5ff"/><stop offset="1" stop-color="#efeefa"/></linearGradient>' % (g("fur"), f(HC - .9 * SY), f(YC + RIY)))   # fully opaque: the neck must never look see-through
    A("</defs>")
    A('<g class="hover">')
    # 1. glass interior + far rim
    t0, t1 = math.pi - TB, 2 * math.pi + TB
    xe = R * math.cos(t0); ye = HY + R * math.sin(t0)
    dome = "M%s A%s %s 0 1 1 %s Z" % (P(xe, ye), f(R), f(R), P(-xe, ye))
    A('<path d="%s" fill="url(#%s)"/>' % (dome, g("dome")))
    A('<path d="%s" fill="none" stroke="%s" stroke-opacity=".18" stroke-width="%s" stroke-linecap="round"/>' % (arc_path(0, HY, R * .97, R * .97, -2.6, -.55, 30), hexc(mix(CYAN, WHITE, .5)), f(R * .02 * 1.6)))
    # 2. collar body + dark opening
    A('<ellipse cx="0" cy="%s" rx="%s" ry="%s" fill="#00000a" fill-opacity=".45"/>' % (f(YC + SIDE + CRY * .6), f(CRX * 1.05), f(CRY * 1.1)))
    A('<ellipse cx="0" cy="%s" rx="%s" ry="%s" fill="url(#%s)"/>' % (f(YC + SIDE), f(CRX), f(CRY), g("under")))
    A('<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (f(-CRX), f(YC), f(2 * CRX), f(SIDE), g("side")))
    A('<ellipse cx="0" cy="%s" rx="%s" ry="%s" fill="url(#%s)"/>' % (f(YC), f(CRX), f(CRY), g("top")))
    A('<ellipse cx="0" cy="%s" rx="%s" ry="%s" fill="url(#%s)"/>' % (f(YC), f(RIN), f(RIY), g("open")))
    # 3. the head, clipped to the glass dome + collar opening so it never spills onto the metal
    A('<g clip-path="url(#%s)">' % g("clip"))
    A('<path d="%s" fill="url(#%s)" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (head_path(), g("fur"), hexc(LINE), f(.07 * S)))
    for sg in (-1, 1):
        A('<path d="%s" fill="#ffb3c7" stroke="#ff94b3" stroke-width="3" stroke-linejoin="round"/>' % ear_path(sg))
    ey, ex, er = HC + .02 * SY, .42 * SX, .07 * S
    A('<g class="eyes">')
    for sg in (-1, 1): A('<ellipse class="eye" cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (f(sg * ex), f(ey), f(er), f(er), hexc(INK)))
    A("</g>")
    my, mw = HC + .06 * SY, .12 * SX
    d = "M%s Q%s %s Q%s %s" % (P(-mw, my - .01 * SY), P(-mw * .55, my + .12 * SY), P(0, my), P(mw * .55, my + .12 * SY), P(mw, my - .01 * SY))
    A('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (d, hexc(INK), f(.07 * S * .75)))
    A("</g>")
    # 4. collar FRONT lip, stripe, gasket, bevel, bolts, lamps, nameplate, ports
    lip = "M%s A%s %s 0 0 1 %s L%s A%s %s 0 0 0 %s Z" % (P(CRX, YC), f(CRX), f(CRY), P(-CRX, YC), P(-RIN, YC), f(RIN), f(RIY), P(RIN, YC))
    A('<path d="%s" fill="url(#%s)"/>' % (lip, g("lip")))
    A('<path d="%s" fill="none" stroke="%s" stroke-opacity=".9" stroke-width="2.5"/>' % (arc_path(0, YC, RIN, RIY, .05, math.pi - .05, 30), hexc(METAL_HI)))
    SRX, SCY, SW = CRX * .995, YC + SIDE * .55, SIDE * .35
    A('<path d="%s" fill="none" stroke="%s" stroke-opacity=".92" stroke-width="%s"/>' % (arc_path(0, SCY, SRX, CRY, .12, math.pi - .12, 40), hexc(VIOLET), f(SW)))
    A('<path d="%s" fill="none" stroke="#12121f" stroke-opacity=".85" stroke-width="3.2"/>' % arc_path(0, YC, RIN * .985, RIY * .985, .04, math.pi - .04, 30))
    A('<path d="%s" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1.6"/>' % arc_path(0, YC, CRX * .985, CRY * .97, .18, math.pi - .18, 30))
    A('<path d="%s" fill="none" stroke="#1f2138" stroke-opacity=".85" stroke-width="2.2"/>' % arc_path(0, YC + SIDE, CRX * .998, CRY, .06, math.pi - .06, 30))
    for j in range(6):
        t = math.pi * (.2165 + .113 * j); bx = math.cos(t) * CRX * .985; by = YC + math.sin(t) * CRY
        A('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#292b45" stroke-opacity="%s" stroke-width="1.1"/>' % (f(bx), f(by + SIDE * .12), f(bx), f(by + SIDE * .92), f(.65 * math.sin(t))))
    for j in range(7):
        if j in (3, 5): continue
        t = math.pi * (.16 + .113 * j); bx = math.cos(t) * SRX; by = SCY + math.sin(t) * CRY
        A('<circle cx="%s" cy="%s" r="%s" fill="#4d5170"/><circle cx="%s" cy="%s" r="%s" fill="%s" fill-opacity=".95"/>' % (f(bx), f(by), f(SW * .4), f(bx - SW * .10), f(by - SW * .13), f(SW * .19), hexc(METAL_HI)))
    for j, (cls, col) in enumerate((("lamp-power", (0.35, 1.0, 0.55)), ("lamp-beat", PINK), ("lamp-fill", (1.0, 0.35, 0.55)))):
        t = math.pi * (.700 + .025 * j); bx = math.cos(t) * SRX; by = SCY + math.sin(t) * CRY
        A('<g class="lamp %s"><circle cx="%s" cy="%s" r="%s" fill="#141424"/>' % (cls, f(bx), f(by), f(SW * .42)))
        A('<circle class="lamp-dim" cx="%s" cy="%s" r="%s" fill="%s" fill-opacity=".35"/><circle class="lamp-lit" cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(bx), f(by), f(SW * .30), hexc(col, .55), f(bx), f(by), f(SW * .30), hexc(col)))
        A('<circle class="lamp-lit" cx="%s" cy="%s" r="%s" fill="url(#%s)" fill-opacity=".55"/><circle class="lamp-lit" cx="%s" cy="%s" r="%s" fill="#fff" fill-opacity=".8"/></g>' % (f(bx), f(by), f(SW * .9), g("lampglow"), f(bx - SW * .09), f(by - SW * .10), f(SW * .10)))
    px, py, pw, ph = 0, YC + CRY + SIDE * .5, .19 * S, SIDE * .46
    A('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#5a5d7a"/>' % (f(px - pw), f(py - ph), f(2 * pw), f(2 * ph), f(ph * .45)))
    A('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="url(#%s)"/>' % (f(px - pw * .86), f(py - ph * .76), f(2 * pw * .86), f(2 * ph * .76), f(ph * .4), g("plate")))
    e = ph * .34
    A('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ff8cad"/>' % (f(px), f(py + e * .35), f(e * .75), f(e * .6)))
    for i in (-1, 0, 1): A('<circle cx="%s" cy="%s" r="%s" fill="#ff8cad"/>' % (f(px + i * e * .72), f(py - e * .55 + (.18 * e if i else 0)), f(e * .3)))
    for k in (-1, 1):
        hx2, hy2 = k * CRX * .985, YC + SIDE * .5 + math.sin(.08) * CRY
        A('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#%s)"/><ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#141421"/>' % (f(hx2), f(hy2), f(S * .055), f(SIDE * .62), g("port"), f(hx2 + k * S * .012), f(hy2), f(S * .024), f(SIDE * .3)))
    # 5. glass in FRONT of the head: tinted rim, crisp rim line, sheen, highlight + sparkle, streaks
    A('<path d="%s" fill="url(#%s)"/>' % (dome, g("ring")))
    A('<path d="%s" fill="none" stroke="%s" stroke-opacity=".85" stroke-width="%s"/>' % (arc_path(0, HY, R, R, t0, t1, 60), hexc(mix(WHITE, CYAN, .25)), f(R * .022)))
    A('<path d="%s" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="%s" stroke-linecap="round"/>' % (arc_path(0, HY, R * .80, R * .80, -2.85, -1.75, 24), f(R * .16)))
    A('<path d="%s" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="%s" stroke-linecap="round"/>' % (arc_path(0, HY, R * .86, R * .86, -2.75, -2.05, 20), f(R * .045)))
    A('<circle cx="%s" cy="%s" r="%s" fill="#fff" fill-opacity=".8"/>' % (f(math.cos(-1.92) * R * .86), f(HY + math.sin(-1.92) * R * .86), f(R * .022)))
    A('<path d="%s" fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="%s" stroke-linecap="round"/>' % (arc_path(0, HY, R * .62, R * .62, -.05, .55, 20), f(R * .06)))
    A('<path d="%s" fill="none" stroke="%s" stroke-opacity=".45" stroke-width="%s" stroke-linecap="round"/>' % (arc_path(0, HY, R * .9, R * .9, -.45, .35, 20), hexc(mix(CYAN, WHITE, .3)), f(R * .03)))
    A("</g>")
    # antenna (outside the hover group's glass, drawn last): rod + glowing ball in the theme's pink
    t = -1.05; x0, y0 = math.cos(t) * R, HY + math.sin(t) * R; x1, y1 = math.cos(t) * R * 1.24, HY + math.sin(t) * R * 1.24
    A('<g class="hover"><path d="M%s L%s" stroke="#9ea6c7" stroke-width="%s" stroke-linecap="round"/>' % (P(x0, y0), P(x1, y1), f(R * .035)))
    A('<circle class="ant-glow" cx="%s" cy="%s" r="%s" fill="url(#%s)"/>' % (f(x1), f(y1), f(R * .26), g("glow")))
    A('<circle cx="%s" cy="%s" r="%s" fill="%s"/><circle cx="%s" cy="%s" r="%s" fill="#fff" fill-opacity=".75"/></g>' % (f(x1), f(y1), f(R * .055), hexc(PINK), f(x1 - R * .016), f(y1 - R * .016), f(R * .02)))
    A("</svg>")
    return "".join(o)

if __name__ == "__main__":
    import sys
    svg = cat_svg()
    open(sys.argv[1] if len(sys.argv) > 1 else "cat.svg", "w").write(svg)
    print(len(svg), "bytes")
