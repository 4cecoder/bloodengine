"""Bake what the map says each piece of land is used for. © OpenStreetMap contributors, ODbL 1.0.

python tools/world/landuse.py OSM.pbf, from the repository's root. Writes assets/world/landuse.bin: "USE1", the side of the grid
(land.bin's own, a cell every 4.5 m), then each row as a count of runs and the runs (kind, length); then a count of pitches and
each one's middle (x, z, cm), turn (rad/10000), half length and width (cm) and sort (0 football, 1 court, 2 sand).
"""
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import osmium
import shapely as sh
from shapely import LineString, Polygon, box

WORLD = Path("assets/world")
SCALE = 111320 * math.cos(math.radians(23.0116))
SIDE, STEP, MID = 2667, 4.5, 1333
KINDS = ("none", "wetland", "scrub", "wood", "park", "pitch", "court", "sand court", "school", "car park",
         "building site", "brownfield", "golf", "farm", "plot", "path")
NONE, WETLAND, SCRUB, WOOD, PARK, PITCH, COURT, SANDCOURT, SCHOOL, PARKING, SITE, BROWN, GOLF, FARM, PLOT, PATH = range(16)
# Where nothing is said, these spread into what lies beside them; a pitch or a car park ends at its own edge.
SPREADS = (WETLAND, SCRUB, WOOD, PARK, BROWN, FARM, PLOT)
REACH = 8           # cells: 36 m


def kind_of(t):
    use, leisure, natural, amenity = (t.get(k) for k in ("landuse", "leisure", "natural", "amenity"))
    if leisure == "pitch":
        sport = t.get("sport", "")
        if any(s in sport for s in ("volley", "beach")) or t.get("surface") == "sand":
            return SANDCOURT
        return PITCH if any(s in sport for s in ("soccer", "football", "futsal")) else COURT
    if amenity == "parking":
        return None if t.get("parking") in ("underground", "multi-storey", "rooftop") else PARKING
    if amenity in ("school", "university", "college"):
        return SCHOOL
    if natural == "wetland":
        return WETLAND
    if natural in ("scrub", "heath", "grassland"):
        return SCRUB
    if natural == "wood" or use == "forest":
        return WOOD
    if leisure == "golf_course":
        return GOLF
    if leisure in ("park", "garden", "nature_reserve", "playground") or use in ("grass", "recreation_ground", "village_green", "cemetery"):
        return PARK
    if use in ("construction", "greenfield"):
        return SITE
    if use == "brownfield":
        return BROWN
    if use in ("farmland", "farmyard", "meadow", "orchard", "plant_nursery"):
        return FARM
    if use in ("residential", "commercial", "retail", "industrial"):
        return PLOT
    return None


def place(n):
    return ((n.lon + 43.3219) * SCALE, -(n.lat + 23.0116) * 110770)


def read(source):
    areas, paths = [], []
    for o in osmium.FileProcessor(source).with_areas():
        t = o.tags
        if o.is_area():
            kind = kind_of(t)
            if kind is None:
                continue
            inners = []
            for outer in o.outer_rings():
                pts = [place(n) for n in outer]
                if len(pts) < 4 or min(abs(p[0]) for p in pts) > 6100 or min(abs(p[1]) for p in pts) > 6100:
                    continue
                inners = [[place(n) for n in r] for r in o.inner_rings(outer)]
                poly = sh.make_valid(Polygon(pts, [r for r in inners if len(r) >= 4]))
                if poly.area > 12:
                    areas.append((kind, poly, o.id))
        elif o.is_way() and t.get("highway") in ("footway", "path", "track", "pedestrian") and t.get("tunnel", "no") == "no" \
                and t.get("footway") not in ("sidewalk", "crossing") and t.get("layer", "0") == "0":
            pts = [place(n.location) for n in o.nodes if n.location.valid()]
            if len(pts) >= 2 and abs(pts[0][0]) < 6000 and abs(pts[0][1]) < 6000:
                paths.append(LineString(pts))
    return areas, paths


def paint(grid, shape, kind):
    a, b, c, d = shape.bounds
    i0, i1 = max(0, math.ceil(a / STEP) + MID), min(SIDE, math.floor(c / STEP) + MID + 1)
    j0, j1 = max(0, math.ceil(b / STEP) + MID), min(SIDE, math.floor(d / STEP) + MID + 1)
    if i0 >= i1 or j0 >= j1:
        return
    x, z = np.meshgrid((np.arange(i0, i1) - MID) * STEP, (np.arange(j0, j1) - MID) * STEP)
    grid[j0:j1, i0:i1][sh.contains_xy(shape, x, z)] = kind


def lowland():
    h = np.memmap(WORLD/"land.bin", "<u2", "r", offset=12, shape=(SIDE, SIDE)).astype(float) * .02 - 60
    f = np.memmap(WORLD/"land.bin", "B", "r", offset=12 + 2 * SIDE * SIDE, shape=(SIDE, SIDE))
    water = ((f & 20) != 0) | (h <= 0)
    return (h > 0) & (h < 24) & ~water & ((f & 3) == 0), water, h


def beside(mask):
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def fill(grid, low, water, h):
    """Gives every cell of lowland a kind, and says how many the map had said nothing of."""
    silent = low & (grid == NONE)
    count = int(silent.sum())
    # The lagoons' shores, though not the sea's: water further than 500 m inland of the beach.
    near = water.copy()
    for _ in range(3):
        near = beside(near)
    z = ((np.arange(SIDE) - MID) * STEP)[:, None]
    shore = silent & near & (h < 3.0) & (z < -500)
    grid[shore] = WETLAND
    # Then each takes after its neighbours, north, south, west and east in turn, as far as `REACH`.
    for _ in range(REACH):
        was = grid.copy()
        for axis, by in ((0, 1), (0, -1), (1, 1), (1, -1)):
            from_ = np.roll(was, by, axis)
            take = low & (grid == NONE) & np.isin(from_, SPREADS)
            grid[take] = from_[take]
    # What is left is what grows on this sand by itself.
    grid[low & (grid == NONE)] = SCRUB
    return count


def kept():
    """The hospital's campus and the block round Windsor Tower, which have their own ground and stay as they are."""
    out = [box(-180, -180, 180, 180)]
    for name in ("hospital", "windsor"):
        nx, nz, x, z, u, v, a, b, c, s = struct.unpack_from("<HHhh6i", (WORLD/f"{name}.grade").read_bytes(), 4)
        out.append(Polygon([(u / 100 + (i - a / 100) * c / 1e6 - (j - b / 100) * s / 1e6,
                             v / 100 + (i - a / 100) * s / 1e6 + (j - b / 100) * c / 1e6)
                            for i, j in box(x, z, x + nx - 1, z + nz - 1).exterior.coords]))
    return sh.union_all(out).buffer(3)


def pitches(areas):
    out = []
    for kind, poly, key in sorted(areas, key=lambda a: a[2]):
        if kind not in (PITCH, COURT, SANDCOURT):
            continue
        r = list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
        if math.dist(r[0], r[1]) < math.dist(r[1], r[2]):
            r = r[1:] + r[:1]
        long, short = math.dist(r[0], r[1]), math.dist(r[1], r[2])
        if not 6 < short <= long < 130:
            continue
        x, z = sum(p[0] for p in r) / 4, sum(p[1] for p in r) / 4
        if abs(x) < 5990 and abs(z) < 5990:
            turn = math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0])
            out.append((x, z, turn, long / 2, short / 2, {PITCH: 0, COURT: 1, SANDCOURT: 2}[kind]))
    return out


def bake(source):
    areas, paths = read(source)
    grid = np.zeros((SIDE, SIDE), np.uint8)
    # The smaller thing lies on the larger: a pitch in a park, a park in a residential district.
    for kind, poly, _ in sorted(areas, key=lambda a: (-a[1].area, a[2])):
        # A field's cells run a little past it, so that no bush or tuft stands on its edge.
        paint(grid, poly.buffer(2.5) if kind in (PITCH, COURT, SANDCOURT) else poly, kind)
    low, water, h = lowland()
    silent = fill(grid, low, water, h)
    for line in paths:
        shape = line.buffer(1.7, quad_segs=2)
        mask = np.zeros_like(grid)
        paint(mask, shape, 1)
        grid[(mask == 1) & low & ~np.isin(grid, (PITCH, COURT, SANDCOURT, PARKING))] = PATH
    keep = kept()
    paint(grid, keep, NONE)
    courts = [c for c in pitches(areas) if not sh.contains_xy(keep, c[0], c[1])]
    return grid, courts, silent, int(low.sum())


def write(grid, courts):
    out = bytearray(b"USE1" + struct.pack("<I", SIDE))
    for row in grid:
        ends = np.append(np.flatnonzero(np.diff(row)) + 1, SIDE)
        out += struct.pack("<H", len(ends))
        at = 0
        for end in ends:
            out += struct.pack("<BH", int(row[at]), int(end - at))
            at = end
    out += struct.pack("<I", len(courts))
    for c in courts:
        x, z, turn, long, short, sort = c
        out += struct.pack("<3i2HB", round(x * 100), round(z * 100), round(turn * 1e4), round(long * 100), round(short * 100), sort)
    (WORLD/"landuse.bin").write_bytes(out)
    return len(out)


if __name__ == "__main__":
    grid, courts, silent, low = bake(sys.argv[1])
    size = write(grid, courts)
    print(f"{size} bytes, {len(courts)} pitches; the map said nothing of {silent} of {low} lowland cells ({100 * silent / low:.1f}%)")
    n = Counter(grid[lowland()[0]].tolist())
    print({KINDS[k]: f"{v * STEP * STEP / 1e4:.0f} ha" for k, v in n.most_common()})
