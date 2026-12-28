"""Round the corners of the baked streets. © OpenStreetMap contributors, ODbL 1.0.

    uv run --with shapely --with numpy --with osmium tools/world/corners.py assets/world/streets.bin OUT

Strips laid along straight lines meet at points: a kerb would turn a corner in no distance. A real one turns on an arc, so that a car can
follow it: about 5 m at a crossing, tens of metres where a road bends. Each corner is filled up to such an arc (a closing: grown and shrunk
again), and points that stick out are cut to one (an opening). Only what is as small as a corner's own sliver changes, so narrow
medians, slits between carriageways and dead ends stay as they are. The tile's neighbours are looked at too, so both sides of a
seam get the same arc."""
import struct
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import shapely as sh

import city
from city_test import records
from streets import encode

# Radius of the arc, and the largest sliver it may fill, in m2: a right angle takes 0.215 r2, a sharp one more.
FILLS = [(24.0, 9.0), (10.0, 10.0), (5.0, 14.0)]
CUTS = [(1.6, 1.6), (0.8, 0.6)]
MARGIN = 56.0
STATE = {}


def read(path):
    data = Path(path).read_bytes()
    assert data[:4] == b"STR2"
    pos, tiles = 4, {}
    while pos < len(data):
        i, j, r, w = struct.unpack_from("<BBII", data, pos)
        pos += 10
        raw = np.frombuffer(data, "<u2", (r+w)*6, pos).reshape(-1, 3, 2)
        kind = (raw[:, 0, 0] >> 14)+4*(raw[:, 0, 1] >> 14)
        q = raw.copy()
        q[:, 0] &= 16383
        tiles[i, j] = kind, q*.02+[(i-24)*256, (j-24)*256], raw, r
        pos += 12*(r+w)
    return tiles


def parts(g):
    return [p for p in sh.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-4]


def small(g, most, radius):
    """The slivers of a corner: small, and no longer than the arc that made them."""
    out = []
    for p in parts(g):
        a, b, c, d = p.bounds
        if .004 < p.area < most and max(c-a, d-b) < 2.6*radius:
            out.append(p.buffer(.03, join_style="mitre"))
    return sh.union_all(out)


def fill(g, radius, most):
    grown = g.buffer(radius, quad_segs=5).buffer(-radius, quad_segs=5)
    return small(grown.difference(g), most, radius)


def cut(g, radius, most):
    shrunk = g.buffer(-radius, quad_segs=4).buffer(radius*1.001, quad_segs=4)
    return small(g.difference(shrunk), most, radius)


def tile(key):
    tiles, lots, reserve, wet = STATE["tiles"], STATE["lots"], STATE["reserve"], STATE["wet"]
    i, j = key
    x, z = (i-24)*256, (j-24)*256
    here = sh.box(x, z, x+256, z+256)
    wide = here.buffer(MARGIN, join_style="mitre")
    lot = {0: [], 1: [], 2: []}
    for a in range(i-1, i+2):
        for b in range(j-1, j+2):
            if (a, b) not in tiles:
                continue
            kind, pts, _, _ = tiles[a, b]
            for name, ids in ((0, (0, 4, 5)), (1, (1,)), (2, (2, 3, 6, 7))):
                t = pts[np.isin(kind, ids)] if name != 0 else pts[kind == 0]
                if len(t):
                    p = sh.polygons(t)
                    lot[name].extend(p[sh.intersects(p, wide)])
    road, walk, earth = (sh.union_all(lot[k], grid_size=.02).buffer(.02, join_style="mitre").buffer(-.02, join_style="mitre") for k in range(3))
    kind, pts, raw, r = tiles[key]
    if road.is_empty and walk.is_empty:
        return key, raw[:r].tobytes(), raw[r:].tobytes(), 0
    water = sh.union_all(city.raster(wide.intersection(city.MAP), wet))
    blocked = sh.union_all([water, reserve, earth, sh.union_all(lots.geometries[lots.query(wide)]).buffer(.25)])
    whole = sh.union_all([road, walk])
    new = road
    for radius, most in FILLS:
        new = new.union(fill(new, radius, most).difference(blocked))
    for radius, most in CUTS:
        new = new.difference(cut(new, radius, most))
    turned = new.difference(road)
    # The pavement keeps its width round the new corner, and has rounded corners of its own.
    outer = whole.union(new)
    for p in parts(turned):
        if p.area > .3 and walk.distance(p) < .1:
            outer = outer.union(p.buffer(1.3).difference(blocked).intersection(whole.buffer(1.3)))
    for radius, most in ((14.0, 5.0), (3.0, 5.0)):
        outer = outer.union(fill(outer, radius, most).difference(blocked))
    for radius, most in ((1.2, 1.0),):
        outer = outer.difference(cut(outer, radius, most).difference(new))
    path = outer.difference(new)
    # What was cut from the road beside a pavement belongs to it; slivers left over do not.
    path = sh.union_all([p for p in parts(path) if p.area > .15 or p.intersection(walk).area > .8*p.area])
    new, path = (sh.set_precision(g.simplify(.05).intersection(here), .02) for g in (new, path))
    # Simplified edges may lean over the paths, verges and ruts beside them, which keep their own ground.
    new = sh.set_precision(new.difference(earth), .02)
    path = sh.set_precision(path.difference(sh.union_all([new, earth])), .02)
    rest = raw[(kind != 0) & (kind != 1)]
    at = (kind != 0) & (kind != 1)
    first, last = raw[:r][at[:r]].tobytes(), raw[r:][at[r:]].tobytes()
    return key, encode(new, x, z)+first, encode(path, x, z, 1)+last, len(parts(turned.intersection(here)))


def main(source, target, only=None):
    STATE.update(tiles=read(source), lots=sh.STRtree([sh.Polygon(r[3]) for r in records()]),
                 reserve=city.sites().buffer(-3), wet=city.terrain()[1])
    keys = [k for k in STATE["tiles"] if only is None or k in only]
    out, turned = bytearray(b"STR2"), 0
    with Pool() as pool:
        for (i, j), a, b, n in pool.imap(tile, keys, chunksize=2):
            turned += n
            if a or b:
                out += struct.pack("<BBII", i, j, len(a)//12, len(b)//12)+a+b
    Path(target).write_bytes(out)
    print("tiles", len(keys), "corners turned", turned, "bytes", len(out))


if __name__ == "__main__":
    main(*sys.argv[1:3])
