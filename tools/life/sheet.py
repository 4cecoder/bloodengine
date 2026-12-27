"""Contact sheets of life_demo's frames, in out/: faces.png (the face) and idle.png (three people, four times).

usage: sheet.py out_dir [faces|idle|eyes]
"""

import glob
import os
import re
import sys
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import render

FACE = (-0.1, 0.1, 0.12, 0.38, 1300)
EYES = (-0.075, 0.075, 0.235, 0.325, 3200)


def key(path):
    return int(re.search(r"face_(\d+)_", path).group(1)), path


def one(args):
    path, window, label = args
    v, n, tri, col = render.load(path)
    tmp = path + ".png"
    render.render(v, n, tri, col, *window[:4], window[4], tmp)
    im = Image.open(tmp).convert("RGB")
    ImageDraw.Draw(im).text((6, 4), label, fill=(255, 255, 255))
    os.remove(tmp)
    return np.array(im)


def grid(images, columns):
    rows = [np.hstack(images[i:i + columns] + [np.zeros_like(images[0])] * (columns - len(images[i:i + columns])))
            for i in range(0, len(images), columns)]
    return np.vstack(rows)


if __name__ == "__main__":
    out, what = sys.argv[1], sys.argv[2]
    if what in ("faces", "eyes"):
        paths = sorted(glob.glob(f"{out}/face_*.obj"), key=key)
        window = FACE if what == "faces" else EYES
        jobs = [(p, window, os.path.basename(p)[5:-4]) for p in paths]
        with get_context("fork").Pool(4) as pool:
            images = pool.map(one, jobs)
        Image.fromarray(grid(images, 5 if what == "faces" else 3)).save(f"{out}/{what}.png")
    elif what == "moods":
        paths = sorted(glob.glob(f"{out}/mood_*.obj"))
        jobs = [(p, FACE, os.path.basename(p)[5:-4]) for p in paths]
        with get_context("fork").Pool(4) as pool:
            images = pool.map(one, jobs)
        Image.fromarray(grid(images, 5)).save(f"{out}/moods.png")
    else:
        paths = sorted(glob.glob(f"{out}/idle_*s.obj"), key=lambda p: int(re.search(r"idle_(\d+)s", p).group(1)))
        window = (-1.6, 1.6, -0.05, 1.85, 300)
        jobs = [(p, window, os.path.basename(p)[5:-4]) for p in paths]
        with get_context("fork").Pool(4) as pool:
            images = pool.map(one, jobs)
        Image.fromarray(grid(images, 2)).save(f"{out}/idle.png")
