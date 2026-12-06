#!/usr/bin/env python3
"""News of Sunday 6 December 2026, drawn as one 1024x1024 PNG.

Stdlib only. No file is read at runtime: the bitmap font lives in
font_data.py and is decoded from memory. Writes only /output/entry.png.
All art is original vector art drawn in code; no photos.
"""
import base64
import os
import struct
import sys
import zlib

# With `python3 -P` the script directory is not on sys.path; add it
# explicitly so the sibling font_data module is found. Stdlib only.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from font_data import FONTS

W = 1024
H = 1024

PAPER = (247, 243, 232)
INK = (20, 20, 20)
NAVY = (22, 50, 79)
NAVY_D = (14, 36, 58)
RED = (176, 30, 30)
RED_D = (140, 20, 20)
GOLD = (201, 162, 39)
TEAL = (0, 122, 110)
GREY = (90, 88, 80)
LGREY = (225, 220, 205)
WHITE = (255, 255, 255)
SEA = (16, 42, 68)
SKY_N = (24, 32, 58)
CREAM = (255, 250, 235)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, w * h * 3, 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = col[0]
            self.px[i + 1] = col[1]
            self.px[i + 2] = col[2]

    def blend(self, x, y, col, a):
        """Blend colour col over pixel with alpha a (0..255)."""
        if a <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        if a >= 255:
            self.px[i] = col[0]
            self.px[i + 1] = col[1]
            self.px[i + 2] = col[2]
            return
        self.px[i] = (col[0] * a + self.px[i] * (255 - a)) // 255
        self.px[i + 1] = (col[1] * a + self.px[i + 1] * (255 - a)) // 255
        self.px[i + 2] = (col[2] * a + self.px[i + 2] * (255 - a)) // 255

    def rect(self, x, y, w, h, col):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = col[0]
                self.px[i + 1] = col[1]
                self.px[i + 2] = col[2]

    def border(self, x, y, w, h, col, t=1):
        self.rect(x, y, w, t, col)
        self.rect(x, y + h - t, w, t, col)
        self.rect(x, y, t, h, col)
        self.rect(x + w - t, y, t, h, col)

    def hline(self, x, y, w, col, t=1):
        self.rect(x, y, w, t, col)

    def circle(self, cx, cy, r, col):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if abs(yy - cy) <= r else 0
            for xx in range(cx - dx, cx + dx + 1):
                self.set(xx, yy, col)

    def disc(self, cx, cy, r, col, a=255):
        for yy in range(cy - r, cy + r + 1):
            if abs(yy - cy) > r:
                continue
            dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5)
            for xx in range(cx - dx, cx + dx + 1):
                self.blend(xx, yy, col, a)

    def line(self, x0, y0, x1, y1, col, t=1):
        dx = x1 - x0
        dy = y1 - y0
        n = max(abs(dx), abs(dy), 1)
        for s in range(n + 1):
            x = x0 + dx * s // n
            y = y0 + dy * s // n
            if t <= 1:
                self.set(x, y, col)
            else:
                self.disc(x, y, t // 2, col)

    def poly(self, pts, col):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for k in range(n):
                x0, y0 = pts[k]
                x1, y1 = pts[(k + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(x, y, col)

    def ellipse(self, cx, cy, rx, ry, col):
        pts = []
        for k in range(36):
            import math
            a = 2 * math.pi * k / 36
            pts.append((int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a))))
        self.poly(pts, col)


# ---------------------------------------------------------------- font
_GLYPH_CACHE = {}


def _glyph(weight, ch):
    key = (weight, ch)
    g = _GLYPH_CACHE.get(key)
    if g is not None:
        return g
    entry = FONTS[weight].get(ch) or FONTS[weight].get("?")
    adv, w, h, dx, dy, comp = entry
    raw = zlib.decompress(base64.b64decode(comp)) if comp else b""
    g = (adv, w, h, dx, dy, raw)
    _GLYPH_CACHE[key] = g
    return g


def text_width(text, size, weight="regular"):
    scale = size / 48.0
    total = 0.0
    for ch in text:
        total += _glyph(weight, ch)[0] * scale
    return total


def draw_text(cv, x, y, text, size, col, weight="regular", align="left"):
    """Draw text; (x, y) is the top-left (or anchor by align)."""
    if align == "center":
        x = int(x - text_width(text, size, weight) / 2)
    elif align == "right":
        x = int(x - text_width(text, size, weight))
    scale = size / 48.0
    cx = float(x)
    for ch in text:
        adv, w, h, dx, dy, raw = _glyph(weight, ch)
        if w > 0 and h > 0 and raw:
            dw = max(1, int(round(w * scale)))
            dh = max(1, int(round(h * scale)))
            gx = int(cx + dx * scale)
            gy = int(y + dy * scale)
            for py in range(dh):
                sy0 = int(py / scale)
                sy1 = min(h, int((py + 1) / scale) + 1)
                if sy1 <= sy0:
                    sy1 = sy0 + 1
                for px in range(dw):
                    sx0 = int(px / scale)
                    sx1 = min(w, int((px + 1) / scale) + 1)
                    if sx1 <= sx0:
                        sx1 = sx0 + 1
                    tot = 0
                    cnt = 0
                    for sy in range(sy0, sy1):
                        row = sy * w
                        for sx in range(sx0, sx1):
                            tot += raw[row + sx]
                            cnt += 1
                    a = tot // cnt if cnt else 0
                    if a:
                        cv.blend(gx + px, gy + py, col, a)
        cx += adv * scale
    return cx


def wrap_text(text, size, max_w, weight="regular"):
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, size, weight) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(cv, x, y, lines, size, col, weight="regular", leading=None):
    lead = leading if leading is not None else int(size * 1.28)
    for ln in lines:
        draw_text(cv, x, y, ln, size, col, weight)
        y += lead
    return y


# ---------------------------------------------------------------- png
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- scenes
def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY_N)
    cv.disc(x + w - 26, y + 22, 13, (235, 225, 180))
    cv.disc(x + w - 26, y + 22, 9, (250, 244, 210))
    for i in range(6):
        cv.disc(x + 14 + i * 26, y + 12 + (i % 3) * 7, 1, WHITE)
    sea_y = y + h // 2
    cv.rect(x, sea_y, w, h - h // 2, SEA)
    cv.rect(x, sea_y, w, 2, (70, 110, 150))
    for k in range(5):
        tx = x + 8 + k * 32
        ty = sea_y + 4 + (k % 2) * 8
        cv.rect(tx, ty, 28, 9, (30, 30, 34))
        cv.rect(tx + 18, ty - 7, 7, 7, (200, 200, 205))
        cv.rect(tx + 4, ty - 5, 4, 5, (120, 120, 125))
        fx = tx + 6 + (k % 3) * 6
        cv.poly([(fx, ty - 4), (fx + 4, ty - 16), (fx + 8, ty - 4)], (255, 140, 20))
        cv.poly([(fx + 2, ty - 4), (fx + 4, ty - 11), (fx + 6, ty - 4)], (255, 210, 60))
        cv.rect(tx + 2, sea_y + 14, 24, 2, (255, 150, 40))
        cv.rect(tx + 6, sea_y + 18, 16, 1, (255, 190, 90))
    cv.rect(x, y + h - 4, w, 4, (10, 26, 44))


def scene_israel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 226, 208))
    cv.rect(x, y + h - 26, w, 26, (120, 108, 88))
    bx, by = x + 12, y + 14
    cv.rect(bx, by + 26, 76, 34, (240, 238, 228))
    cv.poly([(bx - 4, by + 26), (bx + 38, by - 2), (bx + 80, by + 26)], (200, 60, 50))
    cv.disc(bx + 38, by + 12, 9, (240, 238, 228))
    for k in range(5):
        cv.rect(bx + 4 + k * 15, by + 30, 6, 26, (180, 172, 150))
    cv.rect(bx, by + 56, 76, 4, (160, 150, 128))
    # seat diagram: 61 squares, 48 filled navy, 13 grey
    sx, sy = x + 100, y + 16
    for k in range(61):
        gx = sx + (k % 11) * 7
        gy = sy + (k // 11) * 7
        col = NAVY if k < 48 else (190, 184, 168)
        cv.rect(gx, gy, 5, 5, col)
    draw_text(cv, sx, sy + 44, "48 / 61", 14, NAVY, "bold")
    draw_text(cv, sx, sy + 62, "seats to govern", 8, GREY)
    cv.line(x + 100, y + h - 34, x + w - 10, y + h - 34, RED, 2)
    cv.disc(x + w - 14, y + h - 34, 4, RED)


def scene_gambia(cv, x, y, w, h):
    cv.rect(x, y, w, h, (238, 232, 210))
    cv.rect(x, y + h - 18, w, 18, (150, 122, 70))
    cols = [(34, 139, 34), (200, 60, 40), (230, 180, 30)]
    for k in range(3):
        dx = x + 12 + k * 54
        dy = y + 42
        cv.ellipse(dx + 20, dy, 20, 7, (90, 60, 30))
        cv.rect(dx, dy, 40, h - 60, cols[k])
        cv.ellipse(dx + 20, dy + h - 60, 20, 7, (70, 45, 20))
        cv.ellipse(dx + 20, dy, 20, 7, (245, 240, 225))
        cv.disc(dx + 20, dy - 2, 4, (250, 250, 250))
    for k in range(7):
        mx = x + 16 + k * 22
        my = y + 16 + (k % 2) * 8
        cv.disc(mx, my, 5, (40, 90, 160) if k % 2 else (200, 60, 40))
        cv.disc(mx - 1, my - 1, 2, WHITE)
    draw_text(cv, x + 10, y + h - 16, "1 marble = 1 vote", 9, WHITE, "bold")


def scene_japan(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY_N)
    for i in range(8):
        cv.disc(x + 12 + i * 20, y + 10 + (i % 3) * 6, 1, WHITE)
    base = y + h
    heights = [52, 78, 44, 92, 60, 84, 48, 70]
    for k, bh in enumerate(heights):
        bx = x + 6 + k * 21
        cv.rect(bx, base - bh, 18, bh, (38, 44, 66))
        for wy in range(base - bh + 6, base - 6, 12):
            for wx in range(bx + 3, bx + 15, 6):
                if (wx + wy) % 17 < 8:
                    cv.rect(wx, wy, 3, 4, (255, 214, 90))
    mid = y + h // 2 + 6
    pts = []
    import math
    for s in range(0, w, 4):
        amp = 26 if 60 < s < 120 else 6
        yy = mid + int(amp * math.sin(s / 7.0) * math.exp(-abs(s - 90) / 60.0))
        pts.append((x + s, yy))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], (255, 80, 60), 2)
    cv.disc(x + 92, mid - 18, 4, (255, 80, 60))
    draw_text(cv, x + 8, y + 6, "M5.7", 13, (255, 214, 90), "bold")


def small_scene(cv, x, y, w, h, kind):
    cv.rect(x, y, w, h, (236, 231, 214))
    if kind == "azores":
        cv.rect(x, y + h - 14, w, 14, (60, 120, 170))
        cv.rect(x + 8, y + 12, 26, 16, (200, 90, 60))
        cv.poly([(x + 6, y + 12), (x + 21, y + 2), (x + 36, y + 12)], RED_D)
        cv.rect(x + 40, y + 20, 22, 9, (40, 60, 90))
        cv.disc(x + 45, y + 31, 3, INK)
        cv.disc(x + 57, y + 31, 3, INK)
        cv.line(x, y + h - 8, x + w, y + h - 8, WHITE, 1)
    elif kind == "space":
        cv.rect(x, y, w, h, (18, 22, 44))
        for i in range(10):
            cv.disc(x + 6 + (i * 17) % w, y + 4 + (i * 11) % 16, 1, WHITE)
        cv.rect(x + 12, y + 12, 18, 8, (200, 200, 210))
        cv.rect(x + 30, y + 14, 10, 4, GOLD)
        cv.line(x + 44, y + 20, x + w - 8, y + h - 8, (255, 120, 40), 2)
        cv.disc(x + w - 8, y + h - 8, 3, (255, 120, 40))
    elif kind == "beirut":
        cv.rect(x, y, w, h, (232, 226, 210))
        cv.rect(x + 6, y + 4, 14, 26, (150, 140, 120))
        cv.rect(x + 52, y + 8, 12, 22, (170, 160, 140))
        cv.rect(x + 26, y + 6, 18, 12, WHITE)
        cv.line(x + 35, y + 18, x + 35, y + 32, INK, 1)
        for k in range(6):
            cv.disc(x + 10 + k * 9, y + h - 6, 3, NAVY)
    elif kind == "india":
        cv.rect(x, y, w, h, (238, 230, 214))
        cv.rect(x + 8, y + 14, 30, 16, (210, 180, 130))
        cv.disc(x + 23, y + 14, 8, (210, 180, 130))
        cv.rect(x + 44, y + 18, 14, 12, NAVY)
        cv.rect(x + 46, y + 12, 10, 6, WHITE)
        cv.line(x + 51, y + 12, x + 51, y + 18, INK, 1)
    elif kind == "wallst":
        cv.rect(x, y, w, h, (30, 40, 66))
        cv.disc(x + 16, y + 16, 10, WHITE)
        cv.disc(x + 16, y + 16, 8, NAVY)
        cv.line(x + 16, y + 16, x + 16, y + 9, WHITE, 1)
        cv.line(x + 16, y + 16, x + 21, y + 18, WHITE, 1)
        pts = [(x + 34, y + 28), (x + 42, y + 22), (x + 50, y + 24), (x + 58, y + 12)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], (90, 220, 130), 2)
        cv.rect(x + w - 12, y + 8, 8, 24, (120, 130, 150))
    elif kind == "f1":
        cv.rect(x, y, w, h, (20, 24, 34))
        cv.line(x, y + h - 10, x + w, y + h - 10, (200, 200, 200), 2)
        cv.rect(x + 10, y + 16, 34, 7, (200, 30, 30))
        cv.rect(x + 40, y + 12, 10, 11, (200, 30, 30))
        cv.disc(x + 18, y + 25, 4, INK)
        cv.disc(x + 38, y + 25, 4, INK)
        for r in range(3):
            for c in range(3):
                if (r + c) % 2 == 0:
                    cv.rect(x + w - 20 + c * 5, y + 6 + r * 5, 5, 5, WHITE)
    elif kind == "doha":
        cv.rect(x, y, w, h, (238, 228, 205))
        cv.rect(x + 6, y + 14, 10, 20, (120, 130, 150))
        cv.rect(x + 20, y + 6, 12, 28, (90, 110, 140))
        cv.rect(x + 36, y + 16, 10, 18, (150, 140, 120))
        cv.line(x + 52, y + 8, x + 52, y + 26, INK, 1)
        cv.rect(x + 52, y + 8, 10, 6, (140, 30, 40))
        for k in range(4):
            cv.disc(x + 12 + k * 12, y + h - 5, 3, NAVY)
    elif kind == "gaza":
        cv.rect(x, y, w, h, (120, 130, 150))
        for k in range(3):
            tx = x + 6 + k * 20
            cv.poly([(tx, y + 26), (tx + 9, y + 12), (tx + 18, y + 26)], (235, 225, 200))
            cv.line(tx + 9, y + 12, tx + 9, y + 26, (150, 140, 120), 1)
        cv.rect(x, y + 26, w, h - 26, (70, 110, 160))
        for k in range(5):
            cv.line(x + 8 + k * 13, y + 2, x + 6 + k * 13, y + 10, WHITE, 1)
    elif kind == "chess":
        cv.rect(x, y, w, h, (240, 234, 220))
        for r in range(4):
            for c in range(4):
                if (r + c) % 2 == 0:
                    cv.rect(x + 6 + c * 9, y + 4 + r * 9, 9, 9, INK)
                else:
                    cv.rect(x + 6 + c * 9, y + 4 + r * 9, 9, 9, WHITE)
        cv.disc(x + 52, y + 12, 9, WHITE)
        cv.disc(x + 52, y + 12, 7, NAVY)
        cv.line(x + 52, y + 12, x + 52, y + 6, WHITE, 1)
        cv.line(x + 52, y + 12, x + 57, y + 14, WHITE, 1)
        draw_text(cv, x + 44, y + 22, "5.5-3.5", 8, INK, "bold")
    elif kind == "georgia":
        cv.rect(x, y, w, h, (24, 60, 34))
        cv.ellipse(x + 12, y + 16, 22, 12, (140, 60, 30))
        cv.line(x + 20, y + 16, x + 44, y + 16, WHITE, 1)
        cv.rect(x + w - 26, y + 6, 20, 14, INK)
        draw_text(cv, x + w - 4, y + 8, "34-17", 8, (255, 220, 90), "bold", align="right")
        cv.line(x, y + h - 6, x + w, y + h - 6, WHITE, 1)


# ---------------------------------------------------------------- map
CONTINENTS = [
    # North America (lon, lat)
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73), (-55, 60),
     (-60, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-117, 32), (-125, 40), (-125, 49), (-150, 60), (-168, 66)],
    # South America
    [(-80, 10), (-62, 10), (-50, 5), (-35, -8), (-40, -20), (-48, -28),
     (-58, -35), (-65, -45), (-70, -54), (-73, -40), (-70, -20), (-80, 0),
     (-80, 10)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (43, 12),
     (51, 11), (40, -5), (40, -18), (32, -29), (18, -35), (12, -18),
     (9, -1), (-8, 4), (-17, 15)],
    # Eurasia
    [(-10, 36), (-9, 43), (0, 48), (5, 58), (10, 57), (18, 56), (20, 54),
     (28, 60), (30, 70), (50, 68), (70, 72), (100, 76), (130, 72),
     (160, 66), (178, 65), (160, 60), (142, 50), (140, 40), (130, 33),
     (122, 30), (110, 20), (105, 8), (100, 6), (90, 22), (80, 8),
     (72, 20), (60, 25), (52, 26), (44, 29), (35, 36), (30, 36),
     (22, 40), (18, 40), (10, 44), (0, 40), (-10, 36)],
    # Australia
    [(114, -22), (114, -32), (124, -33), (134, -32), (140, -38), (150, -37),
     (153, -27), (146, -19), (142, -11), (132, -12), (122, -14), (114, -22)],
]


def lonlat_to_xy(lon, lat, x, y, w, h):
    px = x + (lon + 180.0) / 360.0 * w
    py = y + (90.0 - lat) / 180.0 * h
    return int(px), int(py)


PINS = [
    (1, 56, 26), (2, 35, 31), (3, -16, 13), (4, 138, 35), (5, -28, 38),
    (6, 116, 40), (7, 35.5, 33.9), (8, 77, 28), (9, -74, 40.7),
    (10, 54, 24), (11, 51.5, 25.3), (12, 34.5, 31.5), (13, 104, 1.3),
    (14, -84, 33.7),
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (178, 208, 228))
    cv.border(x, y, w, h, INK, 1)
    for cont in CONTINENTS:
        pts = [lonlat_to_xy(lon, lat, x + 4, y + 4, w - 8, h - 8) for lon, lat in cont]
        cv.poly(pts, (214, 198, 150))
    # graticule
    for lon in range(-150, 181, 30):
        gx, _ = lonlat_to_xy(lon, 0, x, y, w, h)
        cv.line(gx, y, gx, y + h, (255, 255, 255), 1)
    for n, lon, lat in PINS:
        px, py = lonlat_to_xy(lon, lat, x, y, w, h)
        cv.disc(px, py, 8, RED)
        cv.disc(px, py, 8, RED)
        draw_text(cv, px, py - 6, str(n), 10, WHITE, "bold", align="center")
    # inset zoom: Middle East
    ix, iy, iw, ih = x + w - 148, y + h - 52, 140, 46
    cv.rect(ix, iy, iw, ih, (200, 222, 238))
    cv.border(ix, iy, iw, ih, RED, 2)
    draw_text(cv, ix + 4, iy + 2, "MIDDLE EAST ZOOM", 7, RED, "bold")
    for n, fx, fy in [(1, 118, 26), (2, 40, 24), (7, 58, 34),
                       (10, 100, 38), (11, 88, 30), (12, 38, 40)]:
        px = ix + 8 + int(fx / 140.0 * (iw - 16))
        py = iy + 14 + int(fy / 46.0 * (ih - 18))
        cv.disc(px, py, 6, RED)
        draw_text(cv, px, py - 5, str(n), 8, WHITE, "bold", align="center")


# ---------------------------------------------------------------- content
BIG = [
    ("HORMUZ", "Iran says five oil tankers are on fire in Hormuz",
     "IRGC navy says the ships ran crude on 'unauthorised routes'. "
     "Indian tanker MT Desh Viraat hit off Fujairah; all crew safe.",
     "A fifth of the world's oil moves through the strait.",
     "CLAIM", "IRGC via Al Jazeera, AP", scene_hormuz),
    ("ISRAEL", "Eisenkot's midnight deadline to form a government",
     "Six of Bennett's MKs join his Yashar: 27 seats, level with Likud. "
     "He must show the president a coalition.",
     "A deal could end Netanyahu's long rule.",
     "DEADLINE", "Times of India, Al Jazeera", scene_israel),
    ("GAMBIA", "Gambia counts its marbles: result due tonight",
     "One marble per voter, dropped in a drum per candidate. "
     "Barrow 55.6% with 21 of 53 counted by 08:27 GMT; Darboe 27.9%.",
     "A Barrow win means 15 years in power.",
     "COUNTING", "IEC, DW", scene_gambia),
    ("JAPAN", "M5.7 quake shakes central Japan, 22 hurt",
     "The 01:04 JST tremor struck western Shizuoka at 40 km deep. "
     "Windows shattered, trains slowed; no tsunami, no deaths.",
     "Shinkansen slowed; no tsunami warning issued.",
     "OFFICIAL", "JMA via Mainichi", scene_japan),
]

SMALL = [
    (5, "AZORES", "Floods sweep cars through Azores streets",
     "Torrential rain swamps Sao Miguel: five hurt, cars swept "
     "down streets in videos shared overnight.",
     "CONFIRMED", "Al Jazeera 00:21 UTC", "azores"),
    (6, "CHINA SPACE", "US: China space-weapon test 'brazen'",
     "Satellite fired at a missile in a test.",
     "OFFICIAL", "NYT, Reuters", "space"),
    (7, "BEIRUT", "Hezbollah backers protest in Beirut",
     "Fury at weapons case sent to Lebanon's top court; roads blocked.",
     "REPORTED", "Al Jazeera", "beirut"),
    (8, "INDIA", "India: 7 states ratify women's quota",
     "132nd Amendment links seat delimitation to a women's quota.",
     "SCHEDULED", "—", "india"),
    (9, "WALL STREET", "Wall Street goes 23 hours a day",
     "Nasdaq and NYSE Arca start 23-hours-a-day trading tonight, so Asia "
     "can trade US shares by day.",
     "OFFICIAL", "Nasdaq, NYSE", "wallst"),
    (10, "F1", "Hadjar on pole for the F1 season finale",
     "Isack Hadjar starts from his first pole; McLaren's Piastri 5th.",
     "TODAY 13:00", "Formula 1, Reuters", "f1"),
    (11, "DOHA", "Doha Forum closes Sunday",
     "24th forum ends today: 6,750 participants from 126 countries.",
     "TODAY", "Doha Forum, CCTV", "doha"),
    (12, "GAZA", "Storms flood tent camps; 220,000 displaced",
     "Third storm wave swamps tent camps; 103,000 tents damaged.",
     "CONFIRMED", "Gaza media office, UN", "gaza"),
    (13, "CHESS", "Gukesh must win Game 10",
     "Sindarov leads 5.5-3.5 after nine. Gukesh has White at 14:00 UTC; "
     "first to 7.5 takes the crown.",
     "TODAY 14:00", "FIDE, Chess.com", "chess"),
    (14, "GEORGIA", "Georgia take 3rd SEC title in row",
     "No. 1 Georgia beats No. 3 Texas 34-17.",
     "CONFIRMED", "NYT", "georgia"),
]

ALSO_ON = [
    "15 Snooker: UK final, Trump v Wu Yize (BBC)",
    "16 SpaceX to fly 32 OneWeb satellites",
    "17 EBRD chief: anti-graft drive progressing (ST)",
    "18 Finland: Independence Day, 109 years (Yle)",
    "19 Spain: Constitution Day observed",
    "20 Brazil: Bolsonaro out of hospital (AP)",
    "21 Uganda: bus-taxi crash kills 10, Kassanda",
    "22 France: to halve Russian tourist visas, 2027",
    "23 Australia: surfer, 20s, killed by shark, NSW",
    "24 CIA chief: Iran to lose all oil income (ST)",
    "25 NFL: Purdy to start as 49ers visit Giants",
    "26 New York: march for slain chef Liang Jiejun",
    "27 West Bank: Ahmad Abu Salf, 18, killed",
    "28 Sudan: army vows to respect UN, aid sites (AA)",
    "29 Ethiopia: secession reform ratified (ENA)",
    "30 Nigeria: 30+ killed in Plateau (ST)",
    "31 Singapore: StanChart online banking outage",
    "32 Crypto: Bitcoin sinks to $43,445 (CoinDesk)",
    "33 Markets: Aramco cuts crude prices for Asia",
    "34 UK: MPs weigh banning smart glasses",
]

UTC_ITEMS = ("00:01 IRGC tanker claim · 00:21 Azores floods · 00:42 Eisenkot +6 MKs · "
             "01:04 Japan quake · 13:00 F1 lights out · 14:00 Chess G10 · "
             "22:00 Israel mandate ends · TONIGHT Gambia result")

NUMBERS = [
    ("5", "tankers ablaze"),
    ("22", "injured, Japan quake"),
    ("48/61", "Eisenkot seats"),
    ("55.6%", "Barrow share"),
    ("227,642", "Cyprus voters"),
    ("58", "F1 laps"),
]

DATE_CHECK = ("DATE CHECK - LEFT OUT, NOT 6 DECEMBER: Fort Hood firing-squad execution "
              "(Sat 5 Dec) · Reko Diq mine attack, 8 killed (Sat 5 Dec) · Fujian tunnel "
              "fire, 26 dead (Fri 4 Dec) · F-16 down near Hormuz (Fri 4 Dec) · Waltz named "
              "press secretary (Fri 4 Dec) · Gambia voted (Sat 5 Dec - the count is Sunday) · "
              "Alaska M7.4 quake (Sat 5 Dec) · Machado convoy stoned (Sat 5 Dec).")


def chip(cv, x, y, text, col=NAVY):
    w = int(text_width(text, 9, "bold")) + 12
    cv.rect(x, y, w, 14, col)
    draw_text(cv, x + 6, y + 2, text, 9, WHITE, "bold")
    return w


def big_card(cv, x, y, w, h, region, headline, body, why, chip_text, source, scene):
    cv.rect(x, y, w, h, WHITE)
    cv.border(x, y, w, h, INK, 1)
    scene(cv, x + 1, y + 1, 176, h - 2)
    cv.line(x + 177, y, x + 177, y + h, INK, 1)
    tx = x + 186
    tw = w - 196
    draw_text(cv, tx, y + 8, region, 10, RED, "bold")
    hl = wrap_text(headline, 15, tw, "bold")
    yy = draw_lines(cv, tx, y + 22, hl[:2], 15, INK, "bold", leading=17)
    yy += 4
    bl = wrap_text(body, 10, tw)
    yy = draw_lines(cv, tx, yy, bl[:3], 10, (50, 48, 44), leading=13)
    yy += 3
    wl = wrap_text("WHY IT MATTERS: " + why, 10, tw, "bold")
    yy = draw_lines(cv, tx, yy, wl[:2], 10, NAVY, "bold", leading=13)
    cw = chip(cv, tx, y + h - 20, chip_text, RED if chip_text in ("CLAIM", "DEADLINE") else NAVY)
    draw_text(cv, tx + cw + 8, y + h - 18, source, 9, GREY)


def small_card(cv, x, y, w, h, num, region, headline, body, chip_text, source, kind):
    cv.rect(x, y, w, h, WHITE)
    cv.border(x, y, w, h, INK, 1)
    small_scene(cv, x + 1, y + 1, w - 2, 28, kind)
    ty = y + 31
    draw_text(cv, x + 6, ty, str(num) + "  " + region, 9, RED, "bold")
    hl = wrap_text(headline, 10, w - 12, "bold")
    yy = draw_lines(cv, x + 6, ty + 10, hl[:2], 10, INK, "bold", leading=11)
    bl = wrap_text(body, 8, w - 12)
    draw_lines(cv, x + 6, yy + 1, bl[:2], 8, (50, 48, 44), leading=10)
    chip(cv, x + 6, y + h - 15, chip_text, RED if chip_text == "CONFIRMED" else NAVY)
    sw = text_width(source, 8)
    draw_text(cv, x + w - 6 - sw, y + h - 13, source, 8, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    # top bar
    cv.rect(0, 0, W, 18, NAVY)
    draw_text(cv, W // 2, 4, "THE WORLD ON ONE PAGE · EVERY ITEM DATED · NEWS OF SUNDAY, IN ANY TIME ZONE",
              9, WHITE, "bold", align="center")
    # masthead
    draw_text(cv, 16, 30, "Sunday 6 December 2026", 32, INK, "bold")
    badge = "DATED STORIES 34 · 6 CONTINENTS · 13 FIELDS"
    bw = int(text_width(badge, 11, "bold")) + 20
    cv.rect(W - 16 - bw, 30, bw, 24, WHITE)
    cv.border(W - 16 - bw, 30, bw, 24, RED, 2)
    draw_text(cv, W - 16 - bw + 10, 36, badge, 11, RED, "bold")
    # subline
    draw_text(cv, W // 2, 70,
              "Hormuz tankers ablaze · Eisenkot's midnight deadline · Gambia counts its marbles · Japan quake injures 22",
              12, (60, 58, 52), align="center")
    # UTC strip
    cv.rect(8, 88, W - 16, 24, NAVY_D)
    draw_text(cv, 16, 94, "SUNDAY IN UTC", 10, (255, 220, 90), "bold")
    draw_text(cv, 128, 94, UTC_ITEMS, 9, WHITE)
    # day in numbers
    cv.rect(8, 116, W - 16, 40, WHITE)
    cv.border(8, 116, W - 16, 40, INK, 1)
    cw = (W - 16) / 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = 8 + cw * i
        draw_text(cv, int(cx + cw / 2), 120, num, 19, NAVY, "bold", align="center")
        draw_text(cv, int(cx + cw / 2), 141, label, 9, GREY, align="center")
        if i:
            cv.line(int(cx), 120, int(cx), 152, LGREY, 1)
    # big cards 2x2
    for i, (region, headline, body, why, ch, src, scene) in enumerate(BIG):
        bx = 8 + (i % 2) * 508
        by = 160 + (i // 2) * 188
        big_card(cv, bx, by, 500, 184, region, headline, body, why, ch, src, scene)
    # small cards 5x2
    for i, (num, region, headline, body, ch, src, kind) in enumerate(SMALL):
        sx = 8 + (i % 5) * 202
        sy = 534 + (i // 5) * 100
        small_card(cv, sx, sy, 194, 100, num, region, headline, body, ch, src, kind)
    # map + also on
    draw_text(cv, 8, 738, "WHERE SUNDAY HAPPENED - pins = story nos.", 11, INK, "bold")
    draw_map(cv, 8, 754, 552, 130)
    draw_text(cv, 568, 738, "ALSO ON SUNDAY 6 DECEMBER - 20 MORE", 11, INK, "bold")
    cv.rect(568, 754, 448, 130, WHITE)
    cv.border(568, 754, 448, 130, INK, 1)
    for i, item in enumerate(ALSO_ON):
        col = i % 2
        row = i // 2
        ix = 574 + col * 222
        iy = 758 + row * 12
        txt = item
        while text_width(txt, 8, "regular") > 216 and len(txt) > 10:
            txt = txt[:-3] + ".."
        draw_text(cv, ix, iy, txt, 8, INK)
    # date check
    cv.rect(8, 892, W - 16, 58, (255, 240, 238))
    cv.border(8, 892, W - 16, 58, RED, 2)
    dl = wrap_text(DATE_CHECK, 10, W - 40, "bold")
    draw_lines(cv, 16, 898, dl[:3], 10, RED_D, "bold", leading=13)
    # footer
    cv.hline(8, 958, W - 16, (150, 146, 134), 1)
    draw_text(cv, W // 2, 964,
              "Every story above happened, was first reported, or is scheduled on Sunday 6 December 2026 (any time zone). Times are UTC.",
              9, (60, 58, 52), align="center")
    draw_text(cv, W // 2, 978,
              "Sources: Al Jazeera, BBC, Reuters, AP, JMA, FIDE, Formula 1, IEC, Nasdaq. All drawings are original vector art made in code - no photos.",
              9, (60, 58, 52), align="center")
    return cv


def main():
    os.makedirs("/output", exist_ok=True)
    cv = build()
    size = write_png(cv, "/output/entry.png")
    print("wrote /output/entry.png", size, "bytes")


if __name__ == "__main__":
    main()
