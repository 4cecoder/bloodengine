#!/usr/bin/env python3
"""The hospital's outside as a shell, for seeing it from where the hotel is loaded: its walls and roofs, level by level, from the rooms of
assets/world/hospital.txt. Writes assets/world/hospital.shell, in the hospital's own metres with heights above its ground floor:
`wall x0 y0 x1 y1 bottom top` (the outside is to the left going from the first point to the second) and `roof x0 y0 x1 y1 top`.
Standard library only; the same input gives the same bytes."""
import pathlib

CELL = 0.5
ROOT = pathlib.Path(__file__).resolve().parents[2]


def inside(poly, x, y):
    hit = False
    for i, (ax, ay) in enumerate(poly):
        bx, by = poly[i - 1]
        if (ay > y) != (by > y) and x < ax + (y - ay) / (by - ay) * (bx - ax):
            hit = not hit
    return hit


def raster(polys):
    cells = set()
    for p in polys:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        for j in range(int(min(ys) // CELL), int(max(ys) // CELL) + 1):
            for i in range(int(min(xs) // CELL), int(max(xs) // CELL) + 1):
                if inside(p, (i + 0.5) * CELL, (j + 0.5) * CELL):
                    cells.add((i, j))
    # Close the slots between rooms that are a wall's thickness apart.
    grown = {(i + a, j + b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
    return {(i, j) for i, j in grown if all((i + a, j + b) in grown for a in (-1, 0, 1) for b in (-1, 0, 1))} | cells


def walls(cells):
    """Boundary edges joined into straight runs, each with the outside on its left."""
    runs = []
    for di, dj in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        lines = {}
        for i, j in cells:
            if (i + di, j + dj) not in cells:
                if dj:
                    lines.setdefault(j + (dj > 0), []).append(i)
                else:
                    lines.setdefault(i + (di > 0), []).append(j)
        for at, spots in sorted(lines.items()):
            spots.sort()
            start = prev = spots[0]
            for s in spots[1:] + [None]:
                if s is not None and s == prev + 1:
                    prev = s
                    continue
                a, b, c = start * CELL, (prev + 1) * CELL, at * CELL
                if dj:
                    runs.append((b, c, a, c) if dj > 0 else (a, c, b, c))
                else:
                    runs.append((c, a, c, b) if di > 0 else (c, b, c, a))
                if s is not None:
                    start = prev = s
    return runs


def rects(cells):
    left, out = set(cells), []
    for i, j in sorted(cells, key=lambda c: (c[1], c[0])):
        if (i, j) not in left:
            continue
        w = 1
        while (i + w, j) in left:
            w += 1
        h = 1
        while all((i + k, j + h) in left for k in range(w)):
            h += 1
        left -= {(i + a, j + b) for a in range(w) for b in range(h)}
        out.append((i * CELL, j * CELL, (i + w) * CELL, (j + h) * CELL))
    return out


def main():
    levels, rooms = [], {}
    for line in (ROOT / "assets/world/hospital.txt").read_text().splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] == "level":
            keys = dict(k.split("=") for k in w[2:])
            levels.append((w[1], float(keys["floor"]), float(keys["h"])))
        elif w[0] == "room":
            poly = [tuple(map(float, q.split(","))) for q in w[2:] if "," in q and "=" not in q]
            if len(poly) >= 3:
                rooms.setdefault(w[1].split(".")[0], []).append(poly)
    built = [(floor, h, raster(rooms.get(name, []))) for name, floor, h in levels if name != "roof"]
    out = ["# Made by tools/world/shell.py from hospital.txt. The outline is from OpenStreetMap, (c) OpenStreetMap contributors, ODbL 1.0."]
    for k, (floor, h, cells) in enumerate(built):
        for x0, y0, x1, y1 in walls(cells):
            out.append(f"wall {x0:g} {y0:g} {x1:g} {y1:g} {floor:g} {floor + h:g}")
        above = built[k + 1][2] if k + 1 < len(built) else set()
        for x0, y0, x1, y1 in rects(cells - above):
            if (x1 - x0) * (y1 - y0) >= 1.0:
                out.append(f"roof {x0:g} {y0:g} {x1:g} {y1:g} {floor + h:g}")
    (ROOT / "assets/world/hospital.shell").write_text("\n".join(out) + "\n")
    print(len(out) - 1, "pieces,", sum(1 for l in out if l.startswith("wall")), "walls")


if __name__ == "__main__":
    main()
