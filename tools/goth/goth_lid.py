"""Pixelwise recolor for the Mobile Grave lid albedo (no neighborhood sampling)."""
import bpy
import os
import sys
import numpy as np

# sRGB targets, shared with the body palette.
IRON_DARK = np.array([27.0, 28.0, 32.0], np.float32)
IRON_LIGHT = np.array([46.0, 48.0, 53.0], np.float32)
BLOOD_DARK = np.array([58.0, 10.0, 18.0], np.float32)  # #3A0A12
BLOOD_LIGHT = np.array([90.0, 15.0, 28.0], np.float32)  # #5A0F1C
STRIPE_DARK = np.array([46.0, 12.0, 19.0], np.float32)
BLACK_MAX = 20.0


def to_srgb(v):
    return np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055)


def to_linear(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 2:
    raise RuntimeError("usage: goth_lid.py -- <input.png> <output.png>")
source_path, output_path = map(os.path.abspath, argv[:2])
img = bpy.data.images.load(source_path, check_existing=False)
if tuple(img.size) != (512, 512):
    raise RuntimeError("lid_basecolor.png must be 512x512")
img.colorspace_settings.name = "sRGB"
img.alpha_mode = "STRAIGHT"
raw = np.empty(512 * 512 * 4, np.float32)
img.pixels.foreach_get(raw)
rgba = raw.reshape(512, 512, 4)
rgb = np.clip(to_srgb(rgba[..., :3]) * 255.0, 0, 255)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
hi = np.maximum(np.maximum(r, g), b)
lo = np.minimum(np.minimum(r, g), b)
lum = .299 * r + .587 * g + .114 * b
sat = hi - lo
black = hi <= BLACK_MAX

# Purple enamel panels: preserve their pixelwise shade, replace violet hue with blood glass.
purple = (~black) & (b > g + 15) & (r > g + 10) & (sat > 20)
pt = np.clip((lum - 34.0) / 145.0, 0, 1)[..., None]
panel = BLOOD_DARK + (BLOOD_LIGHT - BLOOD_DARK) * pt

# Yellow/black hazard stripes become muted red/black; black pixels remain exact black.
yellow = (~black) & (r > g * 1.12) & (g > b * 1.22) & (r > 55)
yt = np.clip((lum - 55.0) / 150.0, 0, 1)[..., None]
stripe = STRIPE_DARK + (BLOOD_LIGHT - STRIPE_DARK) * yt

# Desaturated metal maps to wrought iron. Its input lightness retains scratches and edges.
gray = (~black) & (~purple) & (~yellow) & (sat < 48)
it = np.clip((lum - 20.0) / 220.0, 0, 1)[..., None]
iron = IRON_DARK + (IRON_LIGHT - IRON_DARK) * it

out = rgb.copy()
out[gray] = iron[gray]
out[purple] = panel[purple]
out[yellow] = stripe[yellow]
out[black] = rgb[black]

# Pixel values are assigned in place; alpha is carried through without modification.
rgba[..., :3] = out / 255.0
img.pixels.foreach_set(rgba.ravel())
img.filepath_raw = output_path
img.file_format = "PNG"
img.save()
print("recolored 512x512 lid", output_path, "gray", int(gray.sum()), "purple", int(purple.sum()), "stripes", int(yellow.sum()))
