#!/usr/bin/env python3
"""Lays out what stands round the hospital: garages, parking lots, roads, kerbs and the campus's other buildings, and writes
assets/world/grounds.txt. The footprints and roads are those round the real Mission Hospital in Asheville, from OpenStreetMap
(ODbL); heights come from a lidar survey where it has them. Which bays are taken, and by what, is made up.

This is the hospital's own ground, which moves with it to the mountain. It has nothing to do with Windsor Tower.

The plan is the hospital's: metres, x along its front, y towards the front (see hospital.py).

    python3 tools/world/grounds.py OSM.json ROOFS.npz

OSM.json is Overpass's answer for buildings, parking and highways (`out geom`) in 35.5710,-82.5570,35.5825,-82.5420. ROOFS.npz has
grids `top` and `ground`, half a metre a cell, from 230 m west and 300 m north of the main building's middle.
"""
import json, math, random, sys
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union, split

MAIN = 269645404                        # the hospital itself
KX, KY = 111320 * math.cos(math.radians(35.5767)), 110950
LEAN = math.radians(-23.8)              # how far the campus is turned from north
AREA = box(-262, -190, 300, 230)
NORTH_TOWER = box(0, 0, 114, 78)
FRONT, BAY = box(10, 78, 104, 96), box(-22, 0, 0, 32)
WIDE = {'primary': 14, 'secondary': 14, 'tertiary': 10, 'unclassified': 8, 'residential': 7.5, 'service': 6.4}
rnd = random.Random(7)


def load(path):
    els = json.load(open(path))['elements']
    g = next(e for e in els if e['id'] == MAIN)['geometry']
    lon = (min(p['lon'] for p in g) + max(p['lon'] for p in g)) / 2
    lat = (min(p['lat'] for p in g) + max(p['lat'] for p in g)) / 2

    def plan(p):
        x, y = (p['lon'] - lon) * KX, (lat - p['lat']) * KY
        u, v = x * math.cos(LEAN) + y * math.sin(LEAN), -x * math.sin(LEAN) + y * math.cos(LEAN)
        return -73 - v, u + 60
    return [(e['id'], e.get('tags', {}), [plan(p) for p in e['geometry']]) for e in els if 'geometry' in e]


def world(x, y):
    """Back from the plan to metres east and south of the main building's middle."""
    u, v = y - 60, -73 - x
    return u * math.cos(LEAN) - v * math.sin(LEAN), u * math.sin(LEAN) + v * math.cos(LEAN)


class Heights:
    def __init__(s, path):
        z = np.load(path)
        s.up = z['top'] - z['ground']

    def over(s, poly, q=60):
        x0, y0, x1, y1 = poly.bounds
        v = []
        for x in np.arange(x0 + .5, x1, 1.5):
            for y in np.arange(y0 + .5, y1, 1.5):
                if poly.contains(Point(x, y)):
                    e, n = world(x, y)
                    i, j = int((e + 230) / .5), int((n + 300) / .5)
                    if 0 <= i < s.up.shape[1] and 0 <= j < s.up.shape[0]: v.append(s.up[j, i])
        return float(np.percentile(v, q)) if len(v) > 8 else None


def polys(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(p, Polygon) and p.area > .5]


out = []
num = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
pts = lambda ps: ' '.join(f'{num(x)},{num(y)}' for x, y in ps)


def flat(stuff, y, shape):
    """A level surface, as triangles, three points each."""
    for p in polys(shape.simplify(.08)):
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            if t.area < .01: continue
            c = list(shapely.geometry.polygon.orient(t).exterior.coords)[:3]
            out.append(f'flat {stuff} {num(y)} {pts(c)}')


def along(line, step, start=0.0):
    d = start
    while d < line.length:
        a, b = line.interpolate(max(d - .3, 0)), line.interpolate(min(d + .3, line.length))
        yield line.interpolate(d), math.atan2(b.y - a.y, b.x - a.x)
        d += step


def rect(x, y, long, wide, turn):
    c, s = math.cos(turn), math.sin(turn)
    return Polygon([(x + a * c - b * s, y + a * s + b * c) for a, b in
                    ((-long / 2, -wide / 2), (long / 2, -wide / 2), (long / 2, wide / 2), (-long / 2, wide / 2))])


def old_wings(shape, high):
    """The older wings behind the north tower, as blocks of the height that the survey found, a storey at a time."""
    x0, y0, x1, y1 = shape.bounds
    n = 6.0
    cells = {}
    for i in range(int((x1 - x0) / n)):
        for j in range(int((y1 - y0) / n)):
            c = box(x0 + i * n, y0 + j * n, x0 + (i + 1) * n, y0 + (j + 1) * n)
            if shape.intersection(c).area > .5 * n * n:
                h = high.over(c, 50)
                cells[i, j] = max(1, min(11, round((h if h and h > 0 else 8) / 4.2)))
    # Lone cells take their neighbours' height: a lift head or a tree isn't a storey.
    for _ in range(3):
        new = {}
        for (i, j), k in cells.items():
            near = sorted(cells[q] for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1), (i, j)) if q in cells)
            new[i, j] = near[len(near) // 2]
        cells = new
    # Storey groups as whole shapes, so that no walls stand inside.
    for k in sorted(set(cells.values())):
        s = unary_union([box(x0 + i * n, y0 + j * n, x0 + (i + 1) * n, y0 + (j + 1) * n) for (i, j), q in cells.items() if q == k])
        for p in polys(s.simplify(.01)): house(p, k * 4.2, k, 'panel' if k > 4 else 'brick')


def house(p, h, storeys, look):
    # A taller wing in a courtyard must not share a footprint with the lower roof.
    if p.interiors:
        x = Polygon(p.interiors[0]).representative_point().x
        for part in split(p, LineString([(x,p.bounds[1]-1),(x,p.bounds[3]+1)])).geoms:
            house(part,h,storeys,look)
        return
    p = shapely.geometry.polygon.orient(Polygon(p.exterior).simplify(.25))
    c = list(p.exterior.coords)[:-1]
    out.append(f'house h={num(h)} storeys={storeys} look={look} {pts(c)}')
    flat('concrete', h - .6, p)
    if p.area > 300:
        inner = p.buffer(-3)
        for _ in range(min(14, int(p.area / 260))):
            x, y = rnd.uniform(*p.bounds[0::2]), rnd.uniform(*p.bounds[1::2])
            if inner.contains(Point(x, y)): out.append(f'thing roof_unit {num(x)},{num(y)} {num(h - .6)} {rnd.choice((0, 90))}')


def cottage(p, h):
    r = list(p.minimum_rotated_rectangle.exterior.coords)
    a, b = math.dist(r[0], r[1]), math.dist(r[1], r[2])
    i = 0 if a >= b else 1
    x, y = p.minimum_rotated_rectangle.centroid.coords[0]
    out.append(f'cottage {num(x)},{num(y)} turn={num(math.degrees(math.atan2(r[i + 1][1] - r[i][1], r[i + 1][0] - r[i][0])))} long={num(max(a, b))} wide={num(min(a, b))} h={num(h)}')


def main():
    ways = load(sys.argv[1])
    high = Heights(sys.argv[2])
    keep = unary_union([NORTH_TOWER, FRONT, BAY])
    near = NORTH_TOWER.buffer(24, join_style=2)

    solid, garages, homes, lots = [], [], [], []
    for i, t, p in ways:
        if len(p) < 4 or 'highway' in t or 'aeroway' in t: continue
        s = Polygon(p).buffer(0)
        if i == MAIN:
            wings = s.difference(near).intersection(AREA)
            continue
        if not AREA.contains(s) and not (t.get('parking') == 'multi-storey' and AREA.intersects(s)): continue
        if t.get('parking') == 'multi-storey': garages.append((i, s))
        elif t.get('amenity') == 'parking': lots.append(s)
        elif s.area < 260: homes.append(s)
        else: solid.append(s)
    decks = []
    for i, s in garages:
        # Straight decks, two aisles and a ramp between: the longest that fits the footprint.
        r = list(s.minimum_rotated_rectangle.exterior.coords)
        a, b = math.dist(r[0], r[1]), math.dist(r[1], r[2])
        k = 0 if a >= b else 1
        x, y = s.minimum_rotated_rectangle.centroid.coords[0]
        turn = math.atan2(r[k + 1][1] - r[k][1], r[k + 1][0] - r[k][0])
        long, wide = max(a, b), min(a, b)
        # Find the nearest clear landing, including the stair enclosure.
        fixed = unary_union(solid + homes + decks + [wings, keep])
        options = sorted((a*a+b*b,a,b) for a in range(-40,41) for b in range(-40,41) if a*a+b*b<=1600)
        for _,dx,dz in options:
            candidate = rect(x+dx,y+dz,long+12,wide,turn)
            if candidate.distance(fixed) >= .8: break
        else: raise ValueError(f'garage {i}: no clear site within 40 m')
        x,y = x+dx,y+dz
        if dx or dz: print('garage shift',i,dx,dz)
        decks.append(candidate)
        up = max(3, min(6, round((high.over(s, 80) or 9) / 3.1) + 1))
        out.append(f'garage {num(x)},{num(y)} turn={num(math.degrees(turn))} long={num(long)} wide={num(wide)} levels={up}')
        print('garage', i, round(long), 'x', round(wide), 'levels', up)
    built = unary_union(solid + homes + decks + [wings, keep])

    roads, aisles, walks, lines = [], [], [], []
    for i, t, p in ways:
        if 'highway' not in t or len(p) < 2: continue
        s = LineString(p).intersection(AREA)
        for l in (s.geoms if hasattr(s, 'geoms') else [s]):
            if l.is_empty or l.length < 2: continue
            k = t['highway']
            if k in ('footway', 'steps', 'path'): walks.append(l.buffer(1.0, cap_style=2))
            elif t.get('service') == 'parking_aisle': aisles.append(l)
            elif k in WIDE:
                roads.append(l.buffer(WIDE[k] / 2, join_style=1))
                if WIDE[k] >= 10: lines.append((l, WIDE[k]))
    # Bays down both sides of each aisle, where nothing else is.
    main_roads = unary_union(roads)
    bays, taken = [], unary_union([built.buffer(.6), main_roads.buffer(.5)])
    lane = unary_union([a.buffer(3.1, cap_style=2) for a in aisles])
    for a in aisles:
        for q, turn in along(a, 2.6, 2.2):
            for side in (-1, 1):
                x, y = q.x - math.sin(turn) * side * 5.75, q.y + math.cos(turn) * side * 5.75
                r = rect(x, y, 5.1, 2.5, turn + math.pi / 2)
                if r.intersects(taken) or r.intersection(lane).area > .4 or not AREA.contains(r): continue
                if any(r.intersection(o).area > .2 for o, *_ in bays if abs(o.centroid.x - x) + abs(o.centroid.y - y) < 9): continue
                bays.append((r, x, y, turn + math.pi / 2 * side))
    tarmac = unary_union(roads + [a.buffer(3.2) for a in aisles] + lots + [r.buffer(.7, join_style=2) for r, *_ in bays]).buffer(1.2).buffer(-1.2)
    tarmac = tarmac.difference(built).intersection(AREA)
    # The front drive and the bay meet the road.
    apron = unary_union([box(10, 95, 104, 103), box(-30, -4, 0, 36), NORTH_TOWER.buffer(3, join_style=2)]).difference(built).difference(tarmac)
    paths = unary_union([main_roads.buffer(2.2).difference(tarmac), unary_union(walks), apron, unary_union(solid + [wings]).buffer(1.6, join_style=2)])
    paths = paths.difference(tarmac).difference(built).intersection(AREA).buffer(-.15).buffer(.15)
    # Concrete gutters where road meets kerb.
    gutter = tarmac.intersection(paths.buffer(.42, join_style=2)).buffer(-.02).buffer(.02)
    flat('road', .02, tarmac.difference(gutter))
    flat('concrete', .018, gutter)
    flat('paving', .10, paths.intersection(apron))
    flat('sidewalk', .10, paths.difference(apron))
    for p in polys(paths):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.simplify(.12).coords)
            for a, b in zip(c, c[1:]):
                l = LineString((a, b))
                if l.length > .5 and l.interpolate(.5, normalized=True).buffer(.4).intersects(tarmac):
                    out.append(f'kerb {pts((a, b))}')
                    if l.length > 4 and rnd.random() < l.length / 40:
                        m, turn = l.interpolate(.5, normalized=True), math.atan2(b[1] - a[1], b[0] - a[0])
                        side = 1 if gutter.contains(Point(m.x + .25 * math.sin(turn), m.y - .25 * math.cos(turn))) else -1
                        out.append(f'thing drain {num(m.x + .29 * side * math.sin(turn))},{num(m.y - .29 * side * math.cos(turn))} .012 {num(math.degrees(turn) + (0 if side > 0 else 180))}')
    for l, w in lines:
        for q, turn in along(l, 7.0, 2.0):
            if not tarmac.contains(q.buffer(1.5)): continue
            for side in ((-.1, .1) if w >= 14 else (0,)):
                out.append(f'mark yellow {num(q.x - math.sin(turn) * side)},{num(q.y + math.cos(turn) * side)} {num(math.degrees(turn))} {"6.9" if w >= 14 else "3"} .1')
            if w >= 14:
                for side in (-3.6, 3.6): out.append(f'mark line {num(q.x - math.sin(turn) * side)},{num(q.y + math.cos(turn) * side)} {num(math.degrees(turn))} 3 .1')
    cars = 0
    for r, x, y, turn in bays:
        for side in (-1.3, 1.3): out.append(f'mark line {num(x - math.sin(turn) * side)},{num(y + math.cos(turn) * side)} {num(math.degrees(turn))} 5 .1')
        if rnd.random() < .62:
            cars += 1
            out.append(f'car {num(x + rnd.uniform(-.15, .15))},{num(y + rnd.uniform(-.1, .1))} {num(math.degrees(turn) + rnd.choice((0, 0, 0, 180)) + rnd.uniform(-1.5, 1.5))} {rnd.randrange(1000)}')
    for l, w in lines:
        for q, turn in along(l, 32, 9):
            x, y = q.x - math.sin(turn) * (w / 2 + .8), q.y + math.cos(turn) * (w / 2 + .8)
            if paths.contains(Point(x, y)): out.append(f'thing lamp {num(x)},{num(y)} .1 {num(math.degrees(turn) - 90)}')

    old_wings(wings, high)
    for p in solid:
        h = max(4.2, min(high.over(p, 60) or rnd.choice((4.5, 8, 12)), 40))
        house(p, h, max(1, round(h / 3.8)), rnd.choice(('brick', 'panel', 'outside', 'stone')))
    for p in homes: cottage(p, rnd.choice((3.0, 3.2, 5.6)))
    # Stop on the uphill side of the campus bus route.
    out.extend(['thing bus_shelter 151,96.98 .1 75', 'thing bus_sign 153.35,96.76 .1 75', 'thing street_bin 148.62,97.6 .1 75', 'thing bench 154,113.22 .1 -105'])
    import grade
    grade.campus(out, ways, sys.argv[2], tarmac, paths, gutter, apron, world)
    grade.hotel()
    print(len(out), 'lines', len(bays), 'bays', cars, 'cars', len(solid), 'buildings', len(homes), 'cottages', len(aisles), 'aisles')


main()
