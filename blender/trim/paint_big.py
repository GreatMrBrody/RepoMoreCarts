"""Reference of src/Core/BigBoiiPaint.cs: cart atlas -> texture of the BIG BOII's padding and extra parts (white cushions with blue
seams, blue panels, silver metal). rgb = uint8 [1024, 1024, 3], rows top to bottom."""
import numpy as np

SINGLE = (378, 402, 520, 516)                       # areas drawn anew: x0, y0, x1, y1 in px, origin top left
GRID = (70, 511, 520, 765)
SILVER = (48, 966, 720, 1010)
XS, YS = (81., 224.5, 368., 513.), (516., 622.5, 756.)      # seam centre lines of the 3 x 2 cushions
SEAM, RADIUS, SHADE = 3.5, 15., 16.                 # half seam width, corner radius, width of the soft edge in px
WHITE, BLUE, METAL, PANEL = (236., 237., 238.), (20., 66., 190.), (158., 166., 178.), (30., 84., 200.)


def _cushions(out, area, xs, ys):
    x0, y0, x1, y1 = area
    x, y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
    d = np.full(x.shape, 1e9)                       # signed distance to the nearest cushion (negative inside)
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(ys, ys[1:]):
            qx = np.abs(x - (a + b) / 2) - ((b - a) / 2 - SEAM - RADIUS)
            qy = np.abs(y - (c + e) / 2) - ((e - c) / 2 - SEAM - RADIUS)
            d = np.minimum(d, np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - RADIUS)
    seam = np.clip(d + .5, 0, 1)[..., None]
    t = np.clip(-d / SHADE, 0, 1)
    light = (.74 + .26 * t * (2 - t))[..., None]
    out[y0:y1, x0:x1] = np.floor(np.array(WHITE) * light * (1 - seam) + np.array(BLUE) * seam + .5).astype(np.uint8)


def paint(rgb):
    out = rgb.copy()
    _cushions(out, SINGLE, (382., 513.), (408., 516.))
    _cushions(out, GRID, XS, YS)
    x0, y0, x1, y1 = SILVER
    s = rgb[y0:y1, x0:x1].astype(np.float64)
    lum = .2126 * s[..., 0] + .7152 * s[..., 1] + .0722 * s[..., 2]
    shade = np.clip(.86 + .14 * lum / 72., .88, 1.06)[..., None]
    out[y0:y1, x0:x1] = np.floor(np.array(METAL) * shade + .5).astype(np.uint8)
    for x0, y0, x1, y1 in ((132, 804, 640, 878),):  # the panel parts: clean paint, only a hint of the dirt
        s = rgb[y0:y1, x0:x1].astype(np.float64)
        lum = .2126 * s[..., 0] + .7152 * s[..., 1] + .0722 * s[..., 2]
        out[y0:y1, x0:x1] = np.floor(np.array(PANEL) * np.clip(.6 + .4 * lum / 145., .65, 1.1)[..., None] + .5).astype(np.uint8)
    return out
