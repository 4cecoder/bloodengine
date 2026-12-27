"""The three people of idle_Ns.obj on top of each other, one in red, one in green and one in blue: where they
differ shows as colour, and where they agree as white.

usage: overlay.py in.obj out.png
"""

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import render

PEOPLE = 3
X0, X1, Y0, Y1, SCALE = -0.45, 0.45, -0.02, 1.8, 520

if __name__ == "__main__":
    path, out = sys.argv[1:3]
    v, n, tri, col = render.load(path)
    per = len(v) // PEOPLE
    channels = []
    for k in range(PEOPLE):
        sel = (tri.min(1) >= k * per) & (tri.max(1) < (k + 1) * per)
        shifted = v.copy()
        shifted[:, 0] -= (k - 1) * 1.1
        tmp = out + ".tmp.png"
        render.render(shifted, n, tri[sel], col[sel], X0, X1, Y0, Y1, SCALE, tmp)
        im = np.array(Image.open(tmp).convert("L")).astype(float)
        os.remove(tmp)
        channels.append(np.where(im > 30, im, 0))
    img = np.stack(channels, axis=2)
    Image.fromarray(np.clip(img * 1.3, 0, 255).astype(np.uint8)).save(out)
