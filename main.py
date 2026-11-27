#!/usr/bin/env python3
"""news-image-20261126: newspaper front page summing up Thursday 26 November 2026.

Stdlib-only Python. Draws a 1024x1024 PNG newspaper front page with a
single-stroke vector font (Hershey simplex style: every letter is drawn from
line segments, never from a bitmap or a system font), three drawn news scenes,
a UTC timeline of the day, a world map with pins, 40 dated stories, a DATE
CHECK strip for stories that are NOT from 26 November, and a sources footer.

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
def scene_refinery(x, y, w, h):
    """Jazan refinery at dusk: towers, tanks, flame, smoke."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (44, 52, 66))
    fill_rect(x, y + int(h * 0.62), w, h - int(h * 0.62), (30, 32, 38))
    # sun low
    disc(x + int(w * 0.82), y + int(h * 0.30), 13, (232, 170, 60))
    # distillation towers stand on the ground line at y + 0.62h
    gy = y + int(h * 0.62)
    for tx, th in ((0.10, 0.30), (0.30, 0.38), (0.52, 0.26)):
        bx = x + int(w * tx)
        tw = 16
        fill_rect(bx, gy - int(h * th), tw, int(h * th) + int(h * 0.62), (70, 74, 82))
        for wy in range(gy - int(h * th) + 8, gy, 14):
            fill_rect(bx + 3, wy, tw - 6, 2, (150, 155, 160))
    # spherical tanks
    for tx in (0.68, 0.86):
        cx = x + int(w * tx)
        cy = gy - 8
        disc(cx, cy, 20, (96, 100, 108))
        disc(cx, cy, 20, (96, 100, 108))
        line(cx - 20, cy, cx + 20, cy, 2, (60, 64, 70))
        line(cx, cy - 20, cx, cy + 12, 2, (60, 64, 70))
    # flame on middle tower
    fx = x + int(w * 0.30) + 8
    fy = gy - int(h * 0.38)
    polygon([(fx - 9, fy), (fx - 3, fy - 20), (fx + 2, fy - 10), (fx + 6, fy - 22),
             (fx + 11, fy - 6), (fx + 9, fy)], ORANGE)
    polygon([(fx - 4, fy), (fx, fy - 12), (fx + 5, fy)], (240, 200, 60))
    # smoke plume
    for sx, sy, sr in ((0.30, 0.20, 8), (0.35, 0.14, 10), (0.42, 0.12, 11)):
        disc(x + int(w * sx), y + int(h * sy), sr, (110, 110, 112))
    # ground pipes
    line(x + 6, y + h - 12, x + w - 6, y + h - 12, 3, GOLD)
    CLIP = None


def scene_tanker(x, y, w, h):
    """Cairo ring road: overturned tanker, fire, smoke, city silhouette."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (52, 44, 40))
    fill_rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (28, 26, 24))
    # city silhouette
    for bx, bh in ((0.04, 0.30), (0.16, 0.42), (0.30, 0.26), (0.78, 0.36), (0.88, 0.28)):
        fill_rect(x + int(w * bx), y + int(h * 0.55) - int(h * bh),
                  22, int(h * bh), (38, 36, 34))
    # highway
    fill_rect(x, y + int(h * 0.72), w, int(h * 0.28), (20, 20, 20))
    for dx in range(0, w, 34):
        fill_rect(x + dx, y + int(h * 0.85), 18, 3, (220, 200, 120))
    # overturned tanker: cylinder on its side
    tx = x + int(w * 0.38)
    ty = y + int(h * 0.66)
    fill_rect(tx, ty, 120, 26, (150, 150, 148))
    disc(tx + 120, ty + 13, 13, (170, 170, 168))
    disc(tx, ty + 13, 13, (120, 120, 118))
    line(tx + 10, ty + 26, tx + 30, ty + 44, 4, INK)
    line(tx + 90, ty + 26, tx + 110, ty + 44, 4, INK)
    # flames
    polygon([(tx + 6, ty), (tx + 16, ty - 44), (tx + 26, ty - 18), (tx + 36, ty - 52),
             (tx + 52, ty - 20), (tx + 62, ty - 46), (tx + 76, ty - 14),
             (tx + 96, ty - 40), (tx + 112, ty), ], ORANGE)
    polygon([(tx + 30, ty), (tx + 40, ty - 26), (tx + 52, ty - 8), (tx + 62, ty - 24),
             (tx + 72, ty)], (240, 200, 60))
    # smoke column
    for sx, sy, sr in ((0.50, 0.34, 11), (0.54, 0.26, 14), (0.60, 0.20, 16), (0.68, 0.12, 16)):
        disc(x + int(w * sx), y + int(h * sy), sr, (70, 66, 62))
    # scattered debris / sparks
    for sx, sy in ((0.12, 0.60), (0.20, 0.66), (0.88, 0.62), (0.80, 0.70)):
        disc(x + int(w * sx), y + int(h * sy), 3, (240, 200, 60))
    CLIP = None


def scene_rocket(x, y, w, h):
    """Shenzhou-24 launch: night sky, rocket, flame, Tiangong station."""
    global CLIP
    CLIP = (x, y, x + w, y + h)
    fill_rect(x, y, w, h, (12, 20, 44))
    # stars
    for sx, sy in ((0.08, 0.12), (0.20, 0.06), (0.32, 0.18), (0.72, 0.08), (0.86, 0.16),
                   (0.94, 0.05), (0.60, 0.22), (0.44, 0.08), (0.12, 0.32), (0.90, 0.34)):
        disc(x + int(w * sx), y + int(h * sy), 2, (235, 235, 220))
    # earth arc along the bottom, kept inside the scene box
    polygon([(x, y + h), (x, y + h - 12), (x + int(w * 0.25), y + h - 24),
             (x + int(w * 0.55), y + h - 28), (x + int(w * 0.80), y + h - 18),
             (x + w, y + h - 8), (x + w, y + h)], (46, 92, 110))
    polygon([(x + int(w * 0.30), y + h), (x + int(w * 0.45), y + h - 14),
             (x + int(w * 0.65), y + h - 12), (x + int(w * 0.80), y + h)], (58, 120, 140))
    # Tiangong station top right: core + panels
    sx = x + int(w * 0.66)
    sy = y + int(h * 0.22)
    fill_rect(sx, sy, 56, 12, (210, 210, 200))
    fill_rect(sx - 34, sy + 2, 30, 8, (70, 110, 180))
    fill_rect(sx + 60, sy + 2, 30, 8, (70, 110, 180))
    fill_rect(sx + 18, sy - 10, 18, 10, (180, 180, 170))
    # rocket: nose tip y+8, body to y+76, fins to y+90, flame to y+104
    rx = x + int(w * 0.30)
    ry = y + 8
    polygon([(rx + 4, ry + 18), (rx + 12, ry), (rx + 20, ry + 18)], (200, 60, 50))
    fill_rect(rx + 4, ry + 18, 16, 50, (232, 232, 224))
    fill_rect(rx + 4, ry + 18, 16, 8, (200, 60, 50))
    polygon([(rx + 4, ry + 68), (rx - 10, ry + 84), (rx + 4, ry + 76)], (200, 60, 50))
    polygon([(rx + 20, ry + 68), (rx + 34, ry + 84), (rx + 20, ry + 76)], (200, 60, 50))
    disc(rx + 12, ry + 36, 4, (40, 90, 160))
    # exhaust flame, kept inside the scene box
    polygon([(rx + 6, ry + 84), (rx + 12, ry + 104), (rx + 18, ry + 84)], ORANGE)
    polygon([(rx + 9, ry + 84), (rx + 12, ry + 96), (rx + 15, ry + 84)], (240, 200, 60))
    # launch smoke
    for sx2, sy2, sr in ((0.30, 0.78, 10), (0.37, 0.84, 12), (0.23, 0.86, 11)):
        disc(x + int(w * sx2), y + int(h * sy2), sr, (150, 150, 148))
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
    ("31", "KILLED IN CAIRO", "TANKER FIRE, RING ROAD"),
    ("50,000", "DOW CLOSES ABOVE", "FIRST TIME EVER"),
    ("2", "TANKERS HIT BY MINES", "STRAIT OF HORMUZ"),
    ("20%", "US TARIFF CAP", "ON CHINA, 14 ECONOMIES"),
    ("12,021", "EBOLA CASES", "IN CONGO, 5,904 DEAD"),
    ("800,000+", "HOMES DARK", "US THANKSGIVING STORMS"),
]

LEADS = [
    ("MIDDLE EAST - JAZAN, SAUDI ARABIA",
     "HOUTHIS HIT JAZAN REFINERY, ONE WORKER KILLED",
     "ARAMCO HALTS PART OF THE PLANT; COALITION HITS BACK AT 50 TARGETS",
     scene_refinery),
    ("AFRICA - CAIRO, EGYPT",
     "FUEL TANKER FIRE KILLS 31 ON CAIRO RING ROAD",
     "TRUCK OVERTURNS AND EXPLODES; 27 VEHICLES CHARRED; DRIVER HELD",
     scene_tanker),
    ("ASIA - SPACE",
     "FIRST PAKISTANI IN ORBIT ABOARD TIANGONG",
     "SHENZHOU-24 CARRIES MUHAMMAD ZEESHAN ALI; CHINA-PAKISTAN FIRST",
     scene_rocket),
]

TEN = [
    ("04:09", "ECB PICKS DE COS: SPAIN'S EX-CENTRAL BANKER TO LEAD THE EUROZONE"),
    ("10:05", "US UNVEILS NEW TARIFFS ON BRAZIL GOODS, 10% DUTY ON AIRCRAFT"),
    ("11:03", "SHENZHOU-24 LIFTS OFF WITH THE FIRST PAKISTANI ASTRONAUT"),
    ("11:26", "DOW TOPS 50,000 FOR THE FIRST TIME AS TECH STOCKS RETREAT"),
    ("11:55", "TWO TANKERS HIT SEA MINES NEAR KHASAB IN THE STRAIT OF HORMUZ"),
    ("14:02", "RUSSIAN STRIKES KILL THREE IN KHARKIV, HOMES AND A SCHOOL HIT"),
    ("16:13", "NATO SENDS AWACS RADAR TO WATCH POLISH AIRSPACE"),
    ("17:35", "GUINEA-BISSAU JUNTA DELAYS ELECTIONS TO 2028, TRANSITION EXTENDED"),
    ("18:07", "KURDISH PROTESTS ERUPT AS BAGHDAD TAKES OIL AND BORDER POSTS"),
    ("19:21", "PROJECTILE HITS JAZAN REFINERY, ONE WORKER KILLED, PLANT HALTED"),
]

ALSO = [
    "KYIV MALL HIT, 7 WOUNDED; 113 DRONES OVERNIGHT",
    "GAZA STRIKES KILL 9, THIRD NIGHT RUNNING",
    "GERMANY HOLDS 2 IRAQIS OVER SYNAGOGUE PLOT",
    "BOGOR GOLD MINE FLOOD: 13 DEAD, 13 MISSING",
    "UK MIGRATION 77,000, LOWEST SINCE 1997",
    "MACY'S PARADE OFF, FIRST TIME IN 100 YEARS",
    "MUMBAI MARKS 18 YEARS SINCE 26/11, 166 DEAD",
    "SPAIN HEADS FOR SNAP VOTE ON SUNDAY",
    "QATAR AND EGYPT TALK GAZA CEASEFIRE IN CAIRO",
    "DEPARDIEU TO FACE TRIAL OVER 2018 RAPE CLAIM",
    "KUWAIT: 2 KILLED BY IRANIAN DRONE SHRAPNEL",
    "MYANMAR REJECTS PARTS OF ICJ GENOCIDE RULING",
    "UKRAINE DRONE RAID KILLS 5 IN ZAPORIZHZHIA",
    "FEDEX JET OVERRUNS MIAMI RUNWAY",
    "CIA PUBLIC SYSTEMS HACKED, NO SECRETS LOST",
    "SHANGHAI STOCKS JUMP 3.7% AS ASIA RALLIES",
    "US NAMES 14 ECONOMIES IN NEW TARIFF ROUND",
    "KUSHNER: PUTIN HAS NO INTEREST IN ENDING WAR",
    "ITALY REBUKES KYIV OVER SHIPS HIT OFF LIBYA",
    "EU SUMMIT ENDS WITH NO BUDGET DEAL",
    "EBOLA IN CONGO PASSES 12,000 CASES",
    "ZELENSKYY REJECTS TALKS IN MOSCOW",
    "JAISHANKAR MEETS MAURITIUS FM IN NEW DELHI",
    "ABREGO GARCIA HEADS TO SPAIN, HOPES TO RETURN",
    "LONDON MET FACES CALLS TO DISBAND",
    "UN BACKS BRAZIL ISLAM-FRIENDLY TOURISM PLAN",
    "CHINA SLAMS US OVER HUAWEI VERDICT",
]

DATE_CHECK = ("DATE CHECK - NOT 26 NOVEMBER: COP31 ENDS WITH NO DEAL, 22 NOV - "
              "CARGO SHIP MERKURY SINKS, 22 NOV - RIYADH TOWER STRUCK, 24 NOV - "
              "NVIDIA CHIEF EXITS, 12 NOV - GTA VI LAUNCHES, 19 NOV - PERU QUAKE, 20 NOV")

PINS = [("#1", 42.5, 17.0, 0, 0), ("#2", 31.2, 30.0, 0, 0),
        ("JIU", 98.5, 40.9, 10, -6), ("#5", 36.2, 50.0, 0, 0),
        ("#6", 56.2, 26.2, 0, 0), ("WAR", 21.0, 52.2, -10, -18),
        ("MAD", -3.7, 40.4, -38, -6), ("#4", 44.4, 33.3, 0, 0),
        ("#3", 34.5, 31.5, 0, 0), ("BOG", 106.8, -6.6, 10, -6)]

REGIONS = ["MIDDLE EAST", "EUROPE", "EAST ASIA", "SOUTH ASIA", "AFRICA",
           "NORTH AMERICA", "SOUTH AMERICA", "OCEANIA", "CENTRAL ASIA", "GLOBAL"]


def section_head(y, text):
    fill_rect(16, y, 992, 2, INK)
    draw_text(16, y + 7, text, 1.25, INK)
    draw_text(1008, y + 7, "26 NOV 2026", 1.0, GREY, align='r')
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
    draw_text(16, 86, "THURSDAY 26 NOVEMBER 2026", 1.3, INK)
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
    fill_rect(22, y + 62, 238, 30, PAPER)
    fill_rect(22, y + 62, 238, 1, GREY)
    fill_rect(22, y + 91, 238, 1, GREY)
    fill_rect(22, y + 62, 1, 30, GREY)
    fill_rect(259, y + 62, 1, 30, GREY)
    draw_text(28, y + 66, "1 JAZAN  2 CAIRO  3 GAZA", 0.65, RED)
    draw_text(28, y + 79, "4 BAGHDAD  5 KHARKIV  6 KHASAB", 0.65, RED)
    fill_rect(672, y, 336, 96, LIGHT)
    draw_text(684, y + 7, "10 REGIONS COVERED", 1.1, INK)
    for i, reg in enumerate(REGIONS):
        rx = 684 + (i % 2) * 168
        ry = y + 27 + (i // 2) * 14
        fill_rect(rx, ry + 2, 8, 8, RED)
        draw_text(rx + 13, ry, reg, 0.9, INK)
    # also
    y = section_head(750, "ALSO ON THURSDAY 26 NOVEMBER - 27 MORE STORIES")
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
    draw_text(512, 990, "SOURCES: REUTERS - AP - AFP - BBC - AL JAZEERA - THE GUARDIAN - DETIKNEWS",
              0.8, GREY, align='c')
    draw_text(512, 1000, "EVERY STORY ABOVE HAPPENED ON THURSDAY 26 NOVEMBER 2026 (UTC).",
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
