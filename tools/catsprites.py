#!/usr/bin/env python3
"""space-cat sprites: a Bongo-style cat head in a glass space helmet, 1-bit for the Move's 128x64 display.

BIG / DJ  : head, ears and dome rasterised straight from Space Cat Visualizer v4.2.2's own curves (bongo_outline + the helmet dome).
MINI / DJS / TINY : hand-set pixel versions of the same design (the visualizer shapes turn to mush below ~24 px).
All five share the look: round glass dome with a gap around the head, ears sticking up inside it, dot eyes, a w mouth, the head dropping
into a saucer collar (dark gasket line between head and ring; one shared, symmetric collar with a centre badge and evenly spaced lights).
Frames: norm / blink / hit.  No headphones, no sunglasses.  Returns PIL '1' images (white = lit)."""
import math
import numpy as np
from PIL import Image, ImageDraw
PI = math.pi
SS = 8


def bez(p0, p1, p2, n):
    t = np.linspace(0, 1, n)[:, None]; u = 1 - t
    return u * u * np.array(p0) + 2 * u * t * np.array(p1) + t * t * np.array(p2)

L = [(-0.84, 1.30, -0.99, 0.80, -0.98, 0.18), (-0.98, 0.18, -0.97, -0.10, -0.90, -0.30), (-0.90, -0.30, -0.86, -0.68, -0.77, -0.99),
     (-0.77, -0.99, -0.72, -1.09, -0.64, -1.01), (-0.64, -1.01, -0.48, -0.80, -0.24, -0.62), (-0.24, -0.62, 0.00, -0.70, 0.24, -0.62)]
IE = [(-0.77, -0.44), (-0.73, -0.64), (-0.675, -0.83), (-0.645, -0.85), (-0.55, -0.74), (-0.42, -0.62), (-0.60, -0.53)]

def outline_unit():
    pts = []
    for k, s in enumerate(L):
        b = bez(s[0:2], s[2:4], s[4:6], 24 if k == 5 else 14); pts += list(b if not pts else b[1:])
    for k in range(4, -1, -1):
        s = L[k]; q = [(-s[(2 - j) * 2], s[(2 - j) * 2 + 1]) for j in range(3)]
        pts += list(bez(q[0], q[1], q[2], 14)[1:])
    return np.array(pts)

class Cv:
    def __init__(s, W, H):
        s.W, s.H = W, H; s.im = Image.new('L', (W * SS, H * SS), 0); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(float(x) * SS, float(y) * SS) for x, y in pts]
    def poly(s, pts, v=255): s.d.polygon(s.P(pts), fill=v)
    def ell(s, cx, cy, rx, ry, v=255): s.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=v)
    def line(s, pts, w=1.0, v=255):
        P = s.P(pts); s.d.line(P, fill=v, width=max(1, int(round(w * SS))), joint='curve'); r = w * SS / 2
        for q in (P[0], P[-1]): s.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=v)
    def rect(s, x0, y0, x1, y1, v=255): s.d.rectangle([x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1], fill=v)
    def arr(s): return np.asarray(s.im, np.float32)
    def put(s, a):  # replace the canvas with an array
        s.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); s.d = ImageDraw.Draw(s.im)
    def paint(s, mask, v):   # mask: float array 0..255 at SS resolution -> v where mask
        a = s.arr(); m = mask / 255.0; s.put(a * (1 - m) + v * m)
    def result(s, thr=0.45):
        a = s.arr().reshape(s.H, SS, s.W, SS).mean((1, 3)) / 255.0
        return a >= thr, a

def arcpts(cx, cy, rx, ry, t0, t1, n=100): return [(cx + math.cos(t0 + (t1 - t0) * i / n) * rx, cy + math.sin(t0 + (t1 - t0) * i / n) * ry) for i in range(n + 1)]


def boost(P, f):
    """stretch the ears upward (unit coords, y down) so they stay readable"""
    Q = P.copy(); m = Q[:, 1] < -0.62; Q[m, 1] = -0.62 + (Q[m, 1] + 0.62) * f; return Q

def thr(cv, t=0.5):
    return (cv.arr().reshape(cv.H, SS, cv.W, SS).mean((1, 3)) / 255.0) >= t

def grow(b, r=1):
    o = b.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 0.5: o |= np.roll(np.roll(b, dy, 0), dx, 1)
    return o

# BIG (close-up) and DJ (booth): W,H,s = canvas and the visualizer's size unit (the collar comes from COLLAR)
SPECS = {
 'BIG': dict(W=41, H=37, s=16.0, eye=(2, 3, 5), mouth_dy=0, ant=3),
 'DJ':  dict(W=31, H=28, s=12.2, eye=(2, 2, 4), mouth_dy=0, ant=3),
}


# collar: one clean saucer ring shared by every sprite. A top lip the dome sits on, one dark light-band row with a centre
# badge and evenly spaced lights (mirror-symmetric), a full lower rim and a narrower underside. 'cw' = collar half-widths top->bottom.
COLLAR = {
 'BIG':  dict(cw=[16, 18, 19, 19, 18, 15, 10], band=2, badge=2, gap=3),
 'DJ':   dict(cw=[13, 14, 15, 15, 13, 9], band=2, badge=1, gap=3),
 'MINI': dict(cw=[12, 13, 13, 11, 7], band=1, badge=1, gap=3),
 'DJS':  dict(cw=[10, 11, 10, 7], band=1, badge=0, gap=3),
 'TINY': dict(cw=[8, 9, 8, 5], band=1, badge=0, gap=3),
}
def collar(img, name, frame=None):
    sp = COLLAR[name]; H, W = img.shape; c = (W - 1) // 2; cw = sp['cw']; y0 = H - len(cw)
    for r, h in enumerate(cw):
        for x in range(W): img[y0 + r, x] = abs(x - c) <= h
    br = y0 + sp['band']; hb = cw[sp['band']]
    for x in range(W):
        k = abs(x - c)
        if k <= hb - 2: img[br, x] = False             # 2-px white end caps keep the collar's outline solid
    lights = list(range(0, sp['badge'] + 1))
    k = sp['badge'] + sp['gap']
    while k <= hb - 3: lights.append(k); k += sp['gap']
    for k in lights: img[br, c + k] = True; img[br, c - k] = True
    return img

def build_big(name, frame):
    sp = SPECS[name]; W, H, s = sp['W'], sp['H'], sp['s']; c = (W - 1) // 2; cx = W / 2.0
    y0 = H - len(COLLAR[name]['cw'])
    R = math.hypot(0.52 * s, 0.9 * s)
    yc = y0 - 1.6; hy = yc - 0.52 * s; tb = math.asin(0.52 * s / R)
    sx, sy = 0.86 * s, 0.72 * s; hc = yc - 0.62 * sy
    dm = Cv(W, H); dm.line(arcpts(cx, hy, R, R, PI - tb, 2 * PI + tb, 240), 1.0); dm.rect(0, yc + 0.5, W, H, 0); dome = thr(dm, 0.42)
    O = outline_unit(); O = np.stack([cx + O[:, 0] * sx, hc + O[:, 1] * sy], 1)
    hm = Cv(W, H); hm.poly(O); head = thr(hm, 0.5)
    head[y0 - 1:, :] = False
    cm = Cv(W, H); cm.ell(cx, hy, R * 0.985, R * 0.985); head &= thr(cm, 0.5) | (np.arange(H)[:, None] >= int(yc))
    em = Cv(W, H)
    for k in (-1, 1): em.poly([(cx + (x if k < 0 else -x) * sx, hc + y * sy) for x, y in IE])
    ears = thr(em, 0.55) & head
    img = dome & ~grow(head, 1)
    img |= head; img &= ~ears
    collar(img, name)                                     # shared saucer collar
    # face (integer, symmetric about the centre column)
    ew, eh, eoff = sp['eye']
    ey = int(round(hc + 0.02 * sy - eh / 2.0))
    def px_(x, y, v=False):
        if 0 <= x < W and 0 <= y < H: img[y, x] = v
    for sg in (-1, 1):
        x0 = (c - eoff - ew + 1) if sg < 0 else (c + eoff)
        if frame == 'blink':
            for i in range(ew): px_(x0 + i, ey + eh - 1)
        elif frame == 'hit':       # happy ^ ^, centred on the eye (mirror-symmetric about the centre column)
            xm = c + sg * (eoff + (ew - 1) // 2 + (1 if sg > 0 else 0) - (1 if sg > 0 else 0))
            xm = c - eoff - (ew - 1) // 2 if sg < 0 else c + eoff + (ew - 1) // 2
            ya = ey + eh - 2
            px_(xm, ya - 1 if eh >= 3 else ya); px_(xm - 1, ya if eh >= 3 else ya + 1); px_(xm + 1, ya if eh >= 3 else ya + 1)
        else:
            for i in range(ew):
                for j in range(eh): px_(x0 + i, ey + j)
    my = int(round(hc + 0.06 * sy + 0.6)) + sp['mouth_dy']
    if frame == 'hit':
        for i in range(7): px_(c - 3 + i, my + (0 if i in (0, 3, 6) else 1))
    else:
        for i in range(5): px_(c - 2 + i, my + (0 if i % 2 == 0 else 1))
    # antenna
    ta = -1.05; ax, ay = int(round(cx + math.cos(ta) * R)), int(round(hy + math.sin(ta) * R))
    for i in range(sp['ant']): px_(ax + i, ay - i, True)
    tx, ty = ax + sp['ant'], ay - sp['ant']
    for a_ in (0, 1):
        for b_ in (0, 1): px_(tx + a_, ty - 1 + b_, True)
    return img

DEF = {
 'TINY': dict(W=19, H=19, dome=(1, 2, 17, 18), clip=14, ant=(14, 3, 2),
   head={5: ".....##...", 6: "....####..", 7: "....######", 8: "...#######", 9: "...#######", 10: "...#######", 11: "...#######", 12: "...#######", 13: "...#######"},
   inner=[(5, 6)], eyes=(1, 2, 3, 8), mouth=(5, 11), glint=[]),
 'DJS': dict(W=23, H=20, dome=(1, 2, 21, 22), clip=15, ant=(17, 4, 2),
   head={5: "......##....", 6: ".....####...", 7: ".....#######", 8: "....########", 9: "....########", 10: "...#########", 11: "...#########", 12: "...#########", 13: "...#########", 14: "...#########"},
   inner=[(6, 6), (7, 6)], eyes=(2, 2, 4, 10), mouth=(5, 12), glint=[]),
 'MINI': dict(W=27, H=25, dome=(2, 2, 24, 24), clip=19, ant=(19, 4, 3),   # b4: smaller, rounder head with a clear gap inside the glass
   head={5: ".........#....", 6: "........##....", 7: "........###...", 8: ".......#######", 9: "......########", 10: ".....#########", 11: ".....#########",
         12: ".....#########", 13: ".....#########", 14: ".....#########", 15: ".....#########", 16: "......########", 17: "......########", 18: ".......#######"},
   inner=[], eyes=(2, 2, 3, 11), mouth=(5, 14), glint=[]),
}

def build_small(name, frame):
    d = DEF[name]; W, H = d['W'], d['H']; c = (W - 1) // 2
    im = Image.new('1', (W, H), 0); ImageDraw.Draw(im).ellipse(d['dome'], outline=1)
    img = np.array(im, dtype=bool); img[d['clip'] + 1:, :] = False
    head = np.zeros((H, W), bool)
    for y, row in d['head'].items():
        for x, ch in enumerate(row):
            if ch == '#': head[y, x] = True; head[y, 2 * c - x] = True
    kl = head.copy()
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)): kl |= np.roll(np.roll(head, dy, 0), dx, 1)
    img &= ~kl; img |= head
    if frame != 'back':                                    # 'back' = the back of the head (the car): no inner-ear shadow, no face
        for (x, y) in d['inner']: img[y, x] = False; img[y, 2 * c - x] = False
    collar(img, name)                                     # shared saucer collar
    def px(x, y, v=False):
        if 0 <= x < W and 0 <= y < H: img[y, x] = v
    ew, eh, eoff, ey = d['eyes']
    for s_ in ((-1, 1) if frame != 'back' else ()):
        x0 = (c - eoff - ew + 1) if s_ < 0 else (c + eoff)
        cxe = x0 + (ew - 1) / 2.0
        if frame == 'blink':
            for i in range(-1, ew + 1) if ew == 1 else range(ew): px(x0 + i, ey + eh - 1)
        elif frame == 'hit':       # happy ^ ^
            xm = int(round(cxe)); px(xm - 1, ey + eh - 1); px(xm, ey + eh - 2); px(xm + 1, ey + eh - 1)
        else:
            for i in range(ew):
                for j in range(eh): px(x0 + i, ey + j)
    mw, my = d['mouth']
    if frame == 'back': pass
    elif frame == 'hit':
        # same w, a bit bolder: 7 wide with the valleys one row lower
        mx = c - 3
        for i in range(7): px(mx + i, my + (0 if i in (0, 3, 6) else 1))
    else:
        mx = c - 2
        for i in range(5): px(mx + i, my + (0 if i % 2 == 0 else 1))
    ax, ay, n = d['ant']
    # antenna from the dome's upper right: stalk + 2x2 tip
    for i in range(n): px(ax + i, ay - i, True)
    for a_ in (0, 1):
        for b_ in (0, 1): px(ax + n + a_, ay - n - 1 + b_, True)
    return img


def sprite(name, frame):
    """PIL '1' image of one sprite frame (white = lit)"""
    img = build_big(name, frame) if name in SPECS else build_small(name, frame)
    return Image.fromarray(img.astype(np.uint8) * 255).convert('1')

SIZES = ('BIG', 'DJ', 'MINI', 'DJS', 'TINY')

if __name__ == '__main__':
    Z = 10; rows = []
    sh = Image.new('L', (60 * Z * 3 // 2, 120 * Z // 2), 60)
    x = 4
    for n in SIZES:
        for f in ('norm', 'hit', 'blink'):
            im = sprite(n, f).convert('L').resize((sprite(n, f).size[0] * Z // 2, sprite(n, f).size[1] * Z // 2), Image.NEAREST)
            sh.paste(im, (x, 4)); x += im.size[0] + 4
    sh.save('sprites_preview.png'); print(sh.size)
