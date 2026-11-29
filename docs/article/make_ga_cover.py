#!/usr/bin/env python3
"""Cover for the Workspace MCP general-availability article.

Nine server tiles in a 3x3 grid, the newest one (Tasks) in orange, inside a
loop with an arrowhead: the servers stay signed in because the token renews.
Textless, in the publishing kit's palette, drawn at 2x and downsampled.
Writes devto-cover-ga.<hash>.jpg (1376x578) and builder-cover-ga.<hash>.jpg
(1200x675) beside this script.
"""

import hashlib
import math
import os

from PIL import Image, ImageDraw, ImageFilter

SURFACE = (26, 26, 25)
TILE_BG = (32, 32, 31)
PAPER = (235, 234, 226)
BLUE = (57, 135, 229)
ORANGE = (217, 89, 38)
HERE = os.path.dirname(os.path.abspath(__file__))


def draw(w, h):
    s = 2
    W, H = w * s, h * s
    img = Image.new("RGB", (W, H), SURFACE)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    unit = min(W, H)
    tile = int(unit * 0.15)
    gap = int(unit * 0.045)
    grid = 3 * tile + 2 * gap
    x0, y0 = cx - grid // 2, cy - grid // 2

    # renewal loop: an arc most of the way round, with an arrowhead
    r = int(grid * 0.86)
    start, end = -60, 250
    for width, col, target in ((int(unit * 0.03), BLUE, g), (int(unit * 0.012), BLUE, d)):
        target.arc([cx - r, cy - r, cx + r, cy + r], start, end, fill=col, width=width)
    a = math.radians(end)
    tip = (cx + r * math.cos(a), cy + r * math.sin(a))
    tangent = a + math.pi / 2
    size = unit * 0.05
    p1 = (tip[0] + size * math.cos(tangent), tip[1] + size * math.sin(tangent))
    back = a + math.pi / 2 + math.pi
    left = (tip[0] + size * 0.9 * math.cos(back + 0.6) - size * 0.4 * math.cos(tangent),
            tip[1] + size * 0.9 * math.sin(back + 0.6) - size * 0.4 * math.sin(tangent))
    right = (tip[0] + size * 0.9 * math.cos(back - 0.6) - size * 0.4 * math.cos(tangent),
             tip[1] + size * 0.9 * math.sin(back - 0.6) - size * 0.4 * math.sin(tangent))
    for target in (g, d):
        target.polygon([p1, left, right], fill=BLUE)

    # nine tiles; the last one is new
    for i in range(9):
        row, col = divmod(i, 3)
        x = x0 + col * (tile + gap)
        y = y0 + row * (tile + gap)
        new = i == 8
        edge = ORANGE if new else BLUE
        rad = int(tile * 0.18)
        g.rounded_rectangle([x, y, x + tile, y + tile], rad, outline=edge, width=int(unit * 0.012))
        d.rounded_rectangle([x, y, x + tile, y + tile], rad, fill=TILE_BG, outline=edge, width=int(unit * 0.006))
        # a small page glyph in each tile
        m = tile * 0.28
        d.rectangle([x + m, y + m * 0.8, x + tile - m, y + tile - m * 0.8], fill=PAPER if not new else ORANGE)
        for k in range(3):
            ly = y + m * 0.8 + (tile - 1.6 * m) * (0.25 + 0.22 * k)
            d.line([x + m * 1.25, ly, x + tile - m * 1.25 - (k == 2) * tile * 0.1, ly],
                   fill=TILE_BG, width=max(2, int(unit * 0.006)))

    glow = glow.filter(ImageFilter.GaussianBlur(unit * 0.02))
    img = Image.composite(img, Image.blend(img, glow, 0.0), Image.new("L", (W, H), 255))
    out = Image.eval(Image.merge("RGB", [Image.eval(c, lambda v: v) for c in img.split()]), lambda v: v)
    out = Image.blend(out, Image.composite(glow, out, glow.convert("L")), 0.35)
    # redraw crisp layer over the glow
    crisp = img
    out = Image.composite(crisp, out, crisp.convert("L").point(lambda v: 255 if v > 40 else 0))
    return out.resize((w, h), Image.LANCZOS)


def save(img, stem):
    import io
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90, optimize=True)
    data = buf.getvalue()
    name = f"{stem}.{hashlib.sha256(data).hexdigest()[:8]}.jpg"
    with open(os.path.join(HERE, name), "wb") as fh:
        fh.write(data)
    print(f"wrote {name}  {img.size[0]}x{img.size[1]}  {len(data) // 1024} KB")


if __name__ == "__main__":
    save(draw(1376, 578), "devto-cover-ga")
    save(draw(1200, 675), "builder-cover-ga")
