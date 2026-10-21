#!/usr/bin/env python3
"""Render a maskable app icon from a transparent motif.

Usage:
    python3 tools/maskable_icon.py SOURCE.png OUT_DIR [--color '#f28d3d']
        [--motif-share 0.56] [--cut-y PX] [--check CHECK.png]

Android crops app icons to the launcher's shape (circle, squircle, drop).
Only a circle of 66 of 108 dp (61 % of the width) is guaranteed to stay
visible. This tool scales the motif so that the smallest circle around it
measures --motif-share of the width (default 56 %: Edge on a Samsung phone
cut off a motif at 86 %, at 56 % nothing was lost) and centres it.

--cut-y: only the part of the motif above this row (in source pixels) has to
fit into the circle; below it the motif may be cropped. Use it for a bust
whose body runs off the bottom edge. If the scaled body would end above the
bottom edge, its last row is repeated until it reaches the edge.

Writes OUT_DIR/icon-maskable-512.png and icon-maskable-192.png. --check
writes a sheet with the zones drawn in and three launcher masks applied to
the visible part of an adaptive icon (72 of 108 dp). Needs Pillow only.

Example (the icons in images/):
    python3 tools/maskable_icon.py images/source/arti-2048.png images \\
        --cut-y 1520 --check docs/maskable-check.png
"""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

SAFE_CIRCLE = 66 / 108   # guaranteed visible circle of an adaptive icon
VISIBLE = 72 / 108       # visible square of an adaptive icon
WORK = 2048              # working size, scaled down at the end


def hex_colour(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def edge_points(alpha, until_y):
    """Left and right edge of the motif per row, above until_y."""
    points = []
    for y in range(0, until_y, 4):
        box = alpha.crop((0, y, alpha.width, y + 1)).getbbox()
        if box:
            points += [(box[0], y), (box[2], y)]
    return points


def enclosing_circle(points):
    """Smallest circle around the points, coarse grid search (good enough)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    best = None
    step = 32
    cx0, cy0 = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    while step >= 1:
        for dx in range(-8, 9):
            for dy in range(-8, 9):
                cx, cy = cx0 + dx * step, cy0 + dy * step
                r = max(math.hypot(x - cx, y - cy) for x, y in points)
                if best is None or r < best[2]:
                    best = (cx, cy, r)
        cx0, cy0 = best[0], best[1]
        step //= 2
    return best


def render(motif, colour, share, cut_y):
    alpha = motif.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    cx, cy, r = enclosing_circle(edge_points(alpha, cut_y or motif.height))
    s = (share * WORK / 2) / r
    if cut_y:
        missing = WORK - round(WORK / 2 + (motif.height - cy) * s)
        if missing > 0:
            extra = math.ceil(missing / s) + 8
            longer = Image.new('RGBA', (motif.width, motif.height + extra), (0, 0, 0, 0))
            longer.paste(motif, (0, 0))
            row = motif.crop((0, motif.height - 1, motif.width, motif.height))
            for y in range(motif.height, motif.height + extra):
                longer.paste(row, (0, y))
            motif = longer
    scaled = motif.resize((round(motif.width * s), round(motif.height * s)), Image.LANCZOS)
    icon = Image.new('RGBA', (WORK, WORK), colour)
    icon.alpha_composite(scaled, (round(WORK / 2 - cx * s), round(WORK / 2 - cy * s)))
    return icon, (cx, cy, r, s)


def check_sheet(icon, share, target):
    """Icon with zones, next to three typical launcher masks."""
    n = icon.width
    zones = icon.copy()
    d = ImageDraw.Draw(zones)
    for part, colour in ((0.80, (255, 255, 255, 255)), (SAFE_CIRCLE, (0, 0, 0, 255)),
                         (share, (0, 160, 145, 255))):
        rr = part * n / 2
        d.ellipse((n / 2 - rr, n / 2 - rr, n / 2 + rr, n / 2 + rr), outline=colour, width=3)
    half = VISIBLE * n / 2
    d.rectangle((n / 2 - half, n / 2 - half, n / 2 + half, n / 2 + half),
                outline=(232, 97, 90, 255), width=2)

    def masked(shape):
        m = Image.new('L', (n, n), 0)
        md = ImageDraw.Draw(m)
        if shape == 'circle':
            md.ellipse((0, 0, n, n), fill=255)
        elif shape == 'squircle':
            md.rounded_rectangle((0, 0, n, n), radius=n * 0.3, fill=255)
        else:  # drop: three round corners, bottom right square
            md.rounded_rectangle((0, 0, n, n), radius=n * 0.5, fill=255)
            md.rectangle((n / 2, n / 2, n, n), fill=255)
        a = round(n / 2 - half)
        visible = icon.crop((a, a, n - a, n - a)).resize((n, n), Image.LANCZOS)
        out = Image.new('RGBA', (n, n), (51, 51, 51, 255))
        out.paste(visible, (0, 0), m)
        return out

    sheet = Image.new('RGBA', (n * 4 + 60, n + 20), (51, 51, 51, 255))
    for i, part in enumerate([zones, masked('circle'), masked('squircle'), masked('drop')]):
        sheet.paste(part, (10 + i * (n + 13), 10))
    sheet.convert('RGB').save(target, optimize=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('source', type=Path, help='transparent PNG of the motif')
    ap.add_argument('out_dir', type=Path)
    ap.add_argument('--color', default='#f28d3d', help='background colour')
    ap.add_argument('--motif-share', type=float, default=0.56,
                    help='diameter of the circle around the motif, share of the width')
    ap.add_argument('--cut-y', type=int, default=0,
                    help='only rows above this one must fit into the circle')
    ap.add_argument('--check', type=Path, help='write a check sheet with zones and masks')
    args = ap.parse_args()

    motif = Image.open(args.source).convert('RGBA')
    icon, (cx, cy, r, s) = render(motif, hex_colour(args.color), args.motif_share, args.cut_y)
    print(f'motif circle around ({cx:.0f}, {cy:.0f}), r={r:.0f} px, scale {s:.3f}')
    for size in (512, 192):
        target = args.out_dir / f'icon-maskable-{size}.png'
        icon.resize((size, size), Image.LANCZOS).convert('RGB').save(target, optimize=True)
        print('written:', target)
    if args.check:
        check_sheet(icon.resize((512, 512), Image.LANCZOS), args.motif_share, args.check)
        print('check sheet:', args.check)


if __name__ == '__main__':
    main()
