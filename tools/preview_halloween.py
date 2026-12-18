"""Preview the MOBILE GRAVE Halloween paint on an extracted game texture: the same rules as
src/Core/HalloweenPalette.cs (keep both in step). 3D preview: tools/render_pocket_preview.py.

Usage: python preview_halloween.py <input.png> <output.png>
The game texture is recoloured at runtime and is not shipped with the mod.

Rules (pixels of the 512 px atlas, origin top left):
- low-saturation ((max - min) / max < 0.25) pixels outside the cushion block
  (x 248..490, y 118..314), and outside blue panels, become weathered slate
  #7E8780 scaled by clamp(luminance / stone_ref, 0, 1.3)^0.9; stone_ref is
  1.2 times the median luminance of those stone pixels.
- blue panel pixels (b > r + 0.12) become muted pumpkin #E07A1F scaled by
  clamp(luminance / panel_ref, 0, 1.3)^0.9; panel_ref is the median
  luminance of the blue panel pixels.
- pixels in the cushion block become dark plum #583453 scaled by the stone curve.
- all other pixels remain unchanged.
"""
import sys
import numpy as np
from PIL import Image

# Linear RGB palette values in Unity's Gamma color space.
STONE = np.array([0x7E, 0x87, 0x80], np.float32) / 255.0  # Cool gray-green tombstone slate, #7E8780.
PUMPKIN = np.array([0xE0, 0x7A, 0x1F], np.float32) / 255.0  # Saturated but muted pumpkin orange, #E07A1F.
PLUM = np.array([0x58, 0x34, 0x53], np.float32) / 255.0  # Dark coffin lining, #583453.
SAT_MAX = 0.25  # Maximum saturation treated as gray stone.
BLUE_MARGIN = 0.12  # Blue panel classifier: blue exceeds red by this amount.
REF_FACTOR = 1.2  # Brightness reference multiplier for stone pixels.
PANEL_REF_FACTOR = 1.0  # Panel luminance reference multiplier; median panels map to the palette colour.
GAMMA = 0.9  # Preserve source value range while slightly lifting shadows.
K_MAX = 1.3  # Upper clamp for the brightness multiplier.
CUSHIONS = (248, 118, 490, 314)  # Cushion rectangle, x0/y0/x1/y1 in the 512 px atlas.
GLOSSINESS = 0.12  # Matte weathered stone; game's Standard shader default is 0.283.
LUMA = np.array([0.299, 0.587, 0.114], np.float32)  # Rec. 601 luminance weights.


def recolour(a):
    h, w, _ = a.shape
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    lum = a @ LUMA
    ys, xs = np.mgrid[0:h, 0:w]
    x0, y0, x1, y1 = (v * w / 512 for v in CUSHIONS)
    cushions = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    blue = a[..., 2] > a[..., 0] + BLUE_MARGIN
    stone = (sat < SAT_MAX) & ~cushions & ~blue
    ref = REF_FACTOR * float(np.median(lum[stone]))
    panel_ref = PANEL_REF_FACTOR * float(np.median(lum[blue]))
    k = np.clip(lum / max(ref, 1e-4), 0, K_MAX) ** GAMMA
    panel_k = np.clip(lum / max(panel_ref, 1e-4), 0, K_MAX) ** GAMMA
    out = a.copy()
    out[stone] = np.clip(STONE * k[stone, None], 0, 1)
    out[blue] = np.clip(PUMPKIN * panel_k[blue, None], 0, 1)
    out[cushions] = np.clip(PLUM * k[cushions, None], 0, 1)
    return out, ref


def main():
    a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255.0
    out, ref = recolour(a)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(sys.argv[2])
    print(f"stone luminance ref {ref:.3f} -> {sys.argv[2]}")


if __name__ == "__main__":
    main()
