"""Pops of a walk, one step at a time: pops3.py BINARY OUT [--without cross] [--runner "zsh one-long.sh"] [--analyse-only]

The camera stands still in the middle of a route and `lodeye` walks along it, a picture each step with no settling of what streams in (`settling 0`):
what changes between two pictures is what the walk changed, and nothing else (the picture is still: the same noise, no motion to match). Routes: street
and promenade at 0.5 m a step over 30 m, and a ride at 30 km/h (a step of 2 m, 0.24 s) over 60 m. A pop is a group of 4 or more 8x8 blocks that change
by over 12 grey levels. Prints per route: pops per 100 m, and the most blocks changing in one step. Needs python3.11 with numpy and Pillow."""
import json, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROUTES = {  # name: (x, z, yaw, dx, dz, step, metres)
    "street": (-12.5, 60.0, 0.0, 0.0, -1.0, 0.5, 30),
    "promenade": (60.0, 120.0, 90.0, -1.0, 0.0, 0.5, 30),
    "ride": (-12.5, 90.0, 0.0, 0.0, -1.0, 2.0, 60),
}
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
BLOCK, LEVEL, MIN_BLOCKS = 8, 12.0, 4


def grey(p):
    return np.asarray(Image.open(p).convert("L"), dtype=np.float32)


def pops_of(a, b):
    h, w = a.shape
    bh, bw = h // BLOCK, w // BLOCK
    mask = np.abs(a - b)[:bh * BLOCK, :bw * BLOCK].reshape(bh, BLOCK, bw, BLOCK).mean(axis=(1, 3)) > LEVEL
    seen, found = np.zeros_like(mask), []
    for r, c in zip(*np.nonzero(mask)):
        if seen[r, c]:
            continue
        stack, n = [(r, c)], 0
        seen[r, c] = True
        while stack:
            y, x = stack.pop()
            n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < bh and 0 <= xx < bw and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        if n >= MIN_BLOCKS:
            found.append(n)
    return found


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    binary, out = pathlib.Path(a[0]).resolve(), pathlib.Path(a[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    without, runner, size = opt("--without", ""), opt("--runner", "").split(), opt("--size", "960x600")
    total, walked = 0, 0
    for name, (x, z, yaw, dx, dz, step, metres) in ROUTES.items():
        n = int(metres / step) + 1
        if "--analyse-only" not in a:
            mid = metres / 2
            lines = ["lasting 1", "clock 16.6", "throng 0", f"look {yaw} 0", f"at {x + dx * mid:.3f} 0.1 {z + dz * mid:.3f}",
                     f"lodeye {x:.3f} 0.1 {z:.3f}", f"shot {out}/{name}-warm.png", "settling 0"] + ([f"without {without}"] if without else [])
            for i in range(n):
                lines += [f"lodeye {x + dx * step * i:.3f} 0.1 {z + dz * step * i:.3f}", f"shot {out}/{name}-{1000 + i}.png"]
            (out / f"{name}.txt").write_text("\n".join(lines) + "\n")
            r = subprocess.run(runner + [str(binary), "--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt",
                                         "--script", str(out / f"{name}.txt"), "--size", size], cwd=ROOT, capture_output=True, text=True, timeout=900)
            if r.returncode:
                sys.exit((r.stdout + r.stderr)[-500:])
        found = [pops_of(grey(out / f"{name}-{1000 + i}.png"), grey(out / f"{name}-{1001 + i}.png")) for i in range(2, n - 1)]
        count, worst = sum(len(f) for f in found), max(sum(f) for f in found)
        print(f"POPS {name}: {count} pops in {metres - 2 * step:.0f} m = {100.0 * count / (metres - 2 * step):.1f} per 100 m; most blocks changing in one step {worst}")
        total += count
        walked += metres - 2 * step
    print(f"POPS all: {100.0 * total / walked:.1f} per 100 m")


main()
