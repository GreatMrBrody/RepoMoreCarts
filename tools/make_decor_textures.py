#!/usr/bin/env python3
"""Create the small, deterministic atlas textures used by make_grave_decor.py.

Usage: python make_decor_textures.py <output folder>
Requires only Pillow and numpy.
"""
from __future__ import annotations

import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 256
SEED = 184203


def stone_tile(rng: random.Random) -> Image.Image:
    # Main atlas tile: x=0..127, y=0..255. Front and back use this tile.
    w, h = 128, 256
    y, x = np.mgrid[0:h, 0:w]
    noise = np.random.default_rng(SEED).normal(0, 7, (h, w))
    bands = 4 * np.sin(y / 17.0) + 2 * np.sin((x + y) / 29.0)
    # Warm, lighter stone than the cart body, with muted moss along the foot.
    base = np.clip(145 + noise + bands, 0, 255).astype(np.uint8)
    rgb = np.stack((base * 1.00, base * .98, base * .88), axis=-1).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    d = ImageDraw.Draw(im)
    # Chipped, hand-painted edge marks and restrained speckling.
    for _ in range(75):
        px, py = rng.randrange(w), rng.randrange(h)
        r = rng.choice((1, 1, 2, 3))
        c = rng.choice(((72, 72, 65), (91, 88, 78), (177, 166, 143)))
        d.ellipse((px-r, py-r, px+r, py+r), fill=c)
    # Engraved letters: dark inset plus a narrow pale upper-left edge.
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        font_path = os.path.join(here, "fonts", "BlackOpsOne-Regular.ttf")   # tools/fonts (SIL OFL)
        if not os.path.exists(font_path):
            font_path = os.path.join(here, "BlackOpsOne-Regular.ttf")
        font = ImageFont.truetype(font_path, 42)
    except (OSError, IOError):
        font = ImageFont.load_default()
    label = "R.I.P."
    # Keep a generous clear margin so the whole inscription stays on the
    # rectangular face even if the arch clips its upper corners.
    max_width = int(w * 0.74)
    try:
        size = 42
        while size > 16:
            font = ImageFont.truetype(font_path, size)
            bounds = font.getbbox(label)
            if bounds[2] - bounds[0] <= max_width:
                break
            size -= 2
    except (OSError, IOError):
        pass
    box = d.textbbox((0, 0), label, font=font, stroke_width=0)
    tx = (w - (box[2] - box[0])) // 2
    # The stone face is mapped bottom-to-top in Blender; image row 128 is
    # therefore the middle of its height and safely below the arch.
    ty = 128 - (box[3] - box[1]) // 2 - box[1]
    d.text((tx + 2, ty + 2), label, font=font, fill=(42, 39, 35))
    d.text((tx, ty), label, font=font, fill=(211, 199, 171))
    # A few restrained green moss marks near the base.
    for _ in range(22):
        px, py = rng.randrange(w), rng.randrange(222, 256)
        d.ellipse((px, py, px+rng.randrange(2, 6), py+rng.randrange(1, 4)), fill=(91, 105, 72))
    return im


def candle_tile(rng: random.Random) -> Image.Image:
    # Atlas rectangle x=192..255, y=0..127; tile repeated around cylinder.
    w, h = 64, 128
    y, x = np.mgrid[0:h, 0:w]
    noise = np.random.default_rng(SEED + 1).normal(0, 5, (h, w))
    shade = 224 + noise - 19 * np.abs(x - (w-1)/2) / (w/2)
    arr = np.stack((shade, shade * .91, shade * .72), axis=-1).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(im)
    # Drips are primarily geometry; this tile keeps a faint warm wax variation.
    for _ in range(18):
        px, py = rng.randrange(w), rng.randrange(h)
        d.ellipse((px, py, px+1, py+2), fill=(191, 176, 147))
    return im


def cobweb_texture() -> Image.Image:
    # Transparent texture with a deliberately bold, readable web.
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    color = (193, 190, 177, 200)
    import math
    cx, cy = 8, 248
    angles = [-89, -77, -66, -53, -43, -30, -19, -8]
    ends=[]
    for i, deg in enumerate(angles):
        a=math.radians(deg); length=350 if i not in (2,6) else 275
        end=(cx+int(length*math.cos(a)), cy+int(length*math.sin(a)))
        ends.append(end)
        if i not in (3,):
            d.line((cx,cy,*end), fill=color, width=2)
    # Sagging arcs bow toward the corner; each arc is sampled as a curve.
    for radius in (43, 76, 110, 145, 182, 220, 260):
        for i in range(len(angles)-1):
            if (radius == 145 and i == 5) or (radius == 220 and i == 1):
                continue
            a0,a1=map(math.radians,(angles[i],angles[i+1]))
            pts=[]
            for step in range(9):
                t=step/8
                a=a0+(a1-a0)*t
                r=radius-12*math.sin(math.pi*t)
                pts.append((cx+int(r*math.cos(a)),cy+int(r*math.sin(a))))
            d.line(pts, fill=color, width=2)
    return im


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python make_decor_textures.py <output folder>")
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    rng = random.Random(SEED)
    # Wax is the safe fallback for unused atlas regions, avoiding dark
    # flashes from small UV deviations around the candle meshes.
    atlas = Image.new("RGB", (SIZE, SIZE), (224, 204, 161))
    atlas.paste(stone_tile(rng), (0, 0))
    # Unlettered stone tile: x=128..191, y=0..127.
    # Plain, unlettered warm stone swatch.
    sw, sh = 64, 128
    sy, sx = np.mgrid[0:sh, 0:sw]
    sn = np.random.default_rng(SEED + 2).normal(0, 6, (sh, sw))
    sb = np.clip(145 + sn + 3*np.sin(sy/13.0), 0, 255)
    stone = Image.fromarray(np.stack((sb, sb*.98, sb*.88), axis=-1).clip(0,255).astype(np.uint8), "RGB")
    sd = ImageDraw.Draw(stone)
    for _ in range(24):
        px, py = rng.randrange(sw), rng.randrange(sh)
        sd.ellipse((px,py,px+2,py+2), fill=(105,101,88))
    atlas.paste(stone, (128, 0))
    atlas.paste(candle_tile(rng), (192, 0))
    # Charcoal tile for candle wicks: x=128..191, y=128..191.
    dark = Image.new("RGB", (64, 64), (35, 29, 27))
    atlas.paste(dark, (128, 128))
    atlas.save(os.path.join(out, "grave_decor_atlas.png"), format="PNG", optimize=True)
    cobweb_texture().save(os.path.join(out, "grave_cobweb.png"), format="PNG", optimize=True)


if __name__ == "__main__":
    main()
