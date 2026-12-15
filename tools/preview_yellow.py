"""Preview of the MOBILE GRAVE paint: the same recolour as src/YellowPaint.cs, on the extracted game texture.

usage: python preview_yellow.py <"PORTABLE CART_Cart Base.001_BaseColor".png> <out .png>

The texture comes from the game (resources.assets, Texture2D "PORTABLE CART_Cart Base.001_BaseColor", 512x512; extract it
with UnityPy). Nothing of it is shipped; the mod recolours the game's texture at runtime.

Rules (pixels of the 512 px atlas, origin top left):
- low saturation ((max - min) / max < 0.25) outside the cushion block (x 248..490, y 118..314) -> yellow #FFBA00 x
  clamp(lum / ref, 0, 1.3)^0.9, ref = 1.25 x median luminance of those pixels;
- blue panels (b > r + 0.12) -> charcoal grey lum x 0.35;
- everything else unchanged.
"""
import sys
import numpy as np
from PIL import Image

YELLOW = np.array([1.0, 0.729, 0.0], np.float32)     # #FFBA00
SAT_MAX, BLUE_MARGIN, CHARCOAL = 0.25, 0.12, 0.35
REF_FACTOR, GAMMA, K_MAX = 1.25, 0.9, 1.3
CUSHIONS = (248, 118, 490, 314)                         # x0, y0, x1, y1 in the 512 px atlas


def recolour(a):
    h, w, _ = a.shape
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    ys, xs = np.mgrid[0:h, 0:w]
    x0, y0, x1, y1 = (v * w / 512 for v in CUSHIONS)
    cushions = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    blue = a[..., 2] > a[..., 0] + BLUE_MARGIN
    metal = (sat < SAT_MAX) & ~cushions & ~blue
    ref = REF_FACTOR * float(np.median(lum[metal]))
    out = a.copy()
    k = np.clip(lum / ref, 0, K_MAX) ** GAMMA
    out[metal] = np.clip(YELLOW * k[metal][:, None], 0, 1)
    out[blue] = (lum[blue] * CHARCOAL)[:, None]
    return out, ref


def main():
    a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255
    out, ref = recolour(a)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
    print(f"ref luminance {ref:.3f} -> {sys.argv[2]}")


main()
