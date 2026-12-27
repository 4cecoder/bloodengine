"""Previews life_demo's OBJ files as PNG: a z-buffer of splatted triangles, coloured by material. Not a renderer.

usage: render.py in.obj out.png x0 x1 y0 y1 pixels_per_metre [first_person last_person]
       (looking down -z at the window; persons are the `o`-less groups of the file, split by vertex count)
"""

import sys

import numpy as np
from PIL import Image

COLOURS = {
    "skin": (205, 160, 140), "left_eye_inside": (60, 90, 130), "right_eye_inside": (60, 90, 130),
    "left_eye_outside": (240, 240, 240), "right_eye_outside": (240, 240, 240),
    "teeth": (245, 245, 235), "tongue": (190, 80, 90),
}


def load(path):
    v, n, tri, col, mat = [], [], [], [], "skin"
    for line in open(path):
        w = line.split()
        if not w:
            continue
        if w[0] == "v":
            v.append([float(x) for x in w[1:4]])
        elif w[0] == "vn":
            n.append([float(x) for x in w[1:4]])
        elif w[0] == "usemtl":
            mat = w[1]
        elif w[0] == "f":
            tri.append([int(x.split("/")[0]) - 1 for x in w[1:4]])
            col.append(COLOURS[mat])
    return np.array(v), np.array(n), np.array(tri), np.array(col, float)


def render(v, n, tri, col, x0, x1, y0, y1, scale, out):
    width, height = int((x1 - x0) * scale), int((y1 - y0) * scale)
    t = v[tri]
    keep = (t[:, :, 0].max(1) > x0) & (t[:, :, 0].min(1) < x1) & (t[:, :, 1].max(1) > y0) & (t[:, :, 1].min(1) < y1)
    flat = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    keep &= flat[:, 2] > 0
    tri, col = tri[keep], col[keep]
    size = np.ptp(v[tri], axis=1).max(1)
    k = int(min(size.max() * scale * 1.5 + 2, 60))
    z = np.full(width * height, -1e9)
    img = np.full((width * height, 3), 25.0)
    light = np.array([0.35, 0.45, 0.82])
    light /= np.linalg.norm(light)
    for i in range(k + 1):
        for j in range(k + 1 - i):
            a, b = i / k, j / k
            w = (1 - a - b, a, b)
            p = sum(v[tri[:, c]] * w[c] for c in range(3))
            nn = sum(n[tri[:, c]] * w[c] for c in range(3))
            nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
            shade = 0.28 + 0.72 * np.clip(nn @ light, 0, 1)
            x = ((p[:, 0] - x0) * scale).astype(int)
            y = ((y1 - p[:, 1]) * scale).astype(int)
            ok = (x >= 0) & (x < width) & (y >= 0) & (y < height)
            q = y[ok] * width + x[ok]
            d = p[ok, 2]
            order = np.argsort(d)
            q, d = q[order], d[order]
            idx = np.nonzero(ok)[0][order]
            z_here = z[q]
            win = d >= z_here
            q, d, idx = q[win], d[win], idx[win]
            z[q] = d
            img[q] = col[idx] * shade[idx][:, None]
    Image.fromarray(img.reshape(height, width, 3).astype(np.uint8)).save(out)


if __name__ == "__main__":
    path, out = sys.argv[1:3]
    x0, x1, y0, y1, scale = [float(x) for x in sys.argv[3:8]]
    v, n, tri, col = load(path)
    if len(sys.argv) > 8:
        first, last, count = int(sys.argv[8]), int(sys.argv[9]), int(sys.argv[10])
        per = len(v) // count
        lo, hi = first * per, (last + 1) * per
        sel = (tri.min(1) >= lo) & (tri.max(1) < hi)
        tri, col = tri[sel], col[sel]
    render(v, n, tri, col, x0, x1, y0, y1, scale, out)
