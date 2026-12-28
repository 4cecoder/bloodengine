"""Zebra stripes on a car body: how car makers judge a surface. Reads the OBJ that `carview` writes and draws paint under a
striped sky, from a few sides. A kink in a surface shows as a stripe that bends sharply or breaks; a smooth panel shows stripes
that flow. Usage: zebra.py CAR.obj OUT.png"""
import sys
import numpy as np
from PIL import Image

def load(path):
    v, n, tris = [], [], []
    group = ""
    for line in open(path):
        t = line.split()
        if not t: continue
        if t[0] == "v": v.append([float(x) for x in t[1:4]])
        elif t[0] == "vn": n.append([float(x) for x in t[1:4]])
        elif t[0] == "g": group = t[1]
        elif t[0] == "f":
            idx = [int(x.split("/")[0]) - 1 for x in t[1:4]]
            tris.append((idx, group))
    return np.array(v), np.array(n), tris

def render(v, n, tris, eye, target, w=800, h=450, fov=30.0):
    # World: x nose, y up, z across. Camera looks from eye at target.
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    rel = v - eye
    cx, cy, cz = rel @ r, rel @ u, rel @ f
    s = (h / 2) / np.tan(np.radians(fov) / 2)
    px = w / 2 + s * cx / np.maximum(cz, 1e-3)
    py = h / 2 - s * cy / np.maximum(cz, 1e-3)
    img = np.full((h, w, 3), 235, np.uint8)
    img[:] = (np.array([228, 232, 236]))
    depth = np.full((h, w), 1e9)
    for idx, group in tris:
        a, b, c = idx
        if min(cz[a], cz[b], cz[c]) < 0.05: continue
        x0, x1 = int(max(min(px[idx]), 0)), int(min(max(px[idx]) + 1, w))
        y0, y1 = int(max(min(py[idx]), 0)), int(min(max(py[idx]) + 1, h))
        if x1 <= x0 or y1 <= y0: continue
        d = (py[b] - py[c]) * (px[a] - px[c]) + (px[c] - px[b]) * (py[a] - py[c])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        l1 = ((py[b] - py[c]) * (X - px[c]) + (px[c] - px[b]) * (Y - py[c])) / d
        l2 = ((py[c] - py[a]) * (X - px[c]) + (px[a] - px[c]) * (Y - py[c])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any(): continue
        z = l1 * cz[a] + l2 * cz[b] + l3 * cz[c]
        nn = l1[..., None] * n[a] + l2[..., None] * n[b] + l3[..., None] * n[c]
        nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-6)
        pos = l1[..., None] * v[a] + l2[..., None] * v[b] + l3[..., None] * v[c]
        view = pos - eye; view /= np.linalg.norm(view, axis=-1, keepdims=True)
        refl = view - 2 * (view * nn).sum(-1, keepdims=True) * nn
        ok = m & (z < depth[y0:y1, x0:x1])
        paint = group.startswith("Car") and group != "CarGlass" or group in ("PaintBlue",)
        if paint:
            # Stripes in the azimuth of the reflected ray, fine in elevation: a studio ceiling of light bars.
            # Bars of light running along the car, set round it: the angle of the reflected ray about the car's own long axis.
            az = np.arctan2(refl[..., 2], refl[..., 1])
            # Surfaces facing the car's ends reflect along its axis, where those bars fan out: they get upright bars instead.
            az = np.where(np.abs(refl[..., 0]) > 0.7, 2.2 * refl[..., 2] + 0.9 * refl[..., 1], az)
            stripe = (np.floor(az / np.pi * 14.0) % 2).astype(float)
            col = (stripe[..., None] * np.array([235, 235, 235]) + (1 - stripe[..., None]) * np.array([25, 25, 30]))
        elif group in ("Pane", "Glass", "CarGlass"):
            col = np.zeros(nn.shape) + np.array([70, 95, 110])
        else:
            col = np.zeros(nn.shape) + np.array([70, 70, 70])
        img[y0:y1, x0:x1][ok] = col[ok].astype(np.uint8)
        depth[y0:y1, x0:x1][ok] = z[ok]
    return img

if __name__ == "__main__":
    v, n, tris = load(sys.argv[1])
    c = np.array([0.0, 0.75, 0.0])
    views = [(np.array([0, 1.0, -6.5]), c), (np.array([5.0, 1.6, -4.0]), c), (np.array([-5.0, 1.6, 4.0]), c), (np.array([0.0, 7.0, 0.1]), c)]
    tiles = [render(v, n, tris, e, t) for e, t in views]
    top = np.concatenate(tiles[:2], axis=1); bot = np.concatenate(tiles[2:], axis=1)
    Image.fromarray(np.concatenate([top, bot], axis=0)).save(sys.argv[2])
