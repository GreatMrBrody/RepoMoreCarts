#!/usr/bin/env python3
"""Create the deterministic 512x512 atlas used by make_grave_decor.py.

Atlas layout (pixel rectangles, image origin upper left; bounds are half-open):
engraved integrated front panel (0,0)-(384,512), including its orange inset
trim, dark seam, corner fasteners and dark engraved R.I.P.; plain stone
(384,64)-(512,256); charcoal wick (384,0)-(448,64); candle wax
(384,256)-(512,512). The front panel fills the large tile; the shape is made
by geometry and its orange outline is baked into the tile. Each mesh UV uses
a 3 px inset and converts image rows to Blender's bottom-up V. The wick has
its own non-overlapping rectangle. Unused pixels are wax. The cobweb remains
a separate 256x256 RGBA texture.
Each mesh UV uses a 3 px inset and converts image rows to Blender's bottom-up
V. The wick has its own non-overlapping rectangle. Unused pixels are wax.
The separate cobweb remains a 256x256 RGBA texture.

Usage: python make_decor_textures.py <output folder>
Requires only Pillow and numpy.
"""
from __future__ import annotations

import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 512
SEED = 184203


def stone_tile(rng: random.Random) -> Image.Image:
    # Main atlas tile: x=0..383, y=0..511. Front inscription only.
    w, h = 384, 512
    y, x = np.mgrid[0:h, 0:w]
    noise = np.random.default_rng(SEED).normal(0, 7, (h, w))
    bands = 4 * np.sin(y / 17.0) + 2 * np.sin((x + y) / 29.0)
    # Gray-green cart metal/stone with baked edge darkening and foot grime.
    edge = np.minimum(np.minimum(x, w-1-x), np.minimum(y, h-1-y))
    shade = 133 + noise + bands - np.clip(17-edge*.8, 0, 17)
    foot = np.clip((y-h*.82)/(h*.18), 0, 1)
    shade = shade - foot * 12
    rgb = np.stack((shade * .94, shade * 1.00, shade * .94), axis=-1).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    d = ImageDraw.Draw(im)
    # Factory-integrated orange reveal around the inset stone, with a thin
    # charcoal seam. It stays clear of the cart's side frame in the model.
    import math
    outline = [(13, h-14), (w-14, h-14), (w-14, 180), (296, 180)]
    for step in range(17):
        a = math.pi * step / 16
        outline.append((192 + int(104*math.cos(a)), 180 - int(104*math.sin(a))))
    outline.extend(((13, 180), (13, h-14)))
    d.line(outline, fill=(37, 40, 37), width=12, joint="curve")
    trim = [(x + (3 if x < w//2 else -3), y + (3 if y < 250 else -2)) for x,y in outline]
    d.line(trim, fill=(190, 91, 28), width=7, joint="curve")
    # Four dark industrial fasteners with small worn metal highlights.
    for px, py in ((34, 36), (w-35, 36), (34, h-37), (w-35, h-37)):
        d.ellipse((px-5,py-5,px+5,py+5), fill=(48,51,48), outline=(172,169,149), width=1)
        d.line((px-2,py,px+2,py), fill=(190,184,158), width=1)
    # Chipped, hand-painted edge marks and restrained speckling.
    for _ in range(75):
        px, py = rng.randrange(w), rng.randrange(h)
        r = rng.choice((1, 1, 2, 3))
        c = rng.choice(((72, 72, 65), (91, 88, 78), (177, 166, 143)))
        d.ellipse((px-r, py-r, px+r, py+r), fill=c)
    # Fine cracks and small chipped corner cuts, baked into the face.
    for pts in (((34,90),(48,104),(43,118)), ((w-52,145),(w-64,158),(w-59,174)),
                ((78,330),(91,341),(88,353)), ((w-90,285),(w-103,298),(w-98,310))):
        d.line(pts, fill=(68,68,63), width=1)
    d.polygon(((0,0),(17,0),(0,14)), fill=(98,99,93))
    d.polygon(((w-1,h-1),(w-18,h-1),(w-1,h-16)), fill=(93,94,87))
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
    # Keep the whole inscription well inside the plaque's rectangular center.
    max_width = int(w * 0.62)
    try:
        size = 82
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
    # Text sits below the arch shoulders, fully within the full-width panel.
    ty = int(h * .20) - (box[3] - box[1]) // 2 - box[1]
    d.text((tx + 2, ty + 2), label, font=font, fill=(42, 43, 40))
    d.text((tx, ty), label, font=font, fill=(168, 171, 153))
    # A few restrained green moss marks near the base.
    for _ in range(22):
        px, py = rng.randrange(w), rng.randrange(454, 512)
        d.ellipse((px, py, px+rng.randrange(2, 6), py+rng.randrange(1, 4)), fill=(91, 105, 72))
    return im


def candle_tile(rng: random.Random) -> Image.Image:
    # Atlas rectangle x=384..511, y=256..511; tile repeated around cylinder.
    w, h = 128, 256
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
    # Unlettered stone tile: x=384..511, y=64..255.
    # Plain, unlettered warm stone swatch.
    sw, sh = 128, 192
    sy, sx = np.mgrid[0:sh, 0:sw]
    sn = np.random.default_rng(SEED + 2).normal(0, 6, (sh, sw))
    sb = np.clip(145 + sn + 3*np.sin(sy/13.0), 0, 255)
    stone = Image.fromarray(np.stack((sb, sb*.98, sb*.88), axis=-1).clip(0,255).astype(np.uint8), "RGB")
    sd = ImageDraw.Draw(stone)
    for _ in range(24):
        px, py = rng.randrange(sw), rng.randrange(sh)
        sd.ellipse((px,py,px+2,py+2), fill=(105,101,88))
    atlas.paste(stone, (384, 64))
    atlas.paste(candle_tile(rng), (384, 256))
    # Charcoal tile for candle wicks: x=384..447, y=0..63.
    dark = Image.new("RGB", (64, 64), (35, 29, 27))
    atlas.paste(dark, (384, 0))
    atlas.save(os.path.join(out, "grave_decor_atlas.png"), format="PNG", optimize=True)
    cobweb_texture().save(os.path.join(out, "grave_cobweb.png"), format="PNG", optimize=True)


if __name__ == "__main__":
    main()
