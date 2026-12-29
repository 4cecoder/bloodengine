"""Pops by pairs: pops2.py BINARY OUT [--metres 20] [--step 0.25] [--routes street,promenade] [--size 960x600] [--runner PATH] [--analyse-only]
[--blame N] [--without cross]

The camera stands at one place for each pair, and two pictures are taken from it: one with levels, tiles, plants and people chosen from where
the eye is at step k (`lodeye`), one from where it is at step k+1. Nothing else changes, so every difference between them is a pop and there is
no motion to match. Differences are found per 8x8 block and joined; a pop is a group of at least 2x2 blocks changing by more than 12 grey levels.
`--blame N` takes the N worst steps again with one kind of thing left out at a time (shadows, things, plants, city, lawn, people, sea) and says
which kinds took the pop away: that is what it was. Prints one `POPS` line (pops per 100 m walked) and the kinds. Run with
/opt/homebrew/bin/python3.11 (numpy, Pillow)."""
import json, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROUTES = {  # name: (x, y, z, yaw, dx, dz)
    "street": (-12.5, 0.1, 60.0, 0.0, 0.0, -1.0),
    "promenade": (60.0, 0.1, 120.0, 90.0, -1.0, 0.0),
}
KINDS = ["shadows", "things", "plants", "city", "lawn", "people", "sea"]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BLOCK, LEVEL, MIN_BLOCKS = 8, 12.0, 4


def run(binary, script, size, runner):
    cmd = (runner.split() if runner else []) + [str(binary), "--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt",
                                          "--script", str(script), "--size", size]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
    if r.returncode:
        sys.exit((r.stdout + r.stderr)[-500:])


def pair_script(out, name, steps, step, tag, without, size, runner, binary):
    x, y, z, yaw, dx, dz = ROUTES[name]
    for c in range(0, len(steps), 12):
        lines = ["lasting 1", "clock 16.6", "throng 0", f"look {yaw} 0"] + ([f"without {' '.join(without)}"] if without else [])
        for k in steps[c:c + 12]:
            p = lambda i: (x + dx * step * i, z + dz * step * i)
            lines.append(f"at {p(k)[0]:.3f} {y} {p(k)[1]:.3f}")
            for j, i in enumerate((k, k + 1)):
                lines += [f"lodeye {p(i)[0]:.3f} {y} {p(i)[1]:.3f}", f"shot {out}/{tag}{name}-{k}-{'ab'[j]}.png"]
        f = out / f"{tag}{name}-{c}.txt"
        f.write_text("\n".join(lines) + "\n")
        run(binary, f, size, runner)


def grey(p):
    return np.asarray(Image.open(p).convert("L"), dtype=np.float32)


def pops_of(a, b):
    h, w = a.shape
    bh, bw = h // BLOCK, w // BLOCK
    d = np.abs(a - b)[:bh * BLOCK, :bw * BLOCK].reshape(bh, BLOCK, bw, BLOCK).mean(axis=(1, 3))
    mask = d > LEVEL
    seen = np.zeros_like(mask)
    found = []
    for r, c in zip(*np.nonzero(mask)):
        if seen[r, c]:
            continue
        stack, got = [(r, c)], []
        seen[r, c] = True
        while stack:
            y, x = stack.pop()
            got.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < bh and 0 <= xx < bw and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        if len(got) >= MIN_BLOCKS:
            ys, xs = [g[0] for g in got], [g[1] for g in got]
            found.append({"x": int(min(xs)) * BLOCK, "y": int(min(ys)) * BLOCK, "w": int(max(xs) - min(xs) + 1) * BLOCK, "h": int(max(ys) - min(ys) + 1) * BLOCK,
                          "blocks": len(got), "strength": round(float(np.mean([d[g] for g in got])), 1)})
    return found


def analyse(out, name, steps, tag=""):
    res = {}
    for k in steps:
        res[k] = pops_of(grey(out / f"{tag}{name}-{k}-a.png"), grey(out / f"{tag}{name}-{k}-b.png"))
    return res


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    binary, out = pathlib.Path(a[0]).resolve(), pathlib.Path(a[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    metres, step, size, runner = float(opt("--metres", 20)), float(opt("--step", 0.25)), opt("--size", "960x600"), opt("--runner", "")
    blame = int(opt("--blame", 0))
    only = opt("--kinds", ",".join(KINDS)).split(",")
    always = [w for w in opt("--without", "").split(",") if w]
    n = int(metres / step)
    report = {"pops": 0, "walked": 0.0, "worst": [], "blame": {}}
    for name in opt("--routes", "street,promenade").split(","):
        steps = list(range(n))
        if "--analyse-only" not in a and "--reuse" not in a:
            pair_script(out, name, steps, step, "", always, size, runner, binary)
        res = analyse(out, name, steps)
        report["pops"] += sum(len(v) for v in res.values())
        report["walked"] += metres
        worst = sorted(res, key=lambda k: -sum(p["blocks"] * p["strength"] for p in res[k]))[:blame or 3]
        report["worst"] += [(name, k, sum(p["blocks"] for p in res[k])) for k in worst]
        if blame and "--analyse-only" not in a:
            for kind in KINDS:
                if kind in only:
                    pair_script(out, name, worst, step, f"no-{kind}-", always + [kind], size, runner, binary)
        if blame:
            for k in worst:
                base = sum(p["blocks"] for p in res[k])
                for kind in KINDS:
                    r = pops_of(grey(out / f"no-{kind}-{name}-{k}-a.png"), grey(out / f"no-{kind}-{name}-{k}-b.png"))
                    gone = base - sum(p["blocks"] for p in r)
                    if gone > 0:
                        report["blame"][kind] = report["blame"].get(kind, 0) + gone
    (out / "pops2.json").write_text(json.dumps(report, indent=1))
    print("worst steps (route, step, blocks):", report["worst"])
    print("blocks changed at once by kind:", report["blame"])
    print(f"POPS count={report['pops']} per100m={100.0 * report['pops'] / report['walked']:.1f} walked={report['walked']:.0f}m")


main()
