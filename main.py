#!/usr/bin/env python3
"""news-image-20261127 v2: front page summing up Friday 27 November 2026.

Stdlib-only Python. Draws a 1024x1024 PNG front page with a single-stroke
vector font (every letter is drawn from line segments, never from a bitmap
or a system font). Thirteen featured stories, each with its own drawn scene
and a REPORTED / CLAIM / ONGOING badge; a numbers band; a UTC strip; 25
more stories; a world map whose pins are numbered to match the featured
stories; a DATE CHECK strip for stories that are NOT from 27 November.

Facts were checked against the day's wires on 28 Nov 2026 (Reuters/AP
coverage as carried that day): Brent about $97.71, Dow 50,774.94, DRC Ebola
12,021 cases / 5,904 deaths, NZ coalition 65 of 130 seats, Argentina's
Congress voting 141-0 to bar money printing, Hasina's return date announced
24 Nov (so it sits in DATE CHECK, not in the day's stories).

Deterministic: no network, no clock, no randomness. Running it twice writes
identical bytes. Writes only to MAKEFUN_OUTPUT_DIR (default /output).

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   ->  out/entry.png
"""
import hashlib
import math
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 232)
INK = (18, 18, 20)
RED = (178, 34, 28)
NAVY = (24, 42, 78)
BLUE = (24, 62, 110)
GREY = (105, 105, 100)
LIGHT = (232, 226, 210)
DARK = (40, 40, 44)
GOLD = (176, 132, 30)
ORANGE = (224, 110, 30)
GREEN = (34, 120, 60)
AMBER = (176, 120, 20)
SKY = (58, 88, 130)
SKY_L = (150, 190, 220)
SAND = (222, 200, 150)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)
for _i in range(W * H):
    px[3 * _i] = PAPER[0]
    px[3 * _i + 1] = PAPER[1]
    px[3 * _i + 2] = PAPER[2]

CLIP = None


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
    prev = None
    for d in range(0, 361, 4):
        a = math.radians(d)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def frame_rect(x, y, w, h, c, t=1):
    fill_rect(x, y, w, t, c)
    fill_rect(x, y + h - t, w, t, c)
    fill_rect(x, y, t, h, c)
    fill_rect(x + w - t, y, t, h, c)


# ------------------------------------------------- vector font (own design)
# Glyphs on a 10-wide x 14-tall grid (baseline y=12). Each glyph: (advance,
# [stroke, ...]); each stroke is a flat [x, y, x, y, ...] polyline.
def _g(adv, *strokes):
    return (adv, [[(s[i], s[i + 1]) for i in range(0, len(s), 2)] for s in strokes])


FONT = {
    'A': _g(11, [0, 12, 5, 0, 10, 12], [2, 8, 8, 8]),
    'B': _g(11, [0, 12, 0, 0, 6, 0, 8, 2, 8, 4, 6, 6, 0, 6],
            [6, 6, 8, 8, 8, 10, 6, 12, 0, 12]),
    'C': _g(11, [9, 2, 7, 0, 2, 0, 0, 3, 0, 9, 2, 12, 7, 12, 9, 10]),
    'D': _g(11, [0, 12, 0, 0, 6, 0, 9, 3, 9, 9, 6, 12, 0, 12]),
    'E': _g(11, [9, 0, 0, 0, 0, 12, 9, 12], [0, 6, 6, 6]),
    'F': _g(11, [0, 12, 0, 0, 9, 0], [0, 6, 6, 6]),
    'G': _g(11, [9, 2, 7, 0, 2, 0, 0, 3, 0, 9, 2, 12, 7, 12, 9, 10, 9, 6, 5, 6]),
    'H': _g(11, [0, 0, 0, 12], [10, 0, 10, 12], [0, 6, 10, 6]),
    'I': _g(6, [3, 0, 3, 12]),
    'J': _g(10, [8, 0, 8, 9, 6, 12, 2, 12, 0, 10]),
    'K': _g(11, [0, 0, 0, 12], [9, 0, 1, 6], [2, 5, 9, 12]),
    'L': _g(11, [0, 0, 0, 12, 9, 12]),
    'M': _g(13, [0, 12, 0, 0, 6, 7, 11, 0, 11, 12]),
    'N': _g(11, [0, 12, 0, 0, 10, 12, 10, 0]),
    'O': _g(11, [2, 0, 8, 0, 10, 3, 10, 9, 8, 12, 2, 12, 0, 9, 0, 3, 2, 0]),
    'P': _g(11, [0, 12, 0, 0, 7, 0, 9, 2, 9, 5, 7, 6, 0, 6]),
    'Q': _g(12, [2, 0, 8, 0, 10, 3, 10, 9, 8, 12, 2, 12, 0, 9, 0, 3, 2, 0],
            [6, 8, 11, 12]),
    'R': _g(11, [0, 12, 0, 0, 7, 0, 9, 2, 9, 5, 7, 6, 0, 6], [5, 6, 10, 12]),
    'S': _g(11, [8, 1, 6, 0, 2, 0, 0, 2, 0, 5, 2, 6, 6, 6, 9, 7, 9, 10,
            7, 12, 3, 12, 1, 11]),
    'T': _g(11, [0, 0, 10, 0], [5, 0, 5, 12]),
    'U': _g(11, [0, 0, 0, 9, 2, 12, 8, 12, 10, 9, 10, 0]),
    'V': _g(11, [0, 0, 5, 12, 10, 0]),
    'W': _g(13, [0, 0, 2, 12, 6, 5, 9, 12, 12, 0]),
    'X': _g(11, [0, 0, 10, 12], [10, 0, 0, 12]),
    'Y': _g(11, [0, 0, 5, 6, 10, 0], [5, 6, 5, 12]),
    'Z': _g(11, [0, 0, 10, 0, 0, 12, 10, 12]),
    '0': _g(11, [2, 0, 8, 0, 10, 3, 10, 9, 8, 12, 2, 12, 0, 9, 0, 3, 2, 0],
            [3, 10, 7, 2]),
    '1': _g(11, [2, 4, 5, 0, 5, 12], [2, 12, 8, 12]),
    '2': _g(11, [1, 1, 4, 0, 7, 1, 8, 3, 8, 5, 0, 12, 9, 12]),
    '3': _g(11, [1, 1, 4, 0, 7, 1, 8, 3, 8, 5, 5, 6],
            [5, 6, 8, 7, 8, 10, 7, 12, 3, 12, 1, 11]),
    '4': _g(11, [7, 0, 7, 12], [8, 0, 1, 8, 7, 8]),
    '5': _g(11, [9, 0, 0, 0, 0, 6, 6, 6, 8, 8, 8, 10, 6, 12, 2, 12, 0, 10]),
    '6': _g(11, [8, 0, 6, 0, 2, 2, 0, 5, 0, 9, 2, 12, 7, 12, 9, 10, 9, 7,
            7, 5, 2, 5]),
    '7': _g(11, [0, 0, 9, 0, 4, 12]),
    '8': _g(11, [3, 0, 6, 0, 8, 2, 8, 5, 6, 6, 3, 6, 1, 8, 1, 10, 3, 12,
            6, 12, 8, 10, 8, 8, 6, 6]),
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
    '%': _g(12, [8, 0, 1, 12], [2, 2, 4, 2, 4, 4, 2, 4],
            [7, 8, 9, 8, 9, 10, 7, 10]),
    '$': _g(11, [8, 1, 6, 0, 2, 0, 0, 2, 0, 5, 2, 6, 6, 6, 9, 7, 9, 10,
            7, 12, 3, 12, 1, 11], [5, 0, 5, 12]),
    '+': _g(11, [1, 6, 8, 6], [4, 2, 4, 10]),
    '=': _g(11, [1, 4, 8, 4], [1, 8, 8, 8]),
    '?': _g(11, [2, 1, 5, 0, 7, 1, 8, 3, 8, 5, 6, 6, 4, 6, 4, 8],
            [4, 11, 4, 12]),
    '!': _g(6, [2, 0, 2, 8], [2, 11, 2, 12]),
    '"': _g(9, [2, 0, 2, 3], [5, 0, 5, 3]),
    '&': _g(12, [9, 1, 7, 0, 3, 0, 1, 2, 1, 5, 3, 7, 6, 7, 9, 5, 9, 2],
            [3, 7, 8, 12]),
    '·': _g(6, [2, 5, 3, 5]),
    ' ': _g(6, []),
}


def text_w(s, sc):
    return sum(FONT.get(ch, FONT[' '])[0] for ch in s.upper()) * sc


def draw_text(x, y, s, sc, color, align='l'):
    """Draw text; y is the top of the cap height (glyph grid y=0)."""
    s = s.upper()
    wdt = max(1, int(round(sc))) if sc >= 1 else 1
    if align == 'c':
        x = x - text_w(s, sc) / 2
    elif align == 'r':
        x = x - text_w(s, sc)
    cx = x
    for ch in s:
        adv, strokes = FONT.get(ch, FONT[' '])
        for stroke in strokes:
            pts = [(cx + px_ * sc, y + py_ * sc) for px_, py_ in stroke]
            polyline(pts, wdt, color)
        cx += adv * sc


def wrap(text, sc, maxw):
    """Word-wrap to lines that fit maxw at scale sc."""
    words = text.split()
    lines = []
    cur = ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, sc) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------ drawn scenes
# Each scene draws inside (x, y, w, h). Callers set CLIP to that box.
def scene_drone(x, y, w, h):
    """Night air-defence base: buildings, blast, drone overhead."""
    fill_rect(x, y, w, h, (16, 24, 48))
    for sx, sy in [(0.12, 0.15), (0.3, 0.08), (0.55, 0.2), (0.8, 0.1), (0.92, 0.25)]:
        disc(int(x + sx * w), int(y + sy * h), 2, WHITE)
    # buildings
    fill_rect(x + int(0.04 * w), y + int(0.52 * h), int(0.24 * w), int(0.48 * h), (30, 32, 40))
    fill_rect(x + int(0.68 * w), y + int(0.45 * h), int(0.28 * w), int(0.55 * h), (30, 32, 40))
    for bx in (0.09, 0.17, 0.74, 0.83, 0.91):
        for by in (0.58, 0.68, 0.78):
            fill_rect(x + int(bx * w), y + int(by * h), 6, 6, (240, 200, 80))
    # blast: wide orange flame with a yellow core
    bx, by = x + int(0.46 * w), y + int(0.62 * h)
    polygon([(bx - 30, by + 26), (bx - 16, by - 4), (bx - 4, by - 28), (bx + 8, by - 10),
             (bx + 22, by - 2), (bx + 32, by + 26)], ORANGE)
    polygon([(bx - 14, by + 26), (bx - 4, by + 2), (bx + 4, by - 14), (bx + 12, by + 2),
             (bx + 16, by + 26)], (250, 210, 60))
    # drone top right
    dx, dy = x + int(0.78 * w), y + int(0.16 * h)
    line(dx - 16, dy, dx + 16, dy, 2, (200, 200, 200))
    line(dx - 12, dy - 8, dx + 12, dy - 8, 2, (200, 200, 200))
    disc(dx, dy, 5, (220, 220, 220))
    disc(dx - 14, dy - 8, 3, RED)
    disc(dx + 14, dy - 8, 3, RED)


def scene_storm(x, y, w, h):
    """Thanksgiving storm: black clouds, lightning, power pole, dark houses."""
    fill_rect(x, y, w, h, (52, 66, 92))
    for cx, cy, r in [(0.2, 0.12, 26), (0.42, 0.06, 32), (0.66, 0.13, 28), (0.88, 0.08, 24)]:
        disc(int(x + cx * w), int(y + cy * h), r, (28, 30, 38))
    # lightning
    lx = x + int(0.58 * w)
    polygon([(lx, y + int(0.2 * h)), (lx + 16, y + int(0.2 * h)), (lx + 2, y + int(0.52 * h)),
             (lx + 14, y + int(0.52 * h)), (lx - 6, y + int(0.88 * h)), (lx + 2, y + int(0.55 * h)),
             (lx - 8, y + int(0.55 * h))], (250, 220, 60))
    # power pole + sagging wire
    px0 = x + int(0.16 * w)
    line(px0, y + int(0.35 * h), px0, y + h, 4, (20, 20, 24))
    line(px0 - 22, y + int(0.4 * h), px0 + 22, y + int(0.4 * h), 3, (20, 20, 24))
    line(px0 + 22, y + int(0.4 * h), x + int(0.62 * w), y + int(0.55 * h), 2, (20, 20, 24))
    # dark houses, no lights
    for hx in (0.34, 0.62, 0.82):
        fill_rect(x + int(hx * w), y + int(0.78 * h), int(0.14 * w), int(0.22 * h), (24, 26, 34))
        polygon([(x + int(hx * w) - 3, y + int(0.78 * h)),
                 (x + int(hx * w) + int(0.07 * w), y + int(0.68 * h)),
                 (x + int(hx * w) + int(0.14 * w) + 3, y + int(0.78 * h))], (18, 20, 28))
    # rain slashes
    for rx in (0.06, 0.3, 0.5, 0.72, 0.94):
        line(x + int(rx * w), y + int(0.3 * h), x + int(rx * w) - 6, y + int(0.48 * h), 1,
             (180, 200, 220))


def scene_gaza(x, y, w, h):
    """City skyline under strikes: grey towers, smoke, fire glow."""
    fill_rect(x, y, w, h, (226, 196, 140))
    disc(x + int(0.82 * w), y + int(0.18 * h), 16, (240, 220, 160))
    towers = [(0.02, 0.42, 0.16, 0.58), (0.2, 0.3, 0.14, 0.7), (0.36, 0.48, 0.18, 0.52),
              (0.56, 0.34, 0.14, 0.66), (0.72, 0.46, 0.12, 0.54), (0.86, 0.38, 0.12, 0.62)]
    for tx, ty, tw, th in towers:
        fill_rect(x + int(tx * w), y + int(ty * h), int(tw * w), int(th * h), (96, 92, 88))
    # smoke: small staggered puffs, not balloons
    for sx, sy, r in [(0.3, 0.24, 9), (0.35, 0.14, 12), (0.38, 0.05, 8),
                      (0.62, 0.28, 8), (0.66, 0.17, 10), (0.68, 0.08, 7)]:
        disc(int(x + sx * w), int(y + sy * h), r, (120, 116, 110))
    # fire glow at the base of one tower
    fx = x + int(0.44 * w)
    fy = y + int(0.92 * h)
    polygon([(fx - 18, fy), (fx - 6, fy - 22), (fx + 2, fy - 34), (fx + 10, fy - 16),
             (fx + 20, fy)], ORANGE)
    polygon([(fx - 8, fy), (fx - 2, fy - 14), (fx + 4, fy - 20), (fx + 8, fy - 6),
             (fx + 10, fy)], (250, 210, 60))


def scene_eu(x, y, w, h):
    """EU summit table: star circle, heads, red NO DEAL placard."""
    fill_rect(x, y, w, h, NAVY)
    cx, cy = x + w // 2, y + int(0.2 * h) + 8
    rx = min(44, int(0.15 * w))
    ry = min(20, int(0.16 * h))
    for k in range(12):
        a = math.radians(k * 30)
        disc(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), 4, GOLD)
    # table
    fill_rect(x + int(0.06 * w), y + int(0.58 * h), int(0.88 * w), 10, (120, 84, 48))
    fill_rect(x + int(0.1 * w), y + int(0.58 * h) + 10, 8, int(0.3 * h), (90, 62, 34))
    fill_rect(x + int(0.86 * w), y + int(0.58 * h) + 10, 8, int(0.3 * h), (90, 62, 34))
    # heads behind the table
    for hx, skin in [(0.14, (232, 190, 150)), (0.32, (210, 170, 140)), (0.5, (232, 190, 150)),
                     (0.68, (190, 150, 120)), (0.86, (232, 190, 150))]:
        disc(int(x + hx * w), y + int(0.5 * h), 9, skin)
    # NO DEAL placard
    pw, ph = int(0.44 * w), 26
    fill_rect(x + (w - pw) // 2, y + int(0.62 * h), pw, ph, RED)
    psc = min(1.15, (pw - 10) / max(1, text_w("NO DEAL", 1.0)))
    draw_text(x + w // 2, y + int(0.62 * h) + 5, "NO DEAL", psc, WHITE, align='c')


def scene_nz(x, y, w, h):
    """Parliament seat chart: a semicircle of dots, one seat short."""
    fill_rect(x, y, w, h, (238, 234, 222))
    cx, cy = x + w // 2, y + int(0.78 * h)
    n = 0
    for ring, rr, cnt in [(0, 62, 16), (1, 46, 12), (2, 30, 8)]:
        for k in range(cnt):
            a = math.pi * (k + 0.5) / cnt
            px_ = cx + int(rr * math.cos(a))
            py_ = cy - int(rr * 0.72 * math.sin(a))
            col = RED if n < 18 else BLUE
            disc(px_, py_, 6, col)
            n += 1
    # the missing seat: an empty ring where the 66th would sit
    circle_outline(int(cx + 62 * math.cos(math.pi * 0.5)),
                   int(cy - int(62 * 0.72 * math.sin(math.pi * 0.5))), 7, 2, RED)
    draw_text(x + w // 2, y + h - 16, "65 OF 130", 0.9, INK, align='c')


def scene_markets(x, y, w, h):
    """Wall Street: skyline and a rising green chart line."""
    fill_rect(x, y, w, h, (222, 232, 240))
    for bx, bw, bh in [(0.04, 0.12, 0.5), (0.2, 0.1, 0.66), (0.34, 0.14, 0.42),
                       (0.52, 0.1, 0.58), (0.66, 0.12, 0.46), (0.82, 0.12, 0.62)]:
        fill_rect(x + int(bx * w), y + int((1 - bh) * h), int(bw * w), int(bh * h), (40, 62, 100))
    pts = [(x + int(0.06 * w), y + int(0.72 * h)), (x + int(0.24 * w), y + int(0.66 * h)),
           (x + int(0.4 * w), y + int(0.7 * h)), (x + int(0.58 * w), y + int(0.5 * h)),
           (x + int(0.74 * w), y + int(0.54 * h)), (x + int(0.94 * w), y + int(0.28 * h))]
    polyline(pts, 4, GREEN)
    ex, ey = pts[-1]
    polygon([(ex - 2, ey - 12), (ex + 14, ey - 2), (ex - 2, ey + 6)], GREEN)


def scene_riyadh(x, y, w, h):
    """Night interception over Riyadh: skyline, missile trails, burst."""
    fill_rect(x, y, w, h, (14, 20, 44))
    for sx, sy in [(0.1, 0.12), (0.35, 0.07), (0.6, 0.16), (0.85, 0.09), (0.93, 0.3)]:
        disc(int(x + sx * w), int(y + sy * h), 2, WHITE)
    # skyline
    for bx, bw, bh in [(0.02, 0.16, 0.34), (0.22, 0.1, 0.46), (0.36, 0.14, 0.3),
                       (0.54, 0.12, 0.42), (0.7, 0.14, 0.32), (0.86, 0.12, 0.4)]:
        fill_rect(x + int(bx * w), y + int((1 - bh) * h), int(bw * w), int(bh * h), (26, 30, 46))
    for wx in (0.06, 0.12, 0.25, 0.4, 0.58, 0.74, 0.9):
        fill_rect(x + int(wx * w), y + int(0.76 * h), 5, 5, (240, 200, 80))
    # two missile trails crossing, meeting in a burst
    line(x + int(0.08 * w), y + int(0.1 * h), x + int(0.48 * w), y + int(0.42 * h), 2, WHITE)
    line(x + int(0.94 * w), y + int(0.08 * h), x + int(0.52 * w), y + int(0.42 * h), 2, WHITE)
    bx, by = x + int(0.5 * w), y + int(0.42 * h)
    for dx, dy in [(0, -16), (12, -10), (16, 0), (10, 12), (0, 16), (-12, 10), (-16, 0), (-10, -12)]:
        line(bx, by, bx + dx, by + dy, 2, (250, 210, 60))
    disc(bx, by, 6, (250, 220, 90))


def scene_kyiv(x, y, w, h):
    """Drones over Kyiv: dark sky, drone silhouettes, interception bursts."""
    fill_rect(x, y, w, h, (30, 40, 62))
    # city outline
    for bx, bw, bh in [(0.02, 0.14, 0.36), (0.2, 0.12, 0.5), (0.36, 0.1, 0.4),
                       (0.5, 0.16, 0.56), (0.7, 0.12, 0.44), (0.86, 0.12, 0.5)]:
        fill_rect(x + int(bx * w), y + int((1 - bh) * h), int(bw * w), int(bh * h), (18, 24, 40))
    # drones: small X shapes
    for dx, dy in [(0.2, 0.2), (0.5, 0.12), (0.78, 0.24)]:
        px_, py_ = x + int(dx * w), y + int(dy * h)
        line(px_ - 7, py_ - 5, px_ + 7, py_ + 5, 2, (200, 200, 200))
        line(px_ + 7, py_ - 5, px_ - 7, py_ + 5, 2, (200, 200, 200))
    # interception bursts
    for bx, by in [(0.34, 0.34), (0.64, 0.4)]:
        px_, py_ = x + int(bx * w), y + int(by * h)
        disc(px_, py_, 10, (250, 200, 60))
        disc(px_, py_, 5, (255, 240, 160))
    ksc = min(0.8, (w - 12) / max(1, text_w("155 DRONES - 110 DOWNED", 1.0)))
    draw_text(x + w // 2, y + 6, "155 DRONES - 110 DOWNED", ksc, (250, 220, 90), align='c')


def scene_westbank(x, y, w, h):
    """Demolition: bulldozer in front of a half-standing wall."""
    fill_rect(x, y, w, h, (228, 210, 170))
    # standing wall, half torn
    fill_rect(x + int(0.58 * w), y + int(0.3 * h), int(0.36 * w), int(0.5 * h), (150, 140, 120))
    polygon([(x + int(0.58 * w), y + int(0.3 * h)), (x + int(0.72 * w), y + int(0.18 * h)),
             (x + int(0.86 * w), y + int(0.3 * h))], (150, 140, 120))
    # rubble
    for rx, ry, rr in [(0.62, 0.82, 8), (0.7, 0.86, 6), (0.78, 0.82, 9), (0.86, 0.87, 6)]:
        disc(int(x + rx * w), int(y + ry * h), rr, (120, 110, 95))
    # bulldozer
    fill_rect(x + int(0.08 * w), y + int(0.62 * h), int(0.3 * w), int(0.18 * h), (220, 160, 40))
    fill_rect(x + int(0.14 * w), y + int(0.46 * h), int(0.16 * w), int(0.16 * h), (200, 140, 30))
    disc(x + int(0.14 * w), y + int(0.86 * h), 8, (40, 40, 40))
    disc(x + int(0.3 * w), y + int(0.86 * h), 8, (40, 40, 40))
    # blade
    line(x + int(0.4 * w), y + int(0.6 * h), x + int(0.4 * w), y + int(0.9 * h), 5, (180, 180, 180))


def scene_sanam(x, y, w, h):
    """Sahel attack: desert dunes, sun, lone acacia."""
    fill_rect(x, y, w, h, (240, 214, 160))
    disc(x + int(0.8 * w), y + int(0.2 * h), 18, (240, 170, 60))
    polygon([(x, y + int(0.62 * h)), (x + int(0.4 * w), y + int(0.5 * h)),
             (x + w, y + int(0.66 * h)), (x + w, y + h), (x, y + h)], (222, 186, 120))
    polygon([(x, y + int(0.78 * h)), (x + int(0.55 * w), y + int(0.66 * h)),
             (x + w, y + int(0.82 * h)), (x + w, y + h), (x, y + h)], (205, 168, 100))
    # acacia
    tx = x + int(0.2 * w)
    line(tx, y + int(0.52 * h), tx, y + int(0.8 * h), 3, (90, 70, 40))
    for dx in (-16, 0, 16):
        line(tx, y + int(0.54 * h), tx + dx, y + int(0.44 * h), 3, (90, 70, 40))
    disc(tx - 14, y + int(0.44 * h), 9, (110, 130, 60))
    disc(tx + 2, y + int(0.4 * h), 11, (110, 130, 60))
    disc(tx + 16, y + int(0.45 * h), 8, (110, 130, 60))


def scene_chip(x, y, w, h):
    """Microchip: dark board, square die, pins on four sides."""
    fill_rect(x, y, w, h, (20, 32, 52))
    for i in range(5):
        line(x + int(0.08 * w), y + int((0.14 + i * 0.18) * h),
             x + int(0.92 * w), y + int((0.14 + i * 0.18) * h), 1, (40, 60, 90))
    cx, cy = x + w // 2, y + h // 2
    d = min(w, h)
    s = int(0.42 * d)
    for k in range(5):
        off = -s // 2 + k * (s // 4)
        line(cx + off, y + int(0.14 * h), cx + off, cy - s // 2, 2, (200, 200, 200))
        line(cx + off, cy + s // 2, cx + off, y + int(0.86 * h), 2, (200, 200, 200))
        line(x + int(0.14 * w), cy + off, cx - s // 2, cy + off, 2, (200, 200, 200))
        line(cx + s // 2, cy + off, x + int(0.86 * w), cy + off, 2, (200, 200, 200))
    fill_rect(cx - s // 2, cy - s // 2, s, s, (30, 60, 90))
    frame_rect(cx - s // 2, cy - s // 2, s, s, GOLD, 2)
    fill_rect(cx - s // 4, cy - s // 4, s // 2, s // 2, (60, 110, 160))
    draw_text(cx, cy - 5, "AI", 0.9, WHITE, align='c')


def scene_ballot(x, y, w, h):
    """Spain votes: ballot box and a two-bar poll chart."""
    fill_rect(x, y, w, h, (238, 234, 222))
    # ballot box
    bx, by = x + int(0.1 * w), y + int(0.42 * h)
    fill_rect(bx, by, int(0.34 * w), int(0.42 * h), (150, 60, 50))
    polygon([(bx - 4, by), (bx + int(0.17 * w), by - 14), (bx + int(0.34 * w) + 4, by)],
            (170, 80, 60))
    line(bx + int(0.1 * w), by - 4, bx + int(0.24 * w), by - 4, 3, (40, 40, 40))
    # ballot paper going in
    polygon([(bx + int(0.12 * w), by - 26), (bx + int(0.24 * w), by - 26),
             (bx + int(0.22 * w), by - 4), (bx + int(0.14 * w), by - 4)], WHITE)
    # poll bars
    base = y + int(0.86 * h)
    fill_rect(x + int(0.56 * w), base - int(0.52 * h), int(0.14 * w), int(0.52 * h), BLUE)
    fill_rect(x + int(0.74 * w), base - int(0.4 * h), int(0.14 * w), int(0.4 * h), RED)
    line(x + int(0.52 * w), base, x + int(0.92 * w), base, 2, INK)


# ------------------------------------------------------------ world map
# Rough schematic continents (lon, lat) — drawn to place numbered pins.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73), (-60, 62), (-55, 47),
     (-70, 42), (-75, 35), (-80, 26), (-97, 26), (-105, 20), (-95, 16), (-83, 9),
     (-90, 14), (-105, 20), (-117, 33), (-125, 40), (-125, 49), (-140, 60), (-168, 66)],
    [(-78, 7), (-60, 8), (-50, 0), (-35, -8), (-40, -22), (-48, -28), (-58, -35),
     (-65, -41), (-70, -52), (-73, -37), (-70, -18), (-77, -12), (-81, -5), (-78, 7)],
    [(-17, 15), (-10, 31), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28), (43, 12),
     (51, 11), (40, -2), (35, -18), (28, -33), (18, -35), (12, -18), (9, 4), (-8, 4),
     (-17, 15)],
    [( -10, 36), (-9, 43), (0, 44), (3, 43), (8, 44), (12, 46), (19, 42), (23, 40),
     (28, 41), (30, 46), (40, 47), (48, 46), (40, 52), (30, 60), (28, 71), (40, 68),
     (55, 69), (68, 73), (80, 73), (100, 77), (130, 72), (160, 70), (178, 66),
     (170, 60), (158, 52), (142, 45), (135, 43), (127, 40), (122, 31), (120, 23),
     (110, 20), (105, 9), (100, 8), (92, 15), (88, 22), (80, 13), (77, 8), (72, 20),
     (66, 25), (60, 25), (56, 26), (50, 29), (48, 30), (43, 12), (39, 21), (35, 29),
     (33, 36), (27, 37), (23, 36), (19, 42), (12, 44), (7, 44), (3, 43), (-2, 44),
     (-2, 48), (-5, 48), (-10, 36)],
    [(114, -22), (122, -14), (132, -12), (137, -15), (142, -11), (146, -19),
     (150, -23), (153, -27), (150, -37), (145, -38), (140, -38), (135, -35),
     (129, -32), (124, -33), (115, -35), (114, -22)],
]


def draw_map(x, y, w, h, pins):
    """pins: list of (label, lon, lat). label is the featured-story number."""
    fill_rect(x, y, w, h, (214, 228, 236))
    for cx in range(x, x + w, 34):
        line(cx, y, cx, y + h, 1, (196, 210, 220))
    for cy in range(y, y + h, 34):
        line(x, cy, x + w, cy, 1, (196, 210, 220))

    def proj(lon, lat):
        return (x + (lon + 180.0) / 360.0 * w, y + (85.0 - lat) / 145.0 * h)

    for cont in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in cont]
        polygon(pts, (168, 158, 132))
        polyline(pts, 1, (110, 100, 78))
    for label, lon, lat in pins:
        px_, py_ = proj(lon, lat)
        disc(int(px_), int(py_), 9, RED)
        circle_outline(int(px_), int(py_), 9, 1, WHITE)
        draw_text(int(px_), int(py_) - 5, label, 0.75, WHITE, align='c')


def scene_podium(x, y, w, h):
    """Warning from a podium: speaker, microphones, red alert triangle."""
    fill_rect(x, y, w, h, (36, 48, 78))
    # alert triangle top right
    tx, ty = x + int(0.76 * w), y + int(0.2 * h)
    polygon([(tx, ty - 16), (tx + 16, ty + 12), (tx - 16, ty + 12)], (240, 200, 40))
    draw_text(tx, ty - 6, "!", 1.0, INK, align='c')
    # speaker behind podium
    disc(x + int(0.42 * w), y + int(0.42 * h), 12, (232, 190, 150))
    fill_rect(x + int(0.3 * w), y + int(0.52 * h), int(0.24 * w), int(0.2 * h), (60, 60, 70))
    # podium
    fill_rect(x + int(0.22 * w), y + int(0.68 * h), int(0.4 * w), int(0.32 * h), (90, 62, 34))
    fill_rect(x + int(0.2 * w), y + int(0.66 * h), int(0.44 * w), 6, (120, 84, 48))
    # microphones
    line(x + int(0.36 * w), y + int(0.68 * h), x + int(0.32 * w), y + int(0.56 * h), 2, (20, 20, 20))
    line(x + int(0.48 * w), y + int(0.68 * h), x + int(0.52 * w), y + int(0.56 * h), 2, (20, 20, 20))
    disc(x + int(0.32 * w), y + int(0.55 * h), 3, (20, 20, 20))
    disc(x + int(0.52 * w), y + int(0.55 * h), 3, (20, 20, 20))


# ------------------------------------------------------------ page content
# (num, city, topic, headline, standfirst, source, badge, scene)
FEATURED = [
    (1, "KUWAIT CITY", "DRONE STRIKE",
     "KUWAIT SAYS IRANIAN DRONE KILLED TWO ITALIANS",
     "Two technicians die at a base; Tehran denies any role.",
     "REUTERS - BBC", "CLAIM", scene_drone),
    (2, "NEW YORK", "STORM",
     "THANKSGIVING STORM LEAVES 800,000 WITHOUT POWER",
     "Parade off; 2,000 flights delayed; emergencies declared.",
     "REUTERS", "REPORTED", scene_storm),
    (3, "GAZA CITY", "STRIKES",
     "ISRAELI STRIKES KILL 10 IN GAZA; HAMAS WEIGHS ITS REPLY",
     "Ten killed, including a senior Hamas official.",
     "REUTERS", "REPORTED", scene_gaza),
    (4, "BRUSSELS", "SUMMIT",
     "EU SUMMIT ENDS WITH NO DEAL ON LOAN",
     "24 states backed a 45bn euro loan.",
     "REUTERS - AP", "REPORTED", scene_eu),
    (5, "WELLINGTON", "ELECTION",
     "NZ COALITION FALLS ONE SEAT SHORT",
     "Final count leaves it on 65 of 130 seats.",
     "ABC - REUTERS", "REPORTED", scene_nz),
    (6, "NEW YORK", "MARKETS",
     "DOW HOLDS ABOVE 50,000 IN BEST WEEK IN A YEAR",
     "Dow ends at 50,774.94, up 5.5% on the week.",
     "AP - REUTERS", "REPORTED", scene_markets),
    (7, "RIYADH", "MISSILES",
     "RIYADH TARGETED AGAIN; TWO MISSILES DOWNED",
     "Two missiles downed in a midnight attack.",
     "REUTERS", "REPORTED", scene_riyadh),
    (8, "KYIV", "WAR",
     "RUSSIA FIRES 155 DRONES AT UKRAINE",
     "One killed; 110 drones downed overnight.",
     "REUTERS", "REPORTED", scene_kyiv),
    (9, "KYIV", "WARNING",
     "ZELENSKYY WARNS OF NEW RUSSIAN MASS STRIKE",
     "Kyiv told to brace as Trump urges Putin back.",
     "AP - REUTERS", "REPORTED", scene_podium),
    (10, "WEST BANK", "DEMOLITION",
     "ISRAEL DEMOLISHES 50 WEST BANK STRUCTURES",
     "Homes and barns lost in a dawn operation.",
     "REUTERS", "REPORTED", scene_westbank),
    (11, "SANAM, NIGER", "ATTACK",
     "13 NIGER SOLDIERS KILLED IN SANAM ATTACK",
     "13 soldiers killed in an attack near Mali.",
     "REUTERS", "REPORTED", scene_sanam),
    (12, "BEIJING", "TECH",
     "CHINA SLAMS US OVER HUAWEI VERDICT",
     "Beijing denounces a US verdict on Huawei.",
     "REUTERS", "REPORTED", scene_chip),
    (13, "MADRID", "ELECTION",
     "SPAIN'S CAMPAIGN ENDS BEFORE SUNDAY'S VOTE",
     "Conservatives lead as the campaign closes.",
     "POLITICO", "ONGOING", scene_ballot),
]

# 25 more stories, numbered 14-38.
ALSO = [
    "TRUMP: PUTIN MUST PULL BACK IN EUROPE",
    "ERDOGAN APPROVES MECCA PACT",
    "KARACHI COLLAPSE: 7 DEAD, 14 MISSING",
    "CONGO EBOLA: 12,021 CASES, 5,904 DEAD",
    "BRENT NEARS $98, UP ON THE WEEK",
    "GOLD NEAR $3,565 AFTER 15-MONTH LOW",
    "VENEZUELA TO LET OPPOSITION STAND",
    "MYANMAR DEFIES ICJ RULING",
    "NETANYAHU JUDGES URGE CHARGES DROPPED",
    "UKRAINE HITS RUSSIAN SHIPS OFF LIBYA",
    "GARMENT WORKERS CLASH WITH POLICE",
    "BANGKOK OIL FACILITY BLAST INJURES 9",
    "CHINA STOCKS UP MOST IN TWO YEARS",
    "NORSE ATLANTIC GROUNDS FLIGHTS",
    "POUNDLAND COLLAPSES",
    "TOKYO INFLATION BACKS BOJ RATE HIKE",
    "SATELLITE FACTORY OPENS IN BELGIUM",
    "9 MORE UKRAINIAN CHILDREN REACH SAFETY",
    "MACY'S PARADE MOVED TO SATURDAY",
    "ESTONIA SCRAMBLES NATO JETS OVER DRONES",
    "SUDAN ARMY: DRONE DOWNED IN KORDOFAN",
    "KUSHNER: PUTIN WON'T END THE WAR",
    "AFP PLATFORM OFFLINE AFTER CYBERATTACK",
    "ARGENTINA BARS MONEY PRINTING",
    "STORMS DELAY 2,000 US FLIGHTS",
]

NUMBERS = [
    ("2", "ITALIANS KILLED", "KUWAIT DRONE STRIKE"),
    ("155", "DRONES AT UKRAINE", "110 DOWNED OVERNIGHT"),
    ("45 BN", "EUROS UKRAINE LOAN", "STALLED IN BRUSSELS"),
    ("800,000+", "HOMES DARK", "US THANKSGIVING STORMS"),
    ("65/130", "NZ COALITION SEATS", "ONE SHORT OF MAJORITY"),
    ("$97.71", "BRENT CRUDE", "A BARREL, NEAR 4-WK HIGH"),
]

# (label, count, colour)
PILLS = [
    ("EUROPE", 11, BLUE), ("MIDDLE EAST", 6, RED), ("NORTH AMERICA", 6, GREEN),
    ("EAST ASIA", 5, GOLD), ("SOUTH ASIA", 4, (150, 80, 140)),
    ("AFRICA", 3, ORANGE), ("GLOBAL", 2, GREY), ("OCEANIA", 1, (40, 140, 160)),
]

UTC_STRIP = [
    ("00:00", "KUWAIT STRIKE"), ("01:08", "ISRAEL DEMOLISHES 50"),
    ("01:41", "NZ ONE SEAT SHORT"), ("02:14", "ZELENSKYY WARNS"),
    ("04:06", "13 NIGER SOLDIERS KILLED"), ("04:34", "STORMS CUT POWER"),
]

DATE_CHECK = ("DATE CHECK - NOT 27 NOVEMBER: COP31 ENDS WITH NO DEAL, 22 NOV - "
              "CARGO SHIP MERKURY SINKS, 22 NOV - JAZAN REFINERY HIT, 26 NOV - "
              "CAIRO TANKER FIRE KILLS 31, 26 NOV - SHENZHOU-24 LAUNCHES, 26 NOV - "
              "GTA VI LAUNCHES, 19 NOV - PERU QUAKE, 20 NOV - "
              "HASINA SETS 16 DEC RETURN, 24 NOV")

# (story number, lon, lat, label dx, label dy)
PINS = [
    ("1", 47.5, 29.3, 20, 6), ("2", -74.0, 40.7, -18, 0), ("6", -74.0, 40.7, 16, 0),
    ("3", 34.5, 31.5, 0, 0), ("4", 4.35, 50.85, -6, -22),
    ("7", 46.7, 24.7, -2, 20), ("8", 30.5, 50.45, 18, -16), ("9", 30.5, 50.45, -26, 8),
    ("10", 35.2, 31.9, 24, -4), ("11", 3.0, 14.0, 0, 0), ("12", 116.4, 39.9, 0, 0),
    ("13", -3.7, 40.4, -28, 2), ("5", 174.8, -41.3, -16, 0),
]

BADGE_COL = {"REPORTED": GREEN, "CLAIM": AMBER, "ONGOING": BLUE}


def draw_pins(x, y, w, h):
    """Map with numbered pins; clustered labels get leader offsets."""
    draw_map(x, y, w, h, [])
    # redraw pins with leader lines (draw_map with [] skips pins)
    def proj(lon, lat):
        return (x + (lon + 180.0) / 360.0 * w, y + (85.0 - lat) / 145.0 * h)
    for label, lon, lat, dx, dy in PINS:
        px_, py_ = proj(lon, lat)
        disc(int(px_), int(py_), 4, RED)
        lx, ly = int(px_) + dx, int(py_) + dy
        if dx or dy:
            line(px_, py_, lx, ly, 1, RED)
        disc(lx, ly, 8, RED)
        circle_outline(lx, ly, 8, 1, WHITE)
        draw_text(lx, ly - 5, label, 0.7, WHITE, align='c')


def card(x, y, w, h, num, city, topic, head, stand, src, badge, scene, scene_h,
         head_sc):
    global CLIP
    frame_rect(x, y, w, h, INK, 1)
    # scene
    CLIP = (x + 1, y + 1, x + w - 1, y + 1 + scene_h)
    scene(x + 1, y + 1, w - 2, scene_h)
    CLIP = None
    # story number disc on the scene
    disc(x + 14, y + 14, 11, RED)
    circle_outline(x + 14, y + 14, 11, 1, WHITE)
    draw_text(x + 14, y + 8, str(num), 0.85, WHITE, align='c')
    ty = y + scene_h + 5
    draw_text(x + 7, ty, city, 0.85, INK)
    draw_text(x + w - 7, ty, topic, 0.75, RED, align='r')
    hy = ty + 13
    lines = wrap(head, head_sc, w - 14)
    for ln in lines[:3]:
        draw_text(x + 7, hy, ln, head_sc, INK)
        hy += int(12 * head_sc) + 1
    slines = wrap(stand, 0.75, w - 14)
    for ln in slines[:2]:
        draw_text(x + 7, hy + 1, ln, 0.75, GREY)
        hy += 10
    # source bottom-left, badge bottom-right (source shrinks to fit)
    bw = int(text_w(badge, 0.65)) + 12
    ssc = min(0.65, (w - 14 - bw - 8) / max(1, text_w(src, 1.0)))
    draw_text(x + 7, y + h - 13, src, ssc, GREY)
    fill_rect(x + w - 7 - bw, y + h - 16, bw, 13, BADGE_COL[badge])
    draw_text(x + w - 7 - bw // 2, y + h - 14, badge, 0.65, WHITE, align='c')


def build():
    # frame
    fill_rect(8, 8, 1008, 3, INK)
    fill_rect(8, 1013, 1008, 3, INK)
    fill_rect(8, 8, 3, 1008, INK)
    fill_rect(1013, 8, 3, 1008, INK)
    # top navy band
    fill_rect(11, 11, 1002, 26, NAVY)
    draw_text(20, 16, "THE WORLD IN ONE DAY", 1.1, (247, 243, 232))
    draw_text(1004, 17, "38 STORIES - 8 REGIONS - ALL FROM THIS ONE DAY", 1.0,
              (247, 243, 232), align='r')
    # masthead: the date, huge
    draw_text(512, 42, "FRIDAY 27 NOVEMBER 2026", 3.5, NAVY, align='c')
    # standfirst: the three biggest stories
    draw_text(512, 90, "KUWAIT DRONE STRIKE KILLS TWO ITALIANS, IRAN BLAMED - "
              "THANKSGIVING STORM CUTS POWER TO 800,000 - TEN KILLED IN GAZA",
              0.72, RED, align='c')
    # region pills, centred
    pill_ws = [int(text_w(lab + " " + str(n), 0.8)) + 18 for lab, n, _c in PILLS]
    total = sum(pill_ws) + 6 * (len(PILLS) - 1)
    px_ = 512 - total // 2
    for (lab, n, col), pw in zip(PILLS, pill_ws):
        fill_rect(px_, 108, pw, 22, col)
        draw_text(px_ + pw // 2, 113, lab + " " + str(n), 0.8, WHITE, align='c')
        px_ += pw + 6
    # UTC strip
    fill_rect(11, 136, 1002, 22, NAVY)
    strip = "  -  ".join(t + " " + s for t, s in UTC_STRIP)
    sc = min(0.62, 970 / max(1, text_w("THE DAY IN UTC   " + strip, 1.0)))
    draw_text(20, 141, "THE DAY IN UTC", sc, GOLD)
    draw_text(20 + int(text_w("THE DAY IN UTC   ", sc)), 141, strip, sc, WHITE)
    # featured rows
    big_x = [16, 350, 684]
    for i in range(3):
        num, city, topic, head, stand, src, badge, scene = FEATURED[i]
        card(big_x[i], 164, 328, 214, num, city, topic, head, stand, src, badge,
             scene, 104, 1.3)
    med_x = [16 + i * 199 for i in range(5)]
    for i in range(5):
        num, city, topic, head, stand, src, badge, scene = FEATURED[3 + i]
        card(med_x[i], 384, 193, 164, num, city, topic, head, stand, src, badge,
             scene, 66, 1.0)
    for i in range(5):
        num, city, topic, head, stand, src, badge, scene = FEATURED[8 + i]
        card(med_x[i], 554, 193, 144, num, city, topic, head, stand, src, badge,
             scene, 50, 1.0)
    # numbers band
    for i, (num, l1, l2) in enumerate(NUMBERS):
        x = 17 + i * 166
        fill_rect(x, 704, 160, 54, LIGHT)
        frame_rect(x, 704, 160, 54, GREY, 1)
        nsc = min(1.5, 148 / max(1, text_w(num, 1.0)))
        draw_text(x + 80, 708, num, nsc, RED, align='c')
        draw_text(x + 80, 732, l1, 0.7, INK, align='c')
        draw_text(x + 80, 743, l2, 0.7, GREY, align='c')
    # also + map
    fill_rect(16, 764, 992, 2, INK)
    draw_text(16, 771, "ALSO ON FRIDAY 27 NOVEMBER - 25 MORE STORIES", 1.05, INK)
    draw_text(1008, 771, "WHERE IT HAPPENED - PINS ARE STORY NUMBERS", 1.0, GREY,
              align='r')
    for col in range(2):
        cx = 16 + col * 316
        items = ALSO[:13] if col == 0 else ALSO[13:]
        for i, it in enumerate(items):
            ry = 790 + i * 11
            draw_text(cx, ry, str(14 + col * 13 + i) + "  " + it, 0.7, INK)
    draw_pins(648, 790, 360, 140)
    # date check
    fill_rect(16, 938, 992, 30, RED)
    dlines = wrap(DATE_CHECK, 0.72, 968)
    dy = 941
    for ln in dlines[:2]:
        draw_text(512, dy, ln, 0.72, WHITE, align='c')
        dy += 12
    # footer
    draw_text(512, 974, "SOURCES: REUTERS - AP - AFP - BBC - AL JAZEERA - "
              "THE GUARDIAN", 0.7, GREY, align='c')
    draw_text(512, 985, "EVERY STORY ABOVE HAPPENED ON FRIDAY 27 NOVEMBER 2026 "
              "(UTC). SCENES ARE DRAWN ILLUSTRATIONS, NOT PHOTOGRAPHS.", 0.7, GREY,
              align='c')
    draw_text(512, 996, "HOW SURE: REPORTED = CARRIED BY THE DAY'S WIRES OR "
              "OFFICIALS - CLAIM = ONE SIDE'S ACCOUNT, LABELLED AS SUCH - "
              "ONGOING = STILL UNFOLDING", 0.7, GREY, align='c')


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
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print(f"wrote {path} {n} bytes sha256={h}")


if __name__ == "__main__":
    main()
