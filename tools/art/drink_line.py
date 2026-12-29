#!/usr/bin/env python3
"""Checks a drink's colour along its vertical middle line in a picture: `drink_line.py IMAGE X Y_TOP Y_BOTTOM`
(pixel columns and rows of the drink's surface and foot). Between 10 % and 90 % of that height the hue may change by less than 12
degrees and the brightness by less than 25 %. (Not 6: the table and the sky beside the glass light it from below and from the side, which
really does turn the colour a little down its length.) Prints the numbers; exits 1 when it fails. Needs ImageMagick."""
import colorsys, re, subprocess, sys

def column(img, x, y0, y1):
    out = subprocess.run(["magick", img, "-crop", f"1x{y1 - y0 + 1}+{x}+{y0}", "+repage", "txt:-"], capture_output=True, text=True, check=True).stdout
    px = []
    for line in out.splitlines()[1:]:
        m = re.search(r"\((\d+),(\d+),(\d+)", line)
        if m: px.append(tuple(int(v) / 255 for v in m.groups()))
    return px

def main():
    img, x, top, bottom = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    h = bottom - top
    px = column(img, x, top + int(0.1 * h), top + int(0.9 * h))
    hs = [colorsys.rgb_to_hsv(*p) for p in px]
    hue = [v[0] * 360 for v in hs]
    bright = [max(p) for p in px]
    dh = max(hue) - min(hue)
    db = (max(bright) - min(bright)) / max(max(bright), 1e-6)
    print(f"hue {min(hue):.1f}..{max(hue):.1f} (change {dh:.1f} deg), brightness {min(bright):.2f}..{max(bright):.2f} (change {db * 100:.0f} %)")
    sys.exit(0 if dh < 12 and db < 0.25 else 1)

main()
