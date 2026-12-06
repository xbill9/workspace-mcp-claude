#!/usr/bin/env python3
"""Cover for the Workspace MCP rollout-at-scale article.

Left: one person with one orange key, the single developer the setup is built
for. Right: rows of people receding into the distance, each with a strip of
nine small locks, the per-user sign-ins an organization multiplies.
Textless, in the publishing kit's palette, drawn at 2x and downsampled.
Writes devto-cover-scale.<hash>.jpg (1376x578) and builder-cover-scale.<hash>.jpg
(1200x675) beside this script.
"""

import hashlib
import os

from PIL import Image, ImageDraw

SURFACE = (26, 26, 25)
PAPER = (235, 234, 226)
MUTED = (92, 92, 88)
BLUE = (57, 135, 229)
ORANGE = (217, 89, 38)
HERE = os.path.dirname(os.path.abspath(__file__))


def mix(c, t):
    """Fade colour c toward the surface by t (0 = c, 1 = surface)."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c, SURFACE))


def person(d, x, y, size, colour):
    head = size * 0.28
    d.ellipse([x - head, y - size, x + head, y - size + 2 * head], fill=colour)
    body_top = y - size + 2 * head + size * 0.06
    d.rounded_rectangle([x - size * 0.36, body_top, x + size * 0.36, y], radius=size * 0.18, fill=colour)


def locks(d, x, y, width, colour, n=9):
    """n padlocks in a strip `width` wide, centred on x."""
    w = width / (n + (n - 1) * 0.4)
    gap = w * 0.4
    x0 = x - width / 2
    for i in range(n):
        lx = x0 + i * (w + gap)
        d.arc([lx + w * 0.18, y - w * 0.95, lx + w * 0.82, y - w * 0.15], 180, 360,
              fill=colour, width=max(1, int(w * 0.18)))
        d.rounded_rectangle([lx, y - w * 0.5, lx + w, y + w * 0.45], radius=w * 0.15, fill=colour)


def key(d, x, y, size, colour):
    r = size * 0.22
    d.ellipse([x - r, y - r, x + r, y + r], outline=colour, width=int(size * 0.07))
    d.rectangle([x + r * 0.9, y - size * 0.035, x + size * 0.95, y + size * 0.035], fill=colour)
    for t in (0.68, 0.84):
        d.rectangle([x + size * t, y, x + size * (t + 0.07), y + size * 0.14], fill=colour)


def draw(w, h):
    s = 2
    W, H = w * s, h * s
    img = Image.new("RGB", (W, H), SURFACE)
    d = ImageDraw.Draw(img)
    unit = min(W, H)

    # the one developer, with one key
    px, py = int(W * 0.17), int(H * 0.70)
    big = unit * 0.42
    person(d, px, py, big, PAPER)
    key(d, px + big * 0.30, py - big * 0.30, big * 0.55, ORANGE)

    # divider: a thin blue line
    dx = int(W * 0.33)
    d.line([dx, H * 0.18, dx, H * 0.82], fill=mix(BLUE, 0.35), width=max(2, s * 2))

    # the organization: rows receding, each person with nine locks
    left, right = W * 0.37, W * 0.98
    rows = [(0.86, 5), (0.62, 7), (0.43, 10), (0.28, 14)]  # (baseline y, people per row)
    for depth, (yf, n) in enumerate(rows):
        step = (right - left) / n
        size = step * 0.42
        y = H * yf
        fade = depth * 0.2
        for i in range(n):
            x = left + step * (i + 0.5)
            person(d, x, y - size * 0.55, size, mix(PAPER, 0.25 + fade))
            locks(d, x, y - size * 0.12, step * 0.78, mix(BLUE, fade))
    return img.resize((w, h), Image.LANCZOS)


def save(img, stem):
    tmp = os.path.join(HERE, stem + ".jpg")
    img.save(tmp, "JPEG", quality=90)
    digest = hashlib.sha256(open(tmp, "rb").read()).hexdigest()[:8]
    out = os.path.join(HERE, f"{stem}.{digest}.jpg")
    os.replace(tmp, out)
    print("wrote", os.path.basename(out), img.size)


if __name__ == "__main__":
    save(draw(1376, 578), "devto-cover-scale")
    save(draw(1200, 675), "builder-cover-scale")
