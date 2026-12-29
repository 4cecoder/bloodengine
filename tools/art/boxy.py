"""How boxy is each kind of thing? boxy.py BINARY [--dumps FOLDER] [--top N] [--md FILE]

Runs the game's script word `boxes FILE` on the hospital, Windsor Tower and the mall (about 8 s each), reads every thing's blocks and scores each kind
0 (a joiner made it) to 100 (a cardboard box), then ranks them by score weighted by how many there are and how near a door they stand, since
people walk to doors. Writes docs/art/BOXY.md with the top of the ranking and names the remedy for each. `--dumps` reuses dump files.

The score adds up, each part 0 to its weight:
  flat    30  share of the surface in big flat plain faces (over 0.04 m2, on a box, soft box or board; round forms don't count)
  build   20  one or two visible blocks is one box; four or fewer is still few (a Hull is only the stopping box, not seen near)
  round   10  sizes in round numbers (multiples of 5 cm, to a millimetre) among the big blocks
  fill    15  how much of its bounding box its silhouette fills from the front and side (a table's legs leave the box empty)
  stuff   10  only one stuff
  plain   10  share of the surface in a `Plain` material (assets/materials.txt)
  colour   5  saturated, near-black or near-white albedo on the big surfaces
"""
import collections, math, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
PLACES = ["windsor", "hospital", "mall"]
WINDSOR_ARGS = ["--grounds", "assets/world/windsor_graded.txt"]


def materials():
    out = {}
    for line in (ROOT / "assets/materials.txt").read_text().splitlines():
        w = line.split()
        if len(w) >= 8 and not line.startswith("#"):
            out[w[0]] = (tuple(map(float, w[1:4])), float(w[4]), w[7])
    return out


MAT = materials()


def dump(binary, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for p in PLACES:
        f = folder / f"boxes-{p}.txt"
        script = folder / f"boxes-{p}.script"
        script.write_text(f"lasting 1\nboxes {f}\n")
        args = [str(binary), "--place", f"assets/world/{p}.txt"] + (WINDSOR_ARGS if p == "windsor" else []) + ["--script", str(script)]
        done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
        if done.returncode:
            sys.exit(f"{p}: " + (done.stdout + done.stderr)[-500:])


class Block:
    def __init__(s, w):
        s.stuff, s.form, s.param = w[0], w[1], float(w[2])
        s.sx, s.sy, s.sz, s.x, s.y, s.z, s.turn, s.rise = map(float, w[3:11])

    @property
    def round_form(s):
        return s.form in ("drum", "taper", "rod", "ball", "dome", "bowl", "ring", "hoop", "shade", "flask", "other")

    def faces(s):
        """(area, is flat plain) for the three face pairs."""
        a = [(s.sy * s.sz, 0), (s.sx * s.sz, 1), (s.sx * s.sy, 2)]
        return [(2 * ar, ar > 0.04 and not s.round_form) for ar, _ in a]

    def area(s):
        if s.round_form:
            return math.pi * max(s.sx, s.sz) * 0.5 * (max(s.sx, s.sz) * 0.5 + s.sy) * 2 * 0.8
        return 2 * (s.sx * s.sy + s.sy * s.sz + s.sx * s.sz)


def read(files):
    kinds = collections.OrderedDict()
    items = collections.defaultdict(list)
    cur = None
    for f in files:
        for line in pathlib.Path(f).read_text().splitlines():
            w = line.split()
            if w[0] == "kind":
                cur = w[1] if w[1] not in kinds else None
                if cur: kinds[cur] = []
            elif w[0] == "block" and cur:
                kinds[cur].append(Block(w[1:]))
            elif w[0] == "item":
                items[w[1]].append(float(w[4]))
    return kinds, items


def bounds(bl):
    xs = [(b.x - max(b.sx, b.sz) * .5 if b.turn else b.x - b.sx * .5, b.x + max(b.sx, b.sz) * .5 if b.turn else b.x + b.sx * .5) for b in bl]
    zs = [(b.z - max(b.sx, b.sz) * .5 if b.turn else b.z - b.sz * .5, b.z + max(b.sx, b.sz) * .5 if b.turn else b.z + b.sz * .5) for b in bl]
    ys = [(b.y, b.y + b.sy + abs(b.rise) * .5) for b in bl]
    return xs, ys, zs


def silhouette_fill(bl):
    """Mean over the front and side views of silhouette area over bounding rectangle, on a 2.5 cm grid."""
    xs, ys, zs = bounds(bl)
    cell = 0.025
    fills = []
    for lo_hi in (xs, zs):
        u0, u1 = min(a for a, _ in lo_hi), max(b for _, b in lo_hi)
        v0, v1 = min(a for a, _ in ys), max(b for _, b in ys)
        nu, nv = max(int((u1 - u0) / cell), 1), max(int((v1 - v0) / cell), 1)
        if nu * nv > 400000:
            continue
        m = bytearray(nu * nv)
        for (a, b), (c, d) in zip(lo_hi, ys):
            for i in range(int((a - u0) / cell), min(int((b - u0) / cell + .999), nu)):
                for j in range(int((c - v0) / cell), min(int((d - v0) / cell + .999), nv)):
                    m[i * nv + j] = 1
        fills.append(sum(m) / (nu * nv))
    return sum(fills) / len(fills) if fills else 1.0


def saturated(rgb):
    hi, lo = max(rgb), min(rgb)
    return hi > 0.3 and (hi - lo) / hi > 0.6


def score(bl):
    seen = [b for b in bl if b.form != "hull"]
    if not seen:
        seen = bl
    # What shows near: fine boxes and top boards are the detail a hull's box stands in for.
    area = sum(b.area() for b in seen) or 1e-9
    flat = 0.0
    for b in seen:
        if b.round_form:
            continue
        for ar, big in b.faces():
            if big:
                flat += ar
    flat_share = min(flat / area, 1.0)
    # Boards, tops and fine boxes carry grain and eased edges; they are less flat than a plain box.
    treated = sum(b.area() for b in seen if b.form in ("board", "top", "fine", "soft") and not b.round_form) / area
    flat_share *= 1.0 - 0.35 * treated
    n = len(seen)
    build = 1.0 if n <= 2 else 0.7 if n <= 4 else 0.4 if n <= 7 else 0.15 if n <= 12 else 0.0
    big = sorted(seen, key=lambda b: -b.sx * b.sy * b.sz)[:4]
    rnd = [abs(v * 20 - round(v * 20)) < 0.05 for b in big for v in (b.sx, b.sy, b.sz) if v > 0.08]
    round_share = sum(rnd) / len(rnd) if rnd else 0.0
    fill = silhouette_fill(seen)
    fill_s = max(0.0, min((fill - 0.55) / 0.45, 1.0))
    one = 1.0 if len({b.stuff for b in seen}) == 1 else 0.5 if len({b.stuff for b in seen}) == 2 else 0.0
    plain = sum(b.area() for b in seen if MAT.get(b.stuff, (0, 0, ""))[2] == "Plain") / area
    col = 0.0
    for b in sorted(seen, key=lambda b: -b.area())[:3]:
        rgb = MAT.get(b.stuff, ((.5, .5, .5), 0, ""))[0]
        if saturated(rgb) or max(rgb) < 0.04 or min(rgb) > 0.8:
            col += 1 / 3
    parts = dict(flat=30 * flat_share, build=20 * build, round=10 * round_share, fill=15 * fill_s, stuff=10 * one, plain=10 * plain, colour=5 * col)
    return sum(parts.values()), parts, n, fill


def remedy(kind, bl, parts):
    k = kind
    r = []
    table = [("bed", "frame with headboard and footboard posts, mattress edge with piping, pillows that sag, a folded duvet, legs"),
             ("sofa", "cushions with seams that sag and bulge, arms rolled, plinth feet"), ("couch", "cushions with seams that sag and bulge, arms rolled, feet"),
             ("armchair", "cushion with seams, arms, turned feet"), ("chair", "legs, a shaped seat and back, rails"), ("stool", "turned legs and a dished seat"),
             ("table", "top 22-35 mm overhanging an apron 70-90 mm on legs"), ("desk", "top 25 mm on an apron with a drawer, panel legs"),
             ("counter", "plinth set back 50 mm, doors recessed with gaps, overhanging worktop 20-40 mm"), ("cabinet", "doors 16-22 mm in a 20 mm frame with 2-3 mm gaps, handles, plinth"),
             ("wardrobe", "two doors in a frame, a plinth, a cornice, handles, a gap"), ("shelf", "boards on uprights, books and boxes of different height, lean and colour"),
             ("bookcase", "uprights and boards, books differing in height, lean and colour"), ("unit", "panels with 3 mm gaps, recessed doors, handles, plinth"),
             ("locker", "louvres, door frames, handles, feet"), ("cart", "rails, trays, wheels"), ("trolley", "tube frame, shelves, wheels"), ("bin", "round form with a lid and rim"),
             ("lamp", "lathe-turned base, shade, cord"), ("frame", "moulding round a mount"), ("plant", "round pot with a rim, soil, leaves"), ("planter", "rim and relief")]
    for key, text in table:
        if key in k:
            r.append(text)
            break
    if not r:
        r.append("split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear")
    if parts["stuff"] >= 9:
        r.append("second material")
    if parts["colour"] >= 3:
        r.append("muted natural colour")
    return "; ".join(r)


def rank(binary, folder, dumps):
    if not dumps:
        dump(binary, folder)
    kinds, items = read([folder / f"boxes-{p}.txt" for p in PLACES])
    out = []
    for kind, bl in kinds.items():
        if not bl or kind not in items:
            continue
        xs, ys, zs = bounds(bl)
        if max(max(b for _, b in xs) - min(a for a, _ in xs), max(b for _, b in zs) - min(a for a, _ in zs)) > 6.0 or kind.startswith("car") or kind in ("ambulance", "canopy"):
            continue
        s, parts, n, fill = score(bl)
        weight = sum(math.exp(-d / 5.0) for d in items[kind])
        out.append(dict(kind=kind, score=s, parts=parts, n=n, fill=fill, count=len(items[kind]), weight=weight, priority=s * math.sqrt(weight), tris=0, remedy=remedy(kind, bl, parts)))
    out.sort(key=lambda o: -o["priority"])
    return out


def main():
    a = sys.argv[1:]
    top = int(a[a.index("--top") + 1]) if "--top" in a else 40
    md = pathlib.Path(a[a.index("--md") + 1]) if "--md" in a else ROOT / "docs/art/BOXY.md"
    dumps = "--dumps" in a
    folder = pathlib.Path(a[a.index("--dumps") + 1]) if dumps else ROOT / "out/boxy"
    binary = pathlib.Path(a[0]).resolve() if not a[0].startswith("--") else None
    r = rank(binary, folder, dumps)
    lines = [f"{i + 1:2} {o['kind']:<18} score {o['score']:5.1f}  n={o['count']:<5} blocks={o['n']:<3} fill={o['fill']:.2f}  priority {o['priority']:6.1f}" for i, o in enumerate(r[:top])]
    print("\n".join(lines))
    rows = ["# How boxy things are", "", "Made by `tools/art/boxy.py BINARY` (see its header for the score: 0 is a joiner's work, 100 a cardboard box). Priority is score times the square root",
            "of how many there are, each counted less the farther it stands from a door. The top 40:", "",
            "| # | kind | score | count | visible blocks | fill | flat | build | round | stuff | plain | colour | remedy |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, o in enumerate(r[:40]):
        p = o["parts"]
        rows.append(f"| {i + 1} | {o['kind']} | {o['score']:.0f} | {o['count']} | {o['n']} | {o['fill']:.2f} | " + " | ".join(f"{p[k]:.0f}" for k in ("flat", "build", "round", "stuff", "plain", "colour")) + f" | {o['remedy']} |")
    md.write_text("\n".join(rows) + "\n")
    (folder / "scores.tsv").write_text("\n".join(f"{o['kind']}\t{o['score']:.1f}\t{o['count']}" for o in r) + "\n")


main()
