"""Finds pop-in and pop-out while walking: pops.py BINARY OUT [--metres 60] [--step 0.25] [--routes street,promenade,cross] [--size 1440x900]
[--runner PATH] [--analyse-only]

Walks the eye along straight ways with the world stopped (the script never runs `wait` or `time`, so people, traffic, clock and wind stand
still), a picture every STEP metres. Then, for each picture B between A (before) and C (after), every 8x8 block of the half-size pictures
(16x16 px at full size) is matched to A and to C after a small motion search. A pop is a block that matches one neighbour well and the other
badly: the picture changed at once there and stayed so. Only the middle of the picture counts (not the outer quarters, nor the lowest third), where parallax stays within the search. Blocks next to each other are joined; what comes out is listed with where it is, how
big (full-size pixels), how strong and at which step, and a sheet of the 12 worst with before/after crops is saved as worst.png.
Run with /opt/homebrew/bin/python3.11 (needs numpy and Pillow). Prints one `POPS` line: pops of 24x24 px or more per 100 m walked."""
import json, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROUTES = {  # name: (x, y, z, yaw, dx, dz): the eye walks along (dx, dz), looking along yaw
    "street": (-12.5, 0.1, 60.0, 0.0, 0.0, -1.0),
    "promenade": (60.0, 0.1, 120.0, 90.0, -1.0, 0.0),
    "cross": (-60.0, 0.1, 100.0, 270.0, 1.0, 0.0),
}
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BLOCK, SEARCH, LOW, HIGH, FLAT = 8, 4, 3.5, 12.0, 6.0


def take(binary, out, name, metres, step, size, runner):
    x, y, z, yaw, dx, dz = ROUTES[name]
    n = int(metres / step) + 1
    done = 0
    while done < n:
        part = min(30, n - done)
        lines = ["lasting 1", "clock 16.6", "throng 0", f"look {yaw} 0"]
        for i in range(done, done + part):
            lines += [f"at {x + dx * step * i:.3f} {y} {z + dz * step * i:.3f}", f"shot {out}/{name}-{1000 + i}.png"]
        script = out / f"{name}-{done}.txt"
        script.write_text("\n".join(lines) + "\n")
        cmd = ([runner] if runner else []) + [str(binary), "--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt",
                                              "--script", str(script), "--size", size]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
        if r.returncode:
            sys.exit((r.stdout + r.stderr)[-500:])
        done += part
    return n


def grey(p):
    im = Image.open(p).convert("L")
    return np.asarray(im.resize((im.width // 2, im.height // 2), Image.BILINEAR), dtype=np.float32)


def block_err(b, a):
    """Per block, the least mean absolute difference over shifts of a within +-SEARCH px."""
    h, w = b.shape
    bh, bw = h // BLOCK, w // BLOCK
    best = np.full((bh, bw), 1e9, dtype=np.float32)
    pad = np.pad(a, SEARCH, mode="edge")
    for dy in range(-SEARCH, SEARCH + 1):
        for dx in range(-SEARCH, SEARCH + 1):
            s = pad[SEARCH + dy:SEARCH + dy + h, SEARCH + dx:SEARCH + dx + w]
            d = np.abs(b - s)[:bh * BLOCK, :bw * BLOCK].reshape(bh, BLOCK, bw, BLOCK).mean(axis=(1, 3))
            best = np.minimum(best, d)
    return best


def components(mask):
    """4-connected groups of true blocks: lists of (row, col)."""
    seen = np.zeros_like(mask)
    out = []
    for r, c in zip(*np.nonzero(mask)):
        if seen[r, c]:
            continue
        stack, got = [(r, c)], []
        seen[r, c] = True
        while stack:
            y, x = stack.pop()
            got.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        out.append(got)
    return out


def analyse(out, name, n, step):
    pops = []
    g = [grey(out / f"{name}-{1000 + i}.png") for i in range(n)]
    for i in range(1, n - 1):
        ea, ec = block_err(g[i], g[i - 1]), block_err(g[i], g[i + 1])
        for side, bad, good in (("in", ea, ec), ("out", ec, ea)):
            # Changed at once against one neighbour, and settled against the other.
            mask = (bad > HIGH) & (good < LOW) & (bad - good > FLAT)
            # Only the middle: the sides and the near ground sweep by faster than the search reaches, and are not pops.
            h_, w_ = mask.shape
            mask[:, :w_ // 4] = False
            mask[:, w_ - w_ // 4:] = False
            mask[h_ * 2 // 3:, :] = False
            for comp in components(mask):
                rows, cols = [p[0] for p in comp], [p[1] for p in comp]
                h, w = (max(rows) - min(rows) + 1) * BLOCK * 2, (max(cols) - min(cols) + 1) * BLOCK * 2
                s = float(np.mean([bad[p] - good[p] for p in comp]))
                pops.append({"route": name, "step": int(i), "metres": round(i * step, 2), "side": side, "x": int(min(cols)) * BLOCK * 2, "y": int(min(rows)) * BLOCK * 2,
                             "w": int(w), "h": int(h), "strength": round(s, 1), "px": len(comp) * (BLOCK * 2) ** 2,
                             "from": i - 1 if side == "in" else i, "to": i if side == "in" else i + 1})
    return pops


def sheet(out, pops):
    worst = sorted(pops, key=lambda p: -(p["strength"] * p["px"]))[:12]
    sheet_ = Image.new("RGB", (4 * (2 * 160 + 8), 3 * 190), (20, 20, 20))
    for k, p in enumerate(worst):
        a = Image.open(out / f"{p['route']}-{1000 + p['from']}.png").convert("RGB")
        b = Image.open(out / f"{p['route']}-{1000 + p['to']}.png").convert("RGB")
        cx, cy = p["x"] + p["w"] // 2, p["y"] + p["h"] // 2
        x0, y0 = min(max(cx - 80, 0), a.width - 160), min(max(cy - 80, 0), a.height - 160)
        box = (x0, y0, x0 + 160, y0 + 160)
        ox, oy = (k % 4) * (2 * 160 + 8), (k // 4) * 190
        sheet_.paste(a.crop(box), (ox, oy))
        sheet_.paste(b.crop(box), (ox + 160, oy))
    sheet_.save(out / "worst.png")
    return worst


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    binary, out = pathlib.Path(a[0]).resolve(), pathlib.Path(a[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    metres, step = float(opt("--metres", 60)), float(opt("--step", 0.25))
    routes, size, runner = opt("--routes", "street,promenade,cross").split(","), opt("--size", "1440x900"), opt("--runner", "")
    pops, walked = [], 0.0
    for name in routes:
        n = int(metres / step) + 1 if "--analyse-only" in a else take(binary, out, name, metres, step, size, runner)
        pops += analyse(out, name, n, step)
        walked += metres
    (out / "pops.json").write_text(json.dumps(pops, indent=1))
    big = [p for p in pops if p["w"] >= 24 and p["h"] >= 24]
    worst = sheet(out, pops) if pops else []
    for p in worst:
        print(f"  {p['route']} {p['metres']} m {p['side']}: {p['w']}x{p['h']} px at ({p['x']},{p['y']}) strength {p['strength']}")
    print(f"POPS total={len(pops)} over24x24={len(big)} per100m={100.0 * len(big) / walked:.1f} walked={walked:.0f}m")


main()
