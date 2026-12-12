"""Makes the Curious Glitch channel logo (profile picture) and banner.

  python make_brand.py [outdir]
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
import make_video as mv

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(mv.HERE, "brand")
os.makedirs(OUT, exist_ok=True)
CYAN, MAGENTA, YELLOW = (0, 229, 255), (255, 0, 170), (255, 226, 60)
NAVY_TOP, NAVY_BOT = (30, 22, 66), (12, 10, 32)


def setup(W, H):
    mv.C.L = dict(W=W, H=H)
    mv.C.pal = (NAVY_TOP, NAVY_BOT, None, (40, 32, 90), (70, 130, 245))


def gradient(W, H):
    g = Image.new("RGB", (1, H))
    gp = g.load()
    for y in range(H):
        gp[0, y] = mv.mix(NAVY_TOP, NAVY_BOT, y / H)
    return g.resize((W * mv.SS, H * mv.SS))


def glitch(img, seed, bars=7, split=12, maxshift=70, band=(14, 46)):
    rnd = random.Random(seed)
    a = np.array(img)
    out = a.copy()
    out[:, :, 0] = np.roll(a[:, :, 0], split, axis=1)
    out[:, :, 2] = np.roll(a[:, :, 2], -split, axis=1)
    h = a.shape[0]
    for _ in range(bars):
        y = rnd.randint(0, h - band[1])
        bh = rnd.randint(*band)
        sh = rnd.choice([-1, 1]) * rnd.randint(20, maxshift)
        out[y:y + bh] = np.roll(out[y:y + bh], sh, axis=1)
    return Image.fromarray(out)


def logo():
    S = 1024
    setup(S, S)
    cv = mv.Cv(gradient(S, S))
    rnd = random.Random(3)
    for _ in range(10):  # pixel-ish sparks
        x, y, r = rnd.uniform(40, S - 40), rnd.uniform(40, S - 40), rnd.uniform(6, 16)
        cv.ell(x, y, r, r, rnd.choice([CYAN, MAGENTA, YELLOW]) if rnd.random() < 0.8 else (255, 255, 255), ow=0)
    s = 1320
    mv.host(cv, S / 2, 520 + 0.775 * s, s, 1.3, "idle", "excited", 0.0, 1, look=(0, 0))
    img = glitch(cv.final(), 11, bars=5, split=10, maxshift=60)
    img.save(os.path.join(OUT, "logo.png"))
    # circular preview, as YouTube shows it
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255))
    prev.paste(img, (0, 0), m)
    prev.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "logo_preview_circle.png"))


def banner():
    W, H = 2560, 1440
    setup(W, H)
    cv = mv.Cv(gradient(W, H))
    rnd = random.Random(5)
    for _ in range(46):  # floating dots across the whole banner
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(5, 18)
        cv.ell(x, y, r, r, mv.mix(NAVY_TOP, rnd.choice([CYAN, MAGENTA]), 0.45), ow=0)
    for gx in range(0, W, 160):  # faint grid
        cv.line([(gx, 0), (gx, H)], 2, mv.mix(NAVY_TOP, CYAN, 0.10))
    for gy in range(0, H, 160):
        cv.line([(0, gy), (W, gy)], 2, mv.mix(NAVY_TOP, CYAN, 0.10))
    s = 660
    hy = 720
    mv.host(cv, 700, hy + 0.775 * s, s, 1.3, "idle", "excited", 0.0, 1, look=(0.6, 0))
    img = glitch(cv.final(), 21, bars=9, split=8, maxshift=120, band=(10, 40))
    d = ImageDraw.Draw(img)
    f1 = mv.font(mv.BOLD, 165)
    f2 = mv.font(mv.BOLD, 44)
    cx = 1560
    for txt, y, col in (("CURIOUS", 650, (255, 255, 255)), ("GLITCH", 800, CYAN)):
        d.text((cx - 9, y), txt, font=f1, anchor="mm", fill=MAGENTA)
        d.text((cx + 9, y), txt, font=f1, anchor="mm", fill=CYAN if col != CYAN else (255, 255, 255))
        d.text((cx, y), txt, font=f1, anchor="mm", fill=col, stroke_width=4, stroke_fill=(12, 10, 32))
    d.text((cx, 905), "WEIRD SCIENCE  •  SPACE  •  YOUR BRAIN", font=f2, anchor="mm", fill=YELLOW)
    img.save(os.path.join(OUT, "banner.png"))
    # safe-area check image (what shows on every device = centre 1546x423)
    chk = img.copy()
    cd = ImageDraw.Draw(chk)
    cd.rectangle([507, 508, 507 + 1546, 508 + 423], outline=(255, 255, 255), width=6)
    chk.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, "banner_safe_area_check.png"))


if __name__ == "__main__":
    logo()
    banner()
    print("brand assets written to", OUT)
