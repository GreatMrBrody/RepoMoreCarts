"""Renders a label text (default "BIG BOII") into an 8-bit coverage mask for the mod (assets/*Label.mask).

usage: python make_label_mask.py <out .mask> [--text <LONG>] [--font <.ttf>] [--variation <named instance>]
                                 [--preview <atlas BaseColor .png> <out preview .png>]

The mask only holds the letter shapes (no game pixels). At runtime src/FrontLabel.cs builds the background of
the front panel from the game's atlas and darkens it where the mask is set.

Format "BCA1" (little endian): 4 bytes magic, int32 width, int32 height, width*height bytes coverage 0..255,
rows bottom to top (Unity texture order).
"""
import struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 194                 # front panel 1.02 m x 0.193 m
TEXT = sys.argv[sys.argv.index("--text") + 1] if "--text" in sys.argv else "BIG BOII"
FONT = str(Path(__file__).parent / "fonts" / "BlackOpsOne-Regular.ttf")   # SIL OFL 1.1, see fonts/OFL-BlackOpsOne.txt
VARIATION = None
TEXT_HEIGHT = 0.54               # cap height as a part of the panel height
TRACKING = 0.06                  # extra space between letters, part of the cap height

# panel geometry in the atlas: both halves map x = 0 -> u 971 px, x = +-0.51 m -> u 796 px, rows 867..933 (top-left origin)
PANEL_U_CENTER, PANEL_U_EDGE, PANEL_V_TOP, PANEL_V_BOTTOM = 971, 796, 867, 933


def load_font(path, variation, size):
    font = ImageFont.truetype(path, size)
    if variation:
        font.set_variation_by_name(variation)
    return font


def render_mask(font_path, variation):
    size = 200
    font = load_font(font_path, variation, size)
    # measure at a big size, then scale the font so the caps get the wanted height
    cap = font.getbbox("H")
    cap_h = cap[3] - cap[1]
    size = int(round(size * TEXT_HEIGHT * H / cap_h))
    font = load_font(font_path, variation, size)
    cap = font.getbbox("H")
    cap_h = cap[3] - cap[1]
    track = TRACKING * cap_h
    widths = [font.getlength(ch) for ch in TEXT]
    total = sum(widths) + track * (len(TEXT) - 1)
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    x = (W - total) / 2
    y = (H - cap_h) / 2 - cap[1]
    for ch, w in zip(TEXT, widths):
        d.text((x, y), ch, font=font, fill=255)
        x += w + track
    return img


def build_background(atlas_png):
    a = np.asarray(Image.open(atlas_png).convert("RGB")).astype(np.float32)
    xs = (np.arange(W) + 0.5) / W * 2 - 1            # -1..1 across the panel
    us = PANEL_U_CENTER - np.abs(xs) * (PANEL_U_CENTER - PANEL_U_EDGE)
    vs = PANEL_V_TOP + (np.arange(H) + 0.5) / H * (PANEL_V_BOTTOM - PANEL_V_TOP)
    ui = np.clip(us.astype(int), 0, a.shape[1] - 1)
    vi = np.clip(vs.astype(int), 0, a.shape[0] - 1)
    return a[vi[:, None], ui[None, :]]


INK = np.array([22, 20, 18], np.float32)   # same near-black as the hazard stripes


def main():
    out = sys.argv[1]
    font_path = sys.argv[sys.argv.index("--font") + 1] if "--font" in sys.argv else FONT
    variation = sys.argv[sys.argv.index("--variation") + 1].encode() if "--variation" in sys.argv else VARIATION
    mask = render_mask(font_path, variation)
    edge = np.asarray(mask)
    if edge[:, :8].any() or edge[:, -8:].any():
        raise SystemExit("text does not fit the panel, lower TEXT_HEIGHT")
    m = np.asarray(mask)
    with open(out, "wb") as f:
        f.write(b"BCA1" + struct.pack("<ii", W, H))
        f.write(np.flipud(m).astype(np.uint8).tobytes())
    print(f"{out}: {W}x{H}, coverage {np.count_nonzero(m)} px")
    if "--preview" in sys.argv:
        i = sys.argv.index("--preview")
        bg = build_background(sys.argv[i + 1])
        k = (m.astype(np.float32) / 255)[..., None]
        res = bg * (1 - k) + INK * k
        Image.fromarray(res.clip(0, 255).astype(np.uint8)).save(sys.argv[i + 2])


main()
