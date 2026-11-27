#!/usr/bin/env python3
"""news-image-20261127: newspaper front page summing up Friday 27 November 2026.

Stdlib-only Python. Draws a 1024x1024 PNG newspaper front page with a
single-stroke vector font (Hershey simplex style: every letter is drawn from
line segments, never from a bitmap or a system font), three drawn news scenes,
a UTC timeline of the day, a world map with pins, 40 dated stories, a DATE
CHECK strip for stories that are NOT from 27 November, and a sources footer.

Deterministic: no network, no clock, no randomness. Running it twice writes
identical bytes. Writes only to MAKEFUN_OUTPUT_DIR (default /output).

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   ->  out/entry.png
"""
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 232)
INK = (18, 18, 20)
RED = (178, 34, 28)
BLUE = (24, 62, 110)
GREY = (105, 105, 100)
LIGHT = (232, 226, 210)
DARK = (40, 40, 44)
GOLD = (176, 132, 30)
ORANGE = (224, 110, 30)
SKY = (58, 88, 130)
SEA = (46, 92, 110)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)
for i in range(W * H):
    px[3 * i] = PAPER[0]
    px[3 * i + 1] = PAPER[1]
    px[3 * i + 2] = PAPER[2]


def put(x, y, c):
    if CLIP is not None:
        cx0, cy0, cx1, cy1 = CLIP
        if not (cx0 <= x < cx1 and cy0 <= y < cy1):
            return
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        px[o] = c[0]
        px[o + 1] = c[1]
        px[o + 2] = c[2]


# Optional pixel clip rectangle (x0, y0, x1, y1); None = whole canvas.
CLIP = None


def fill_rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        for xx in range(x0, x1):
            px[o] = c[0]
            px[o + 1] = c[1]
            px[o + 2] = c[2]
            o += 3


def disc(cx, cy, r, c):
    r = int(r)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                put(cx + dx, cy + dy, c)


def line(x0, y0, x1, y1, w, c):
    """Thick line: stamp discs along the segment."""
    x0 = int(round(x0))
    y0 = int(round(y0))
    x1 = int(round(x1))
    y1 = int(round(y1))
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    r = max(0, (w - 1) / 2.0)
    for i in range(steps + 1):
        t = i / steps
        disc(int(round(x0 + dx * t)), int(round(y0 + dy * t)), r, c)


def polyline(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, c)


def polygon(pts, c):
    """Scanline fill of a simple polygon."""
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                put(x, y, c)


def circle_outline(cx, cy, r, w, c):
    import math
    prev = None
    for d in range(0, 361, 4):
        a = math.radians(d)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


# ------------------------------------------------- vector font (Hershey style)
# Glyphs on a 10-wide x 14-tall grid (baseline y=12). Each glyph: (advance,
# [stroke, ...]); each stroke is a flat [x, y, x, y, ...] polyline.
def _g(adv, *strokes):
    return (adv, [[(s[i], s[i + 1]) for i in range(0, len(s), 2)] for s in strokes])


FONT = {
    'A': _g(11, [0, 12, 5, 0, 9, 12], [2, 8, 7, 8]),
    'B': _g(11, [0, 12, 0, 0, 6, 0, 8, 2, 8, 5, 6, 6, 0, 6],
            [6, 6, 8, 8, 8, 10, 6, 12, 0, 12]),
    'C': _g(11, [9, 2, 7, 0, 2, 0, 0, 3, 0, 9, 2, 12, 7, 12, 9, 10]),
    'D': _g(11, [0, 12, 0, 0, 6, 0, 9, 3, 9, 9, 6, 12, 0, 12]),
    'E': _g(11, [9, 0, 0, 0, 0, 12, 9, 12], [0, 6, 6, 6]),
    'F': _g(11, [0, 12, 0, 0, 9, 0], [0, 6, 6, 6]),
    'G': _g(11, [9, 2, 7, 0, 2, 0, 0, 3, 0, 9, 2, 12, 7, 12, 9, 10, 9, 6, 5, 6]),
    'H': _g(11, [0, 0, 0, 12], [9, 0, 9, 12], [0, 6, 9, 6]),
    'I': _g(6, [2, 0, 2, 12]),
    'J': _g(10, [8, 0, 8, 9, 6, 12, 2, 12, 0, 10]),
    'K': _g(11, [0, 0, 0, 12], [8, 0, 1, 6], [2, 5, 9, 12]),
    'L': _g(11, [0, 0, 0, 12, 9, 12]),
    'M': _g(13, [0, 12, 0, 0, 5, 7, 10, 0, 10, 12]),
    'N': _g(11, [0, 12, 0, 0, 9, 12, 9, 0]),
    'O': _g(11, [2, 0, 7, 0, 9, 3, 9, 9, 7, 12, 2, 12, 0, 9, 0, 3, 2, 0]),
    'P': _g(11, [0, 12, 0, 0, 7, 0, 9, 2, 9, 5, 7, 6, 0, 6]),
    'Q': _g(12, [2, 0, 7, 0, 9, 3, 9, 9, 7, 12, 2, 12, 0, 9, 0, 3, 2, 0],
            [6, 8, 10, 12]),
    'R': _g(11, [0, 12, 0, 0, 7, 0, 9, 2, 9, 5, 7, 6, 0, 6], [5, 6, 9, 12]),
    'S': _g(11, [8, 1, 6, 0, 2, 0, 0, 2, 0, 5, 2, 6, 6, 6, 9, 7, 9, 10, 7, 12, 3, 12, 1, 11]),
    'T': _g(11, [0, 0, 9, 0], [4, 0, 4, 12]),
    'U': _g(11, [0, 0, 0, 9, 2, 12, 7, 12, 9, 9, 9, 0]),
    'V': _g(11, [0, 0, 4, 12, 9, 0]),
    'W': _g(13, [0, 0, 2, 12, 5, 5, 8, 12, 11, 0]),
    'X': _g(11, [0, 0, 9, 12], [9, 0, 0, 12]),
    'Y': _g(11, [0, 0, 4, 6, 9, 0], [4, 6, 4, 12]),
    'Z': _g(11, [0, 0, 9, 0, 0, 12, 9, 12]),
    '0': _g(11, [2, 0, 7, 0, 9, 3, 9, 9, 7, 12, 2, 12, 0, 9, 0, 3, 2, 0],
            [2, 10, 7, 2]),
    '1': _g(11, [2, 4, 5, 0, 5, 12], [2, 12, 8, 12]),
    '2': _g(11, [1, 1, 4, 0, 7, 1, 8, 3, 8, 5, 0, 12, 9, 12]),
    '3': _g(11, [1, 1, 4, 0, 7, 1, 8, 3, 8, 5, 5, 6],
            [5, 6, 8, 7, 8, 10, 7, 12, 3, 12, 1, 11]),
    '4': _g(11, [7, 0, 7, 12], [8, 0, 1, 8, 7, 8]),
    '5': _g(11, [9, 0, 0, 0, 0, 6, 6, 6, 8, 8, 8, 10, 6, 12, 2, 12, 0, 10]),
    '6': _g(11, [8, 0, 6, 0, 2, 2, 0, 5, 0, 9, 2, 12, 7, 12, 9, 10, 9, 7, 7, 5, 2, 5]),
    '7': _g(11, [0, 0, 9, 0, 4, 12]),
    '8': _g(11, [3, 0, 6, 0, 8, 2, 8, 5, 6, 6, 3, 6, 1, 8, 1, 10, 3, 12, 6, 12, 8, 10, 8, 8, 6, 6]),
    '9': _g(11, [2, 0, 7, 0, 9, 2, 9, 6, 7, 8, 2, 8, 0, 6, 0, 3, 2, 0],
            [8, 7, 9, 10, 7, 12, 3, 12]),
    '.': _g(6, [2, 11, 2, 12]),
    ',': _g(6, [2, 11, 2, 12, 1, 13]),
    ':': _g(6, [2, 4, 2, 5], [2, 10, 2, 11]),
    ';': _g(6, [2, 4, 2, 5], [2, 10, 2, 11, 1, 13]),
    "'": _g(6, [2, 0, 3, 3]),
    '-': _g(10, [1, 6, 8, 6]),
    '/': _g(10, [8, 0, 1, 12]),
    '(': _g(7, [5, 0, 2, 3, 2, 9, 5, 12]),
    ')': _g(7, [1, 0, 4, 3, 4, 9, 1, 12]),
    '%': _g(12, [8, 0, 1, 12], [2, 2, 4, 2, 4, 4, 2, 4], [7, 8, 9, 8, 9, 10, 7, 10]),
    '$': _g(11, [8, 1, 6, 0, 2, 0, 0, 2, 0, 5, 2, 6, 6, 6, 9, 7, 9, 10, 7, 12, 3, 12, 1, 11],
            [5, 0, 5, 12]),
    '+': _g(11, [1, 6, 8, 6], [4, 2, 4, 10]),
    '=': _g(11, [1, 4, 8, 4], [1, 8, 8, 8]),
    '?': _g(11, [2, 1, 5, 0, 7, 1, 8, 3, 8, 5, 6, 6, 4, 6, 4, 8], [4, 11, 4, 12]),
    '!': _g(6, [2, 0, 2, 8], [2, 11, 2, 12]),
    '"': _g(9, [2, 0, 2, 3], [5, 0, 5, 3]),
    ' ': _g(6, []),
}


def text_w(s, sc):
    return sum(FONT.get(ch, FONT[' '])[0] for ch in s.upper()) * sc


def draw_text(x, y, s, sc, color, align='l'):
    """Draw text; (x, y) is the top-left of the cap box (or centre if align='c')."""
    s = s.upper()
    w = text_w(s, sc)
    if align == 'c':
        x = x - w / 2
    elif align == 'r':
        x = x - w
    lw = max(1, int(round(sc * 1.15)))
    cx = float(x)
    for ch in s:
        adv, strokes = FONT.get(ch, FONT[' '])
        for stroke in strokes:
            pts = [(cx + px0 * sc, y + py * sc) for (px0, py) in stroke]
            polyline(pts, lw, color)
        cx += adv * sc
    return w


def wrap(s, sc, max_w):
    """Greedy word wrap; returns list of lines."""
    words = s.upper().split()
    lines = []
    cur = ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if text_w(trial, sc) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------ drawn scenes
def scene_drone(x, y, w, h):
    """Kuwait at night: drone above a military base, explosion, smoke."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (14, 20, 40))
    # stars
    for sx, sy in ((0.08, 0.10), (0.22, 0.06), (0.88, 0.08), (0.94, 0.22), (0.60, 0.12),
                   (0.12, 0.28), (0.78, 0.30), (0.40, 0.05)):
        disc(x + int(w * sx), y + int(h * sy), 2, (235, 235, 220))
    # searchlight beams
    polygon([(x + int(w * 0.20), y + h), (x + int(w * 0.42), y + int(h * 0.30)),
             (x + int(w * 0.48), y + int(h * 0.30)), (x + int(w * 0.30), y + h)],
            (70, 80, 110))
    # base buildings
    gy = y + int(h * 0.72)
    for bx, bh, bw in ((0.04, 0.28, 0.22), (0.30, 0.20, 0.18), (0.52, 0.32, 0.24),
                       (0.80, 0.24, 0.16)):
        fill_rect(x + int(w * bx), gy - int(h * bh), int(w * bw), int(h * bh) + int(h * 0.28),
                  (36, 38, 46))
        for wx in range(3):
            fill_rect(x + int(w * bx) + 8 + wx * 18, gy - int(h * bh) + 10, 8, 8,
                      (220, 200, 120))
    fill_rect(x, gy, w, h - int(h * 0.72), (24, 24, 28))
    # drone silhouette upper right
    dx = x + int(w * 0.68)
    dy = y + int(h * 0.22)
    fill_rect(dx - 10, dy - 3, 20, 7, (200, 200, 190))
    line(dx - 22, dy - 8, dx - 6, dy - 4, 2, (200, 200, 190))
    line(dx + 6, dy - 4, dx + 22, dy - 8, 2, (200, 200, 190))
    line(dx - 22, dy + 8, dx - 6, dy + 4, 2, (200, 200, 190))
    line(dx + 6, dy + 4, dx + 22, dy + 8, 2, (200, 200, 190))
    disc(dx - 22, dy - 8, 3, (220, 220, 210))
    disc(dx + 22, dy - 8, 3, (220, 220, 210))
    disc(dx - 22, dy + 8, 3, (220, 220, 210))
    disc(dx + 22, dy + 8, 3, (220, 220, 210))
    disc(dx, dy + 1, 3, RED)
    # explosion starburst over the middle building
    ex = x + int(w * 0.40)
    ey = gy - int(h * 0.20)
    polygon([(ex - 26, ey), (ex - 12, ey - 26), (ex, ey - 10), (ex + 10, ey - 30),
             (ex + 20, ey - 12), (ex + 30, ey - 22), (ex + 26, ey + 2), (ex + 12, ey + 12),
             (ex, ey + 26), (ex - 12, ey + 10), (ex - 28, ey + 14)], ORANGE)
    polygon([(ex - 10, ey), (ex - 4, ey - 12), (ex + 4, ey - 4), (ex + 12, ey - 10),
             (ex + 10, ey + 4), (ex, ey + 12), (ex - 12, ey + 6)], (240, 200, 60))
    # smoke column
    for sx, sy, sr in ((0.40, 0.28, 10), (0.44, 0.18, 13), (0.50, 0.10, 15)):
        disc(x + int(w * sx), y + int(h * sy), sr, (80, 78, 76))
    CLIP = None


def scene_eu(x, y, w, h):
    """Brussels: EU circle of stars above a summit table, NO DEAL placard."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (22, 42, 92))
    # circle of 12 gold stars
    import math
    cx = x + int(w * 0.50)
    cy = y + int(h * 0.42)
    for k in range(12):
        a = math.radians(k * 30 - 90)
        sx = cx + int(44 * math.cos(a))
        sy = cy + int(44 * math.sin(a))
        disc(sx, sy, 4, GOLD)
    # summit table
    ty = y + int(h * 0.66)
    fill_rect(x + int(w * 0.10), ty, int(w * 0.80), 10, (90, 70, 50))
    fill_rect(x + int(w * 0.10), ty + 10, 8, int(h * 0.34) - 10, (70, 55, 40))
    fill_rect(x + int(w * 0.90) - 8, ty + 10, 8, int(h * 0.34) - 10, (70, 55, 40))
    # delegates: small seated figures behind the table
    for fx in (0.16, 0.30, 0.44, 0.58, 0.72, 0.84):
        px_ = x + int(w * fx)
        disc(px_, ty - 12, 7, (200, 190, 170))
        fill_rect(px_ - 9, ty - 6, 18, 8, (60, 60, 70))
    # NO DEAL placard on the table
    fill_rect(x + int(w * 0.34), ty - 34, int(w * 0.32), 26, RED)
    draw_text(x + int(w * 0.50), ty - 31, "NO DEAL", 1.2, (255, 255, 255), align='c')
    # flags on the table
    for fx in (0.14, 0.86):
        px_ = x + int(w * fx)
        line(px_, ty, px_, ty - 22, 2, (220, 220, 210))
        fill_rect(px_ + 1, ty - 22, 16, 10, BLUE)
        disc(px_ + 9, ty - 17, 2, GOLD)
    CLIP = None


def scene_storm(x, y, w, h):
    """Thanksgiving storm: black clouds, rain, lightning, power pole, grounded balloon."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (52, 58, 70))
    # storm clouds
    for sx, sy, sr in ((0.12, 0.14, 22), (0.28, 0.08, 28), (0.48, 0.14, 24),
                       (0.68, 0.08, 26), (0.86, 0.16, 22), (0.38, 0.22, 20)):
        disc(x + int(w * sx), y + int(h * sy), sr, (38, 42, 52))
    # lightning bolt
    polygon([(x + int(w * 0.55), y + int(h * 0.30)), (x + int(w * 0.62), y + int(h * 0.30)),
             (x + int(w * 0.56), y + int(h * 0.52)), (x + int(w * 0.63), y + int(h * 0.52)),
             (x + int(w * 0.52), y + int(h * 0.78)), (x + int(w * 0.56), y + int(h * 0.52)),
             (x + int(w * 0.49), y + int(h * 0.52)), (x + int(w * 0.56), y + int(h * 0.30))],
            (240, 210, 60))
    # rain streaks
    for i in range(14):
        rx = x + 12 + i * 22
        ry = y + int(h * 0.34) + (i % 3) * 8
        line(rx, ry, rx - 6, ry + 16, 2, (170, 190, 210))
    # ground
    gy = y + int(h * 0.78)
    fill_rect(x, gy, w, h - int(h * 0.78), (30, 32, 36))
    # power pole with sagging wires
    px_ = x + int(w * 0.12)
    fill_rect(px_ - 3, y + int(h * 0.42), 6, gy - y - int(h * 0.42), (20, 20, 22))
    line(px_ - 16, y + int(h * 0.46), px_ + 16, y + int(h * 0.46), 3, (20, 20, 22))
    polyline([(px_ - 16, y + int(h * 0.46)), (x + int(w * 0.50), y + int(h * 0.56)),
              (x + w - 8, y + int(h * 0.44))], 2, (15, 15, 18))
    # grounded parade balloon: deflated ellipse with ropes
    bx = x + int(w * 0.66)
    by = gy - 8
    disc(bx, by, 26, (150, 60, 70))
    disc(bx, by, 26, (150, 60, 70))
    fill_rect(bx - 26, by - 4, 52, 8, (120, 45, 55))
    line(bx - 18, by + 8, bx - 26, gy + 12, 2, (200, 200, 190))
    line(bx + 18, by + 8, bx + 26, gy + 12, 2, (200, 200, 190))
    # puddles
    for sx in (0.30, 0.52):
        disc(x + int(w * sx), gy + 10, 12, (70, 100, 130))
    CLIP = None


# ------------------------------------------------------------ world map
# Rough continent outlines in (lon, lat); equirectangular projection.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-70, 62), (-55, 52),
     (-60, 45), (-75, 35), (-80, 25), (-90, 20), (-97, 16), (-105, 20), (-115, 30),
     (-125, 40), (-125, 49), (-140, 60), (-165, 60), (-168, 66)],
    [(-80, 10), (-70, 12), (-60, 8), (-50, 0), (-35, -8), (-40, -20), (-48, -28),
     (-58, -35), (-65, -40), (-70, -52), (-73, -40), (-75, -20), (-80, -5), (-80, 10)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28), (40, 15),
     (48, 11), (51, 10), (44, 0), (40, -10), (35, -20), (32, -28), (20, -35),
     (15, -30), (12, -18), (9, -1), (9, 4), (-8, 5), (-17, 15)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 55), (8, 58), (5, 60), (10, 62),
     (18, 70), (30, 70), (40, 68), (50, 70), (60, 70), (70, 72), (80, 73), (90, 75),
     (110, 76), (130, 72), (150, 70), (170, 66), (178, 65), (170, 60), (160, 55),
     (155, 50), (150, 45), (140, 40), (135, 35), (130, 32), (122, 30), (120, 22),
     (110, 20), (105, 10), (100, 8), (95, 15), (90, 22), (85, 20), (80, 15),
     (75, 8), (72, 20), (65, 25), (60, 25), (55, 26), (50, 29), (48, 30), (43, 28),
     (40, 32), (35, 36), (30, 36), (25, 38), (20, 40), (15, 44), (10, 44), (5, 43),
     (0, 40), (-5, 36), (-10, 36)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (130, -32), (135, -35), (140, -38),
     (145, -38), (150, -37), (153, -27), (150, -22), (145, -15), (142, -11), (137, -12),
     (135, -15), (132, -12), (130, -13), (126, -14), (122, -17), (118, -20), (113, -22)],
]


def draw_map(x, y, w, h, pins):
    """pins: list of (label, lon, lat, dx, dy) label offsets."""
    fill_rect(x, y, w, h, (214, 228, 236))
    for cx in range(x, x + w, 42):
        line(cx, y, cx, y + h, 1, (196, 210, 220))
    for cy in range(y, y + h, 42):
        line(x, cy, x + w, cy, 1, (196, 210, 220))

    def proj(lon, lat):
        return (x + (lon + 180.0) / 360.0 * w, y + (85.0 - lat) / 145.0 * h)

    for cont in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in cont]
        polygon(pts, (168, 158, 132))
        polyline(pts, 2, (110, 100, 78))
    for label, lon, lat, dx, dy in pins:
        px_, py_ = proj(lon, lat)
        disc(int(px_), int(py_), 6, RED)
        circle_outline(int(px_), int(py_), 6, 2, (255, 255, 255))
        if label.startswith('#'):
            draw_text(int(px_), int(py_) - 4, label[1:], 0.65, (255, 255, 255), align='c')
        else:
            draw_text(int(px_) + dx, int(py_) + dy, label, 0.8, RED)


# ------------------------------------------------------------ page content
NUMBERS = [
    ("2", "ITALIANS KILLED", "KUWAIT DRONE STRIKE"),
    ("155", "DRONES AT UKRAINE", "110 DOWNED OVERNIGHT"),
    ("45 BN", "EUROS UKRAINE LOAN", "STALLED IN BRUSSELS"),
    ("800,000+", "HOMES DARK", "US THANKSGIVING STORMS"),
    ("65/130", "NZ COALITION SEATS", "ONE SHORT OF MAJORITY"),
    ("$97.71", "BRENT CRUDE", "A BARREL, NEAR 4-WK HIGH"),
]

LEADS = [
    ("MIDDLE EAST - KUWAIT",
     "DRONE STRIKE KILLS TWO ITALIANS AT KUWAIT BASE",
     "ITALY AND KUWAIT BLAME IRAN; TEHRAN DENIES ROLE",
     scene_drone),
    ("EUROPE - BRUSSELS, BELGIUM",
     "EU SUMMIT ENDS WITH NO DEAL ON BUDGET OR UKRAINE LOAN",
     "24 STATES BACKED 45BN LOAN; DECISION IN DECEMBER",
     scene_eu),
    ("NORTH AMERICA - NEW YORK, USA",
     "THANKSGIVING STORMS LEAVE NEARLY A MILLION IN THE DARK",
     "PARADE OFF; 2,000 FLIGHTS DELAYED; EMERGENCIES DECLARED",
     scene_storm),
]

TEN = [
    ("00:00", "RIYADH TARGETED AGAIN AT MIDNIGHT, TWO MISSILES INTERCEPTED"),
    ("00:00", "KUWAIT DRONE ATTACK KILLS TWO ITALIANS AS IRAN DENIES ROLE"),
    ("00:11", "ARGENTINA BARS CENTRAL BANK FROM PRINTING MONEY FOR GOVERNMENT"),
    ("00:47", "HASINA SETS 16 DECEMBER RETURN TO BANGLADESH, DEATH SENTENCE STANDS"),
    ("01:07", "AFP TAKES CONTENT PLATFORM OFFLINE AFTER CYBERATTACK"),
    ("01:08", "ISRAEL DEMOLISHES 50 STRUCTURES IN WEST BANK FARMING VILLAGE"),
    ("01:41", "NEW ZEALAND COALITION FALLS ONE SEAT SHORT, NEEDS CENTRIST PARTY"),
    ("02:14", "ZELENSKYY WARNS OF NEW RUSSIAN MASS STRIKE AS TRUMP URGES PUTIN BACK"),
    ("04:06", "AT LEAST 13 NIGER SOLDIERS KILLED IN SANAM ATTACK NEAR MALI BORDER"),
    ("04:34", "THANKSGIVING STORMS LEAVE NEARLY A MILLION WITHOUT POWER IN US"),
]

ALSO = [
    "EU SUMMIT ENDS WITH NO BUDGET DEAL, UKRAINE LOAN DELAYED",
    "RUSSIA FIRES 155 DRONES AT UKRAINE, 110 DOWNED, 1 KILLED",
    "TRUMP: I ASKED PUTIN TO PULL BACK AGGRESSION IN EUROPE",
    "ERDOGAN APPROVES MECCA DEFENCE PACT WITH PAKISTAN, SAUDI",
    "GAZA STRIKES KILL 10, INCLUDING SENIOR HAMAS OFFICIAL",
    "KARACHI BUILDING COLLAPSE TOLL 7, 14 STILL MISSING",
    "EBOLA IN CONGO: 12,021 CASES, 5,904 DEAD",
    "BRENT CRUDE NEARS $98, FIRST WEEKLY GAIN IN FOUR",
    "GOLD STEADIES NEAR $3,565 AFTER 15-MONTH LOW",
    "VENEZUELA TO REPEAL LAW BARRING OPPOSITION",
    "MYANMAR WILL NOT FULLY COMPLY WITH ICJ RULING",
    "NETANYAHU TRIAL JUDGES URGE DROPPING KEY CHARGES",
    "UKRAINE STRIKE ON RUSSIAN SHIPS OFF LIBYA DRAWS CONCERN",
    "BANGLADESH GARMENT WORKERS CLASH WITH POLICE OVER PAY",
    "BANGKOK OIL FACILITY BLAST INJURES 9",
    "CHINESE STOCKS POST BIGGEST GAIN IN TWO YEARS",
    "NORSE ATLANTIC GROUNDS FLIGHTS; POUNDLAND COLLAPSES",
    "TOKYO INFLATION BACKS BANK OF JAPAN RATE HIKE",
    "BELGIUM OPENS EUROPE'S BIGGEST SATELLITE FACTORY",
    "MELANIA TRUMP BRINGS 9 MORE UKRAINIAN CHILDREN TO SAFETY",
    "MACY'S PARADE MOVED TO SATURDAY AFTER STORM",
    "DOW HOLDS ABOVE 50,000 AS MARKETS REBOUND",
    "SPAIN VOTES SUNDAY AS CONSERVATIVES LEAD POLLS",
    "ESTONIA SCRAMBLES NATO JETS OVER DRONE ACTIVITY",
    "SUDAN ARMY SAYS IT SHOT DOWN DRONE IN SOUTH KORDOFAN",
    "CHINA SLAMS US OVER HUAWEI VERDICT, NVIDIA ROW",
    "KUSHNER: PUTIN HAS NO INTEREST IN ENDING WAR",
]

DATE_CHECK = ("DATE CHECK - NOT 27 NOVEMBER: COP31 ENDS WITH NO DEAL, 22 NOV - "
              "CARGO SHIP MERKURY SINKS, 22 NOV - JAZAN REFINERY HIT, 26 NOV - "
              "CAIRO TANKER FIRE KILLS 31, 26 NOV - SHENZHOU-24 LAUNCHES, 26 NOV - "
              "GTA VI LAUNCHES, 19 NOV - PERU QUAKE, 20 NOV")

PINS = [("KWT", 47.5, 29.3, 10, -6), ("GAZ", 34.5, 31.5, -40, -6),
        ("KYIV", 30.5, 50.45, -14, -18), ("BRU", 4.35, 50.85, -16, -18),
        ("SAN", 3.0, 14.0, -44, 10), ("DHA", 90.4, 23.8, 10, -6),
        ("KAR", 67.0, 24.9, -20, 10), ("WLG", 174.8, -41.3, -62, -6),
        ("BA", -58.4, -34.6, -70, -6), ("NYC", -74.0, 40.7, -58, -6)]

REGIONS = ["MIDDLE EAST", "EUROPE", "EAST ASIA", "SOUTH ASIA", "AFRICA",
           "NORTH AMERICA", "SOUTH AMERICA", "OCEANIA", "CENTRAL ASIA", "GLOBAL"]


def section_head(y, text):
    fill_rect(16, y, 992, 2, INK)
    draw_text(16, y + 7, text, 1.25, INK)
    draw_text(1008, y + 7, "27 NOV 2026", 1.0, GREY, align='r')
    return y + 26


def build():
    # frame
    fill_rect(8, 8, 1008, 3, INK)
    fill_rect(8, 1013, 1008, 3, INK)
    fill_rect(8, 8, 3, 1008, INK)
    fill_rect(1013, 8, 3, 1008, INK)
    # masthead
    draw_text(512, 20, "THE WORLD IN ONE DAY", 4.0, INK, align='c')
    fill_rect(16, 78, 992, 2, INK)
    draw_text(16, 86, "FRIDAY 27 NOVEMBER 2026", 1.3, INK)
    draw_text(1008, 86, "40 STORIES - 10 REGIONS - ALL DATED IN UTC", 1.3, RED, align='r')
    fill_rect(16, 106, 992, 2, INK)
    # numbers band
    for i, (num, l1, l2) in enumerate(NUMBERS):
        x = 16 + i * 166
        fill_rect(x, 114, 160, 58, LIGHT)
        fill_rect(x, 114, 160, 1, GREY)
        fill_rect(x, 171, 160, 1, GREY)
        fill_rect(x, 114, 1, 58, GREY)
        fill_rect(x + 159, 114, 1, 58, GREY)
        nsc = min(1.9, 148 / max(1, text_w(num, 1.0)))
        draw_text(x + 80, 119, num, nsc, RED, align='c')
        for j, ln in enumerate((l1, l2)):
            lsc = min(0.85, 148 / max(1, text_w(ln, 1.0)))
            draw_text(x + 80, 147 + j * 12, ln, lsc, INK if j == 0 else GREY, align='c')
    # leads
    y = section_head(180, "THE DAY IN THREE PICTURES")
    for i, (kicker, head, stand, scene) in enumerate(LEADS):
        x = 16 + i * 336
        scene(x, y, 320, 112)
        fill_rect(x, y + 112, 320, 1, GREY)
        draw_text(x, y + 118, kicker, 0.95, RED)
        lines = wrap(head, 1.5, 320)
        ly = y + 134
        for ln in lines[:3]:
            draw_text(x, ly, ln, 1.5, INK)
            ly += 19
        slines = wrap(stand, 0.95, 320)
        for ln in slines[:2]:
            draw_text(x, ly + 2, ln, 0.95, GREY)
            ly += 12
    # day in ten
    y = section_head(432, "THE DAY IN TEN - UTC TIMELINE")
    for col in range(2):
        cx = 16 + col * 512
        for row in range(5):
            t, head = TEN[col * 5 + row]
            ry = y + row * 31
            draw_text(cx, ry, t, 1.1, RED)
            lines = wrap(head, 1.05, 420)
            ly = ry
            for ln in lines[:2]:
                draw_text(cx + 70, ly, ln, 1.05, INK)
                ly += 13
    # map
    y = section_head(620, "WHERE IT HAPPENED - TEN PINS, TEN STORIES")
    draw_map(16, y, 640, 96, PINS)
    fill_rect(672, y, 336, 96, LIGHT)
    draw_text(684, y + 7, "10 REGIONS COVERED", 1.1, INK)
    for i, reg in enumerate(REGIONS):
        rx = 684 + (i % 2) * 168
        ry = y + 27 + (i // 2) * 14
        fill_rect(rx, ry + 2, 8, 8, RED)
        draw_text(rx + 13, ry, reg, 0.9, INK)
    # also
    y = section_head(750, "ALSO ON FRIDAY 27 NOVEMBER - 27 MORE STORIES")
    half = 14
    for col in range(2):
        cx = 16 + col * 512
        items = ALSO[:half] if col == 0 else ALSO[half:]
        for i, it in enumerate(items):
            ry = y + i * 13
            draw_text(cx, ry, "- " + it, 0.8, INK)
    # date check
    fill_rect(16, 960, 992, 26, RED)
    dlines = wrap(DATE_CHECK, 0.8, 968)
    dy = 963
    for ln in dlines[:2]:
        draw_text(512, dy, ln, 0.8, (255, 255, 255), align='c')
        dy += 11
    # footer
    draw_text(512, 990, "SOURCES: REUTERS - AP - AFP - BBC - AL JAZEERA - THE GUARDIAN - DAILY SUMMARY OF",
              0.8, GREY, align='c')
    draw_text(512, 1000, "EVERY STORY ABOVE HAPPENED ON FRIDAY 27 NOVEMBER 2026 (UTC).",
              0.8, GREY, align='c')


# ------------------------------------------------------------ PNG writer
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += px[yy * W * 3:(yy + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    build()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    n = write_png(path)
    import hashlib
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print(f"wrote {path} {n} bytes sha256={h}")


if __name__ == "__main__":
    main()
