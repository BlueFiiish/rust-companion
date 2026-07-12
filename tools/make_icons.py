#!/usr/bin/env python3
# Generate PWA icons for Rust Companion (rust-orange hex-nut emblem on dark rounded square).
import math, os, sys
from PIL import Image, ImageDraw

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(APP, "icons")
os.makedirs(ICONS, exist_ok=True)

RUST_A = (217, 85, 46)
RUST_B = (150, 45, 30)
DARK = (18, 16, 14)
LIGHT = (240, 233, 223)


def hexagon(cx, cy, r, rot=0):
    return [(cx + r * math.cos(math.radians(60 * i + rot)),
             cy + r * math.sin(math.radians(60 * i + rot))) for i in range(6)]


def make(size, maskable=False):
    S = size * 4  # supersample
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = 0 if maskable else int(S * 0.06)
    # vertical rust gradient background on a rounded square
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bgd = ImageDraw.Draw(bg)
    for y in range(S):
        t = y / S
        c = tuple(int(RUST_A[i] * (1 - t) + RUST_B[i] * t) for i in range(3))
        bgd.line([(0, y), (S, y)], fill=c + (255,))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, S - pad, S - pad], radius=int(S * (0.10 if maskable else 0.22)), fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # dark inner disc
    cx = cy = S / 2
    d.ellipse([cx - S * 0.30, cy - S * 0.30, cx + S * 0.30, cy + S * 0.30], fill=DARK + (255,))
    # light hex nut
    d.polygon(hexagon(cx, cy, S * 0.255, rot=0), fill=LIGHT + (255,))
    # hex hole (dark)
    d.polygon(hexagon(cx, cy, S * 0.125, rot=0), fill=DARK + (255,))
    img = img.resize((size, size), Image.LANCZOS)
    return img


for sz in (192, 512):
    make(sz).save(os.path.join(ICONS, f"icon-{sz}.png"))
make(512, maskable=True).save(os.path.join(ICONS, "icon-maskable.png"))
make(180).save(os.path.join(ICONS, "icon-192.png") if False else os.path.join(ICONS, "apple-touch.png"))

# SVG favicon
svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#d9552e"/><stop offset="1" stop-color="#962d1e"/></linearGradient></defs>
<rect x="2" y="2" width="60" height="60" rx="14" fill="url(#g)"/>
<circle cx="32" cy="32" r="19" fill="#12100e"/>
<polygon points="32,15.7 46.1,23.85 46.1,40.15 32,48.3 17.9,40.15 17.9,23.85" fill="#f0e9df"/>
<polygon points="32,24 39,28 39,36 32,40 25,36 25,28" fill="#12100e"/>
</svg>'''
open(os.path.join(ICONS, "icon.svg"), "w").write(svg)
print("icons written:", os.listdir(ICONS))
