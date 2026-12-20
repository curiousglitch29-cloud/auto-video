"""Animated mini-scenes (planets, clock, brain, phone ...) drawn with the Cv helper from make_video.py.

draw_scene(cv, name, cx, cy, r, t, pal) draws inside a circle of radius r around (cx, cy).
"""
import math
import random

INK = (40, 28, 24)
DARK = {"planets", "earth_moon", "blackhole", "stars", "rocket"}


def _star4(cv, x, y, rr, fill=(255, 226, 90), ow=0):
    cv.poly([(x, y - rr), (x + rr * 0.28, y - rr * 0.28), (x + rr, y), (x + rr * 0.28, y + rr * 0.28),
             (x, y + rr), (x - rr * 0.28, y + rr * 0.28), (x - rr, y), (x - rr * 0.28, y - rr * 0.28)], fill, ow=ow)


def planets(cv, cx, cy, r, t, pal):
    cv.ell(cx, cy, 0.28 * r * (1 + 0.04 * math.sin(t * 4)), 0.28 * r * (1 + 0.04 * math.sin(t * 4)), (255, 160, 50), ow=0)
    cv.ell(cx, cy, 0.21 * r, 0.21 * r, (255, 212, 70), ow=5)
    for R, rad, col, sp in ((0.44, 0.05, (120, 175, 255), 1.7), (0.64, 0.065, (255, 140, 95), 1.0),
                            (0.84, 0.055, (205, 165, 255), 0.6)):
        cv.arc(cx, cy, R * r, R * r, 0, 360, 2.5, (90, 100, 160))
        a = t * sp + R * 6
        cv.ell(cx + R * r * math.cos(a), cy + R * r * math.sin(a), rad * r, rad * r, col, ow=4)


def earth_moon(cv, cx, cy, r, t, pal):
    cv.arc(cx, cy, 0.72 * r, 0.72 * r, 0, 360, 2.5, (90, 100, 160))
    cv.ell(cx, cy, 0.32 * r, 0.32 * r, (70, 150, 240), ow=6)
    cv.ell(cx - 0.09 * r, cy - 0.06 * r, 0.1 * r, 0.07 * r, (95, 205, 115), ow=0)
    cv.ell(cx + 0.1 * r, cy + 0.09 * r, 0.11 * r, 0.06 * r, (95, 205, 115), ow=0)
    a = t * 1.3
    mx, my = cx + 0.72 * r * math.cos(a), cy + 0.72 * r * math.sin(a)
    cv.ell(mx, my, 0.1 * r, 0.1 * r, (215, 215, 225), ow=4)
    cv.ell(mx - 0.03 * r, my - 0.02 * r, 0.025 * r, 0.025 * r, (170, 170, 185), ow=0)


def clock(cv, cx, cy, r, t, pal):
    cv.ell(cx, cy, 0.86 * r, 0.86 * r, (255, 255, 255), ow=9)
    for i in range(12):
        a = i * math.pi / 6
        cv.line([(cx + 0.7 * r * math.cos(a), cy + 0.7 * r * math.sin(a)),
                 (cx + 0.78 * r * math.cos(a), cy + 0.78 * r * math.sin(a))], 6)
    ah, am = t * 0.25 - math.pi / 2, t * 3.0 - math.pi / 2
    cv.line([(cx, cy), (cx + 0.38 * r * math.cos(ah), cy + 0.38 * r * math.sin(ah))], 11)
    cv.line([(cx, cy), (cx + 0.6 * r * math.cos(am), cy + 0.6 * r * math.sin(am))], 8, pal[4])
    cv.ell(cx, cy, 0.07 * r, 0.07 * r, INK, ow=0)


def brain(cv, cx, cy, r, t, pal):
    for k in range(2):
        p = (t * 0.8 + k * 0.5) % 1
        rr = (0.55 + 0.35 * p) * r
        cv.arc(cx, cy, rr, rr * 0.88, 0, 360, max(2, 6 * (1 - p)), (255, 190, 60))
    for sg in (-1, 1):
        cv.ell(cx + sg * 0.2 * r, cy, 0.38 * r, 0.42 * r, (255, 168, 190), ow=7)
    cv.line([(cx, cy - 0.4 * r), (cx, cy + 0.4 * r)], 5, (220, 110, 140))
    for sg in (-1, 1):
        cv.arc(cx + sg * 0.3 * r, cy - 0.12 * r, 0.16 * r, 0.12 * r, 190, 350, 5, (220, 110, 140))
        cv.arc(cx + sg * 0.3 * r, cy + 0.14 * r, 0.16 * r, 0.12 * r, 10, 170, 5, (220, 110, 140))
    for k in range(3):
        a = t * 1.5 + k * 2.1
        _star4(cv, cx + 0.75 * r * math.cos(a), cy + 0.62 * r * math.sin(a), 0.09 * r * (1 + 0.3 * math.sin(t * 6 + k)))


def phone(cv, cx, cy, r, t, pal, scroll=False):
    ox = 0 if scroll else math.sin(t * 38) * 0.018 * r
    cv.rrect(cx - 0.4 * r + ox, cy - 0.78 * r, cx + 0.4 * r + ox, cy + 0.78 * r, 0.1 * r, (50, 56, 92), ow=7)
    x0, y0, x1, y1 = cx - 0.34 * r + ox, cy - 0.68 * r, cx + 0.34 * r + ox, cy + 0.68 * r
    cv.rrect(x0, y0, x1, y1, 0.06 * r, (232, 242, 255), ow=0)
    if scroll:
        cols = [pal[4], (255, 205, 80), (110, 200, 150), (200, 150, 250), (255, 130, 130)]
        step = 0.42 * r
        off = (t * 0.7 * r) % step
        for i in range(-1, 5):
            y = y0 - step + i * step + off + step
            top, bot = max(y, y0 + 0.02 * r), min(y + 0.34 * r, y1 - 0.02 * r)
            if bot - top > 0.05 * r:
                cv.rrect(x0 + 0.04 * r, top, x1 - 0.04 * r, bot, 0.04 * r, cols[i % 5], ow=3)
    else:
        cv.text("!", cx + ox, cy, r * 0.9, pal[4], sw=7)
        for sg in (-1, 1):
            for k in range(2):
                cv.arc(cx + sg * (0.55 + 0.12 * k) * r, cy, 0.1 * r, 0.3 * r, 120 if sg < 0 else -60, 240 if sg < 0 else 60, 6)
        pr = 0.17 * r * (1 + 0.15 * math.sin(t * 9))
        cv.ell(cx + 0.38 * r + ox, cy - 0.66 * r, pr, pr, (235, 60, 70), ow=5)
        cv.text("1", cx + 0.38 * r + ox, cy - 0.66 * r, r * 0.2, (255, 255, 255))


def scroll(cv, cx, cy, r, t, pal):
    phone(cv, cx, cy, r, t, pal, scroll=True)


def eye(cv, cx, cy, r, t, pal):
    ph = t % 2.8
    k = 1.0 if ph < 2.55 else max(0.06, 1 - math.sin((ph - 2.55) / 0.25 * math.pi))
    cv.ell(cx, cy, 0.88 * r, 0.5 * r * k, (255, 255, 255), ow=9)
    if k > 0.35:
        ox, oy = math.sin(t * 1.7) * 0.24 * r, math.sin(t * 1.1) * 0.05 * r
        cv.ell(cx + ox, cy + oy, 0.3 * r, 0.3 * r * min(1, k * 1.2), (70, 140, 230), ow=6)
        cv.ell(cx + ox, cy + oy, 0.14 * r, 0.14 * r * min(1, k * 1.2), INK, ow=0)
        cv.ell(cx + ox - 0.06 * r, cy + oy - 0.07 * r, 0.05 * r, 0.05 * r, (255, 255, 255), ow=0)


def blackhole(cv, cx, cy, r, t, pal):
    rnd = random.Random(5)
    for _ in range(24):
        x, y = cx + rnd.uniform(-0.9, 0.9) * r, cy + rnd.uniform(-0.9, 0.9) * r
        if (x - cx) ** 2 + (y - cy) ** 2 < (0.88 * r) ** 2:
            cv.ell(x, y, 3, 3, (255, 255, 255), ow=0)
    cv.ell(cx, cy, 0.52 * r, 0.52 * r, (255, 150, 50), ow=0)
    cv.ell(cx, cy, 0.42 * r, 0.42 * r, (255, 230, 150), ow=0)
    for i in range(42):
        a = i * 0.55 + t * 2.4
        rr = (1 - ((i / 42 + t * 0.18) % 1)) * 0.92
        x, y = cx + rr * r * math.cos(a), cy + rr * r * math.sin(a) * 0.62
        cv.ell(x, y, (0.015 + 0.03 * rr) * r, (0.015 + 0.03 * rr) * r, (255, 190 + int(60 * (1 - rr)), 100), ow=0)
    cv.ell(cx, cy, 0.34 * r, 0.34 * r, (0, 0, 0), ow=4, out=(255, 255, 255))


def rocket(cv, cx, cy, r, t, pal):
    for i in range(8):
        x = cx + (i - 3.5) * 0.22 * r
        y = cy + (((t * 1.4 + i * 0.37) % 1) * 1.6 - 0.8) * r
        if abs(y - cy) < 0.85 * r:
            cv.line([(x, y), (x, y + 0.18 * r)], 4, (190, 200, 255))
    cy = cy + math.sin(t * 3) * 0.03 * r
    fl = 0.3 + 0.1 * math.sin(t * 30)
    cv.poly([(cx - 0.13 * r, cy + 0.38 * r), (cx + 0.13 * r, cy + 0.38 * r), (cx, cy + (0.38 + fl) * r)], (255, 150, 40))
    cv.poly([(cx - 0.07 * r, cy + 0.38 * r), (cx + 0.07 * r, cy + 0.38 * r), (cx, cy + (0.38 + fl * 0.6) * r)], (255, 230, 100))
    for sg in (-1, 1):
        cv.poly([(cx + sg * 0.18 * r, cy + 0.1 * r), (cx + sg * 0.4 * r, cy + 0.42 * r), (cx + sg * 0.18 * r, cy + 0.36 * r)],
                (235, 70, 80), ow=6)
    cv.rrect(cx - 0.2 * r, cy - 0.3 * r, cx + 0.2 * r, cy + 0.4 * r, 0.08 * r, (255, 255, 255), ow=7)
    cv.poly([(cx, cy - 0.75 * r), (cx - 0.2 * r, cy - 0.28 * r), (cx + 0.2 * r, cy - 0.28 * r)], (235, 70, 80), ow=7)
    cv.ell(cx, cy - 0.05 * r, 0.09 * r, 0.09 * r, (120, 190, 250), ow=5)


def stars(cv, cx, cy, r, t, pal):
    rnd = random.Random(11)
    for i in range(40):
        a = rnd.uniform(0, 2 * math.pi)
        p = (t * 0.25 + i / 40) % 1
        d = p * 0.95 * r
        sz = (0.012 + 0.06 * p) * r
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        if i % 4 == 0:
            _star4(cv, x, y, sz * 1.8)
        else:
            cv.ell(x, y, sz, sz, (255, 255, 255), ow=0)
    _star4(cv, cx, cy, 0.14 * r * (1 + 0.2 * math.sin(t * 5)), (255, 240, 150))


def bars(cv, cx, cy, r, t, pal):
    hs = (0.35, 0.55, 0.8, 1.1)
    base = cy + 0.62 * r
    cv.line([(cx - 0.75 * r, base), (cx + 0.75 * r, base)], 7)
    for i, h in enumerate(hs):
        g = max(0.0, min(1.0, t * 1.3 - i * 0.25))
        g = 1 - (1 - g) ** 3
        x = cx + (i - 1.5) * 0.36 * r
        col = pal[4] if i == 3 else (150, 190, 235)
        if g > 0.02:
            cv.rrect(x - 0.13 * r, base - h * 0.9 * r * g, x + 0.13 * r, base, 0.03 * r, col, ow=6)


def globe(cv, cx, cy, r, t, pal):
    R = 0.66 * r
    cv.ell(cx, cy, R, R, (70, 150, 240), ow=8)
    for k in range(3):
        rx = R * abs(math.cos(t * 0.9 + k * math.pi / 3))
        if rx > 3:
            cv.arc(cx, cy, rx, R, 0, 360, 3, (200, 230, 255))
    cv.line([(cx - R, cy), (cx + R, cy)], 3, (200, 230, 255))
    for phi in (0.0, 1.8, 3.6, 5.0):
        ph = phi + t * 0.9
        c = math.cos(ph)
        if c > 0.2:
            cv.ell(cx + R * 0.78 * math.sin(ph), cy + R * 0.2 * math.sin(phi * 3), 0.22 * R * c, 0.2 * R, (95, 205, 115), ow=0)
    cv.arc(cx, cy, R + 0.14 * r, R + 0.14 * r, 200 + (t * 120) % 360, 300 + (t * 120) % 360, 7, pal[4])


def sound(cv, cx, cy, r, t, pal):
    cv.rrect(cx - 0.55 * r, cy - 0.17 * r, cx - 0.3 * r, cy + 0.17 * r, 0.04 * r, (150, 150, 175), ow=6)
    cv.poly([(cx - 0.3 * r, cy - 0.17 * r), (cx - 0.02 * r, cy - 0.45 * r), (cx - 0.02 * r, cy + 0.45 * r),
             (cx - 0.3 * r, cy + 0.17 * r)], (190, 190, 210), ow=6)
    for k in range(3):
        p = (t * 1.4 + k / 3) % 1
        rr = (0.2 + 0.6 * p) * r
        cv.arc(cx - 0.02 * r, cy, rr, rr, -50, 50, max(2, 9 * (1 - p)), pal[4])


def pin(cv, cx, cy, r, t, pal):
    b = abs(math.sin(t * 3)) * 0.14 * r
    for k in range(2):
        p = (t * 0.9 + k * 0.5) % 1
        cv.arc(cx, cy + 0.58 * r, (0.15 + 0.5 * p) * r, (0.05 + 0.16 * p) * r, 0, 360, max(2, 5 * (1 - p)), (120, 130, 170))
    cv.ell(cx, cy + 0.58 * r, 0.2 * r * (1 - b / r), 0.06 * r, (120, 130, 150), ow=0)
    y = cy - 0.12 * r - b
    cv.poly([(cx - 0.27 * r, y + 0.05 * r), (cx + 0.27 * r, y + 0.05 * r), (cx, y + 0.62 * r)], (235, 70, 80), ow=0)
    cv.ell(cx, y - 0.08 * r, 0.3 * r, 0.3 * r, (235, 70, 80), ow=7)
    cv.ell(cx, y - 0.08 * r, 0.11 * r, 0.11 * r, (255, 255, 255), ow=0)


def qstorm(cv, cx, cy, r, t, pal):
    rnd = random.Random(3)
    for i in range(7):
        x = cx + (i - 3) * 0.24 * r + math.sin(t * 2 + i) * 0.06 * r
        y = cy + 0.7 * r - ((t * 0.28 + i / 7) % 1) * 1.5 * r
        sz = (0.28 + 0.2 * rnd.random()) * r
        cv.text("?", x, y, sz, pal[4] if i % 2 else (255, 205, 70), sw=7)


def battery(cv, cx, cy, r, t, pal):
    cv.rrect(cx - 0.62 * r, cy - 0.3 * r, cx + 0.52 * r, cy + 0.3 * r, 0.07 * r, (255, 255, 255), ow=8)
    cv.rrect(cx + 0.52 * r, cy - 0.1 * r, cx + 0.64 * r, cy + 0.1 * r, 0.03 * r, (255, 255, 255), ow=6)
    lvl = 0.55 + 0.35 * math.sin(t * 1.5)
    cv.rrect(cx - 0.56 * r, cy - 0.24 * r, cx - 0.56 * r + 1.02 * r * lvl, cy + 0.24 * r, 0.04 * r,
             (110, 210, 130) if lvl > 0.45 else (255, 190, 60), ow=0)
    cv.poly([(cx + 0.02 * r, cy - 0.26 * r), (cx - 0.16 * r, cy + 0.04 * r), (cx - 0.02 * r, cy + 0.04 * r),
             (cx - 0.08 * r, cy + 0.28 * r), (cx + 0.16 * r, cy - 0.06 * r), (cx + 0.03 * r, cy - 0.06 * r)],
            (255, 226, 70), ow=5)


# ------------------------------------------------------------------ engineering scenes
WATER = (95, 170, 240)
CONCRETE = (190, 190, 200)


def _wave(cv, x0, x1, y, amp, t, col, base, k=7.0, sp=2.0, step=14):
    pts = [(x0, base)]
    x = x0
    while x <= x1:
        pts.append((x, y + amp * math.sin((x - x0) / (x1 - x0) * k + t * sp)))
        x += step
    pts += [(x1, base)]
    cv.poly(pts, col)


def water(cv, cx, cy, r, t, pal):
    base = cy + 0.8 * r
    _wave(cv, cx - 0.8 * r, cx + 0.8 * r, cy + 0.05 * r, 0.05 * r, t, (150, 205, 250), base, sp=2.2)
    _wave(cv, cx - 0.8 * r, cx + 0.8 * r, cy + 0.2 * r, 0.05 * r, t, WATER, base, k=6.0, sp=-2.8)
    bx = cx + math.sin(t * 1.2) * 0.2 * r
    by = cy + 0.0 * r + math.sin(t * 2.2) * 0.03 * r
    cv.poly([(bx - 0.22 * r, by - 0.12 * r), (bx + 0.22 * r, by - 0.12 * r), (bx + 0.14 * r, by + 0.04 * r), (bx - 0.14 * r, by + 0.04 * r)],
            (235, 90, 80), ow=6)
    cv.line([(bx, by - 0.12 * r), (bx, by - 0.42 * r)], 5)
    cv.poly([(bx, by - 0.42 * r), (bx + 0.2 * r, by - 0.2 * r), (bx, by - 0.2 * r)], (255, 255, 255), ow=4)


def bridge(cv, cx, cy, r, t, pal):
    base = cy + 0.8 * r
    _wave(cv, cx - 0.82 * r, cx + 0.82 * r, cy + 0.42 * r, 0.03 * r, t, WATER, base, sp=2.4)
    deck = cy + 0.22 * r
    for sg in (-1, 1):
        x = cx + sg * 0.42 * r
        cv.rrect(x - 0.045 * r, cy - 0.52 * r, x + 0.045 * r, cy + 0.5 * r, 0.01 * r, (235, 90, 70), ow=5)
        cv.rrect(x - 0.07 * r, cy - 0.34 * r, x + 0.07 * r, cy - 0.28 * r, 0.01 * r, (235, 90, 70), ow=4)
    cv.line([(cx - 0.84 * r, deck + 0.02 * r), (cx - 0.42 * r, cy - 0.5 * r)], 5)
    cv.line([(cx + 0.42 * r, cy - 0.5 * r), (cx + 0.84 * r, deck + 0.02 * r)], 5)
    pts = []
    for i in range(0, 21):
        u = -1 + i / 10
        pts.append((cx + u * 0.42 * r, cy - 0.5 * r + (1 - u * u) * 0.66 * r * 0.88))
    cv.line(pts, 5)
    for i in range(1, 20):
        px, py = pts[i]
        cv.line([(px, py), (px, deck)], 2.5, (120, 120, 130))
    cv.rrect(cx - 0.84 * r, deck, cx + 0.84 * r, deck + 0.06 * r, 0.01 * r, (90, 90, 100), ow=5)
    carx = cx + (((t * 0.35) % 1) * 1.5 - 0.75) * r
    cv.rrect(carx - 0.07 * r, deck - 0.07 * r, carx + 0.07 * r, deck, 0.02 * r, (255, 210, 60), ow=4)


def dam(cv, cx, cy, r, t, pal):
    base = cy + 0.75 * r
    cv.rrect(cx - 0.8 * r, cy - 0.3 * r, cx - 0.15 * r, base, 0, WATER, ow=0)
    _wave(cv, cx - 0.8 * r, cx - 0.15 * r, cy - 0.3 * r, 0.025 * r, t, (150, 205, 250), cy - 0.2 * r, k=5, sp=2.5, step=10)
    cv.poly([(cx - 0.18 * r, cy - 0.5 * r), (cx + 0.1 * r, cy - 0.5 * r), (cx + 0.38 * r, base), (cx - 0.18 * r, base)], CONCRETE, ow=7)
    for i in range(1, 4):
        y = cy - 0.5 * r + i * 0.31 * r
        cv.line([(cx - 0.18 * r + i * 0.02 * r, y), (cx + 0.1 * r + i * 0.09 * r, y)], 2.5, (140, 140, 155))
    for i in range(6):
        p = (t * 1.2 + i * 0.17) % 1
        x = cx + 0.1 * r + p * 0.55 * r
        y = cy + 0.55 * r + (p * p) * 0.15 * r
        cv.ell(x, y, 0.025 * r, 0.025 * r, (150, 205, 250), ow=0)
    cv.line([(cx - 0.15 * r, cy - 0.5 * r), (cx - 0.15 * r, cy - 0.3 * r)], 3, (60, 60, 70))
    for i in range(3):
        a = 0.12 * r
        cv.line([(cx - 0.62 * r + i * 0.15 * r, cy - 0.12 * r), (cx - 0.35 * r + i * 0.1 * r, cy - 0.12 * r)], 3, (255, 255, 255))


def building(cv, cx, cy, r, t, pal):
    sw = math.sin(t * 2.0) * 0.045 * r
    base = cy + 0.8 * r
    cv.line([(cx - 0.8 * r, base), (cx + 0.8 * r, base)], 6)
    top = cy - 0.55 * r
    def X(y, x):
        k = (base - y) / (base - top)
        return x + sw * k * k
    for idx, (hw, tp, col) in enumerate(((0.3, 0.1, (150, 190, 235)), (0.18, 0.5, (190, 215, 250)))):
        y0 = cy - 0.5 * r + (0.0 if idx == 0 else -0.3 * r) if idx == 0 else cy - 0.8 * r
        y0 = (cy - 0.55 * r) if idx == 0 else (cy - 0.85 * r)
        pts = [(X(base, cx - hw * r), base), (X(base, cx + hw * r), base), (X(y0, cx + hw * r * 0.7), y0), (X(y0, cx - hw * r * 0.7), y0)]
        if idx == 0:
            cv.poly(pts, col, ow=7)
            for row in range(7):
                yy = base - (row + 0.7) * (base - y0) / 7.6
                for c in range(-2, 3):
                    wx = X(yy, cx + c * 0.1 * r)
                    on = ((row * 3 + c + int(t * 1.5)) % 4 != 0)
                    cv.rrect(wx - 0.035 * r, yy - 0.03 * r, wx + 0.035 * r, yy + 0.03 * r, 0, (255, 235, 130) if on else (110, 140, 190), ow=0)
    ax = X(cy - 0.55 * r, cx)
    cv.line([(ax, cy - 0.55 * r), (X(cy - 0.9 * r, cx), cy - 0.9 * r)], 5)


def gear(cv, cx, cy, r, t, pal):
    def one(gx, gy, gr, teeth, ang, col):
        pts = []
        for i in range(teeth * 2):
            a = ang + i * math.pi / teeth
            rr = gr if i % 2 == 0 else gr * 0.8
            pts += [(gx + rr * math.cos(a - 0.5 * math.pi / teeth * 0.9), gy + rr * math.sin(a - 0.5 * math.pi / teeth * 0.9)),
                    (gx + rr * math.cos(a + 0.5 * math.pi / teeth * 0.9), gy + rr * math.sin(a + 0.5 * math.pi / teeth * 0.9))]
        cv.poly(pts, col, ow=6)
        cv.ell(gx, gy, gr * 0.28, gr * 0.28, (255, 255, 255), ow=5)
    one(cx - 0.3 * r, cy + 0.05 * r, 0.5 * r, 10, t * 1.1, (150, 190, 235))
    one(cx + 0.38 * r, cy - 0.2 * r, 0.36 * r, 7, -t * 1.1 * 10 / 7 + 0.2, (255, 190, 90))


def tunnel(cv, cx, cy, r, t, pal):
    cv.rrect(cx - 0.8 * r, cy - 0.8 * r, cx + 0.8 * r, cy + 0.8 * r, 0.05 * r, (110, 100, 105), ow=0)
    for i in range(7, -1, -1):
        p = ((t * 0.5 + i / 8.0) % 1.0)
        s = 0.12 + 0.88 * p * p
        col = tuple(int(60 + 140 * (1 - p) * 0.4 + 40 * p) for _ in range(3))
        cv.ell(cx, cy + 0.2 * r * s, 0.62 * r * s, 0.62 * r * s, (min(255, 70 + int(130 * p)),) * 3, ow=max(2, int(5 * s)))
    cv.ell(cx, cy + 0.04 * r, 0.1 * r, 0.1 * r, (255, 245, 170), ow=0)
    cv.line([(cx - 0.45 * r, cy + 0.7 * r), (cx - 0.07 * r, cy + 0.26 * r)], 4, (250, 250, 250))
    cv.line([(cx + 0.45 * r, cy + 0.7 * r), (cx + 0.07 * r, cy + 0.26 * r)], 4, (250, 250, 250))


def rails(cv, cx, cy, r, t, pal):
    hz = cy - 0.35 * r
    cv.rrect(cx - 0.85 * r, hz, cx + 0.85 * r, cy + 0.85 * r, 0, (205, 180, 140), ow=0)
    for i in range(8):
        p = (t * 0.9 + i / 8.0) % 1.0
        y = hz + (p ** 1.8) * (cy + 0.85 * r - hz)
        w = 0.1 * r + 0.6 * r * p
        cv.line([(cx - w * 1.15, y), (cx + w * 1.15, y)], max(3, int(11 * p)), (125, 85, 55))
    cv.line([(cx - 0.05 * r, hz), (cx - 0.55 * r, cy + 0.85 * r)], 7, (90, 95, 110))
    cv.line([(cx + 0.05 * r, hz), (cx + 0.55 * r, cy + 0.85 * r)], 7, (90, 95, 110))


def lift(cv, cx, cy, r, t, pal):
    cv.rrect(cx - 0.4 * r, cy - 0.85 * r, cx + 0.4 * r, cy + 0.85 * r, 0.02 * r, (210, 215, 225), ow=7)
    y = cy + math.sin(t * 1.6) * 0.38 * r
    cv.line([(cx, cy - 0.85 * r), (cx, y - 0.22 * r)], 5)
    cv.rrect(cx - 0.3 * r, y - 0.22 * r, cx + 0.3 * r, y + 0.22 * r, 0.03 * r, (255, 205, 80), ow=6)
    cv.line([(cx, y - 0.22 * r), (cx, y + 0.22 * r)], 3)
    cv.ell(cx - 0.1 * r, y - 0.04 * r, 0.05 * r, 0.05 * r, (255, 255, 255), ow=3)
    cv.ell(cx + 0.1 * r, y - 0.04 * r, 0.05 * r, 0.05 * r, (255, 255, 255), ow=3)
    for sg in (-1, 1):
        cv.poly([(cx + sg * 0.4 * r, cy + 0.85 * r), (cx + sg * 0.55 * r, cy + 0.85 * r), (cx + sg * 0.4 * r, cy + 0.7 * r)], (120, 120, 130), ow=4)


def plane(cv, cx, cy, r, t, pal):
    cv.rrect(cx - 0.55 * r, cy - 0.8 * r, cx + 0.55 * r, cy + 0.8 * r, 0.5 * r, (235, 235, 240), ow=8)
    cv.rrect(cx - 0.4 * r, cy - 0.62 * r, cx + 0.4 * r, cy + 0.62 * r, 0.38 * r, (140, 200, 250), ow=6)
    for i in range(3):
        p = (t * 0.4 + i / 3) % 1
        x = cx + 0.45 * r - p * 0.9 * r
        cv.ell(x, cy - 0.2 * r + i * 0.2 * r, 0.14 * r, 0.06 * r, (255, 255, 255), ow=0)
    cv.ell(cx, cy + 0.32 * r, 0.035 * r, 0.035 * r, (60, 60, 70), ow=0)
    cv.ell(cx, cy + 0.32 * r, 0.075 * r * (1 + 0.15 * math.sin(t * 5)), 0.075 * r * (1 + 0.15 * math.sin(t * 5)), (255, 255, 255, 0) if False else (140, 200, 250), ow=2)


def crane(cv, cx, cy, r, t, pal):
    base = cy + 0.8 * r
    cv.line([(cx - 0.8 * r, base), (cx + 0.8 * r, base)], 6)
    cv.rrect(cx - 0.1 * r, cy - 0.5 * r, cx + 0.04 * r, base, 0, (255, 190, 50), ow=5)
    for i in range(6):
        y = cy - 0.5 * r + i * 0.2 * r
        cv.line([(cx - 0.1 * r, y), (cx + 0.04 * r, y + 0.2 * r)], 3, (150, 105, 20))
    cv.rrect(cx - 0.55 * r, cy - 0.62 * r, cx + 0.72 * r, cy - 0.5 * r, 0, (255, 190, 50), ow=5)
    hx = cx - 0.4 * r + math.sin(t * 1.3) * 0.15 * r
    hy = cy - 0.1 * r + math.sin(t * 2.0) * 0.1 * r
    cv.line([(hx, cy - 0.5 * r), (hx, hy)], 4)
    cv.rrect(hx - 0.12 * r, hy, hx + 0.12 * r, hy + 0.1 * r, 0.01 * r, (190, 190, 200), ow=5)
    cv.rrect(cx + 0.5 * r, cy - 0.55 * r, cx + 0.7 * r, cy - 0.4 * r, 0, (140, 140, 150), ow=5)



def quake(cv, cx, cy, r, t, pal):
    sh = math.sin(t * 28) * 0.03 * r
    base = cy + 0.55 * r
    pts = [(cx - 0.85 * r + sh, base)]
    for i in range(1, 12):
        pts.append((cx - 0.85 * r + i * 0.155 * r + sh, base + math.sin(i * 1.9 + t * 20) * 0.04 * r))
    pts += [(cx + 0.85 * r + sh, cy + 0.85 * r), (cx - 0.85 * r + sh, cy + 0.85 * r)]
    cv.poly(pts, (170, 125, 85), ow=6)
    bx = cx - sh * 0.4
    cv.rrect(bx - 0.28 * r, cy - 0.5 * r, bx + 0.28 * r, base, 0.01 * r, (150, 190, 235), ow=7)
    for rw in range(4):
        for c in range(3):
            wx, wy = bx - 0.16 * r + c * 0.16 * r, cy - 0.38 * r + rw * 0.2 * r
            cv.rrect(wx - 0.04 * r, wy - 0.04 * r, wx + 0.04 * r, wy + 0.04 * r, 0, (255, 235, 130), ow=0)
    cv.rrect(bx - 0.4 * r, base - 0.03 * r, bx + 0.4 * r, base + 0.05 * r, 0, (90, 90, 100), ow=4)


def bolt(cv, cx, cy, r, t, pal):
    for sg in (-1, 1):
        x = cx + sg * 0.55 * r
        cv.line([(x, cy + 0.8 * r), (x - sg * 0.05 * r, cy - 0.6 * r)], 7)
        cv.line([(x - 0.2 * r, cy - 0.45 * r), (x + 0.2 * r, cy - 0.45 * r)], 5)
    for k in range(3):
        y = cy - 0.45 * r + k * 0.0
        pts = [(cx - 0.55 * r + i * 0.11 * r, cy - 0.45 * r + 0.18 * r * (1 - ((i - 5) / 5.0) ** 2) + k * 0.0) for i in range(11)]
        cv.line(pts, 3)
        break
    on = int(t * 6) % 2 == 0
    col = (255, 215, 60) if on else (255, 245, 150)
    s = 0.34 * r
    cv.poly([(cx + 0.05 * r, cy - 0.42 * r), (cx - 0.2 * r, cy + 0.05 * r), (cx - 0.02 * r, cy + 0.05 * r),
             (cx - 0.1 * r, cy + 0.5 * r), (cx + 0.2 * r, cy - 0.05 * r), (cx + 0.02 * r, cy - 0.05 * r)], col, ow=6)


def thermo(cv, cx, cy, r, t, pal):
    lvl = 0.35 + 0.35 * (0.5 + 0.5 * math.sin(t * 1.8))
    cv.rrect(cx - 0.12 * r, cy - 0.7 * r, cx + 0.12 * r, cy + 0.38 * r, 0.12 * r, (255, 255, 255), ow=7)
    cv.ell(cx, cy + 0.5 * r, 0.24 * r, 0.24 * r, (235, 70, 70), ow=7)
    cv.rrect(cx - 0.05 * r, cy + 0.4 * r - lvl * 1.0 * r, cx + 0.05 * r, cy + 0.5 * r, 0.04 * r, (235, 70, 70), ow=0)
    for i in range(5):
        y = cy - 0.55 * r + i * 0.2 * r
        cv.line([(cx + 0.12 * r, y), (cx + 0.24 * r, y)], 3)
    for i in range(3):
        a = t * 2 + i * 2.1
        cv.line([(cx - 0.55 * r + i * 0.0, cy - 0.3 * r + i * 0.28 * r + math.sin(a) * 0.03 * r),
                 (cx - 0.3 * r, cy - 0.3 * r + i * 0.28 * r + math.sin(a) * 0.03 * r)], 4, (250, 150, 50))


def road(cv, cx, cy, r, t, pal):
    hz = cy - 0.3 * r
    cv.rrect(cx - 0.85 * r, hz, cx + 0.85 * r, cy + 0.85 * r, 0, (110, 115, 125), ow=0)
    cv.rrect(cx - 0.85 * r, cy - 0.85 * r, cx + 0.85 * r, hz, 0, (175, 215, 250), ow=0)
    cv.poly([(cx - 0.05 * r, hz), (cx + 0.05 * r, hz), (cx + 0.7 * r, cy + 0.85 * r), (cx - 0.7 * r, cy + 0.85 * r)], (75, 80, 90), ow=0)
    for i in range(6):
        p = (t * 1.1 + i / 6.0) % 1.0
        y = hz + (p ** 1.7) * (cy + 0.85 * r - hz)
        w = 0.01 * r + 0.05 * r * p * 2
        cv.line([(cx, y), (cx, y + 0.02 * r + 0.12 * r * p)], max(2, int(10 * p)), (255, 255, 255))
    cv.line([(cx - 0.05 * r, hz), (cx - 0.7 * r, cy + 0.85 * r)], 5, (255, 220, 70))
    cv.line([(cx + 0.05 * r, hz), (cx + 0.7 * r, cy + 0.85 * r)], 5, (255, 220, 70))


SCENES = {f.__name__: f for f in (planets, earth_moon, clock, brain, phone, scroll, eye, blackhole, rocket, stars,
                                  bars, globe, sound, pin, qstorm, battery,
                                  water, bridge, dam, building, gear, tunnel, rails, lift, plane, crane,
                                  quake, bolt, thermo, road)}

# keyword -> scene (first hit wins); matched against the English caption of a line
KEYWORDS = [
    (("earthquake", "quake", "shake", "shakes", "vibration", "bearing"), "quake"),
    (("electric", "voltage", "wire", "current", "lightning", "pylon", "power line", "insulat"), "bolt"),
    (("hot ", "heat", "temperature", "expand", "summer", "degrees", "warm", "cool"), "thermo"),
    (("road", "highway", "driver", "cars", "traffic", "groove", "sidewalk", "tyre"), "road"),
    (("suspension", "cable", "bridge", "viaduct", "span"), "bridge"),
    (("dam ", "dams", "reservoir", "spillway", "hoover"), "dam"),
    (("river", "water", "wave", "flood", "canal", "sea level", "pump", "lock", "pressure", "ocean", "sea ", "ship", "boat", "float", "dike", "seabed", "harbour"), "water"),
    (("skyscraper", "tower", "building", "tall ", "sway", "floors", "storey", "wind"), "building"),
    (("tunnel", "underground", "boring", "tube", "channel", "rock", "dig", "drill"), "tunnel"),
    (("rail", "track", "train", "wheel"), "rails"),
    (("elevator", "lift ", "rope", "brake"), "lift"),
    (("airplane", "plane", "aircraft", "cabin", "window", "altitude", "flight"), "plane"),
    (("gear", "engine", "machine", "mechanic", "metal", "steel", "expand", "rebar", "concrete", "cement", "design"), "gear"),
    (("crane", "construction", "build", "built", "engineer", "foundation", "pier", "worker"), "crane"),
    (("black hole", "horizon", "singularity", "spaghett"), "blackhole"),
    (("voyager", "spacecraft", "rocket", "astronaut", "light-day"), "rocket"),
    (("moon", "tidal", "tide"), "earth_moon"),
    (("venus", "mars", "planet", "orbit", "solar system", "the sun", "sunlight", "sun "), "planets"),
    (("neutron", "star", "galaxy", "andromeda", "universe"), "stars"),
    (("scroll", "feed", "slot machine", "swipe", "reward"), "scroll"),
    (("phone", "buzz", "vibrat", "notification", "app"), "phone"),
    (("gps", "location", "satellite", "maps"), "pin"),
    (("energy", "percent", "calories", "power"), "battery"),
    (("year", "years", "clock", "time", "age", "older", "decade"), "clock"),
    (("voice", "hear", "sound", "name", "noise", "loud", "recording", "bone"), "sound"),
    (("eye", "eyes", "see", "vision", "blind", "nose", "look", "watching"), "eye"),
    (("brain", "neuron", "memory", "memories", "mind", "remember", "forget", "think"), "brain"),
    (("earth", "spin", "equator", "world", "gravity", "kilometres per hour"), "globe"),
    (("simulation", "real", "reality", "mandela", "puzzle", "accident"), "qstorm"),
]


def auto_scene(text, topic_hint=""):
    low = " " + text.lower() + " "
    for keys, name in KEYWORDS:
        if any(k in low for k in keys):
            return name
    low = " " + topic_hint.lower() + " "
    for keys, name in KEYWORDS:
        if any(k in low for k in keys):
            return name
    return None


def draw_scene(cv, name, cx, cy, r, t, pal):
    """Sticker circle plus the animated scene inside it."""
    dark = name in DARK
    cv.ell(cx, cy, r, r, (18, 22, 54) if dark else (255, 255, 255), ow=9)
    inner = r * 0.9
    SCENES[name](cv, cx, cy, inner, t, pal)
