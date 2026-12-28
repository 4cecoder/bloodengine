#!/usr/bin/env python3
"""Lays out the ground round Windsor Tower: Rua Martinho de Mesquita and Avenida Lucio Costa, their pavements, the promenade and the
beach edge, the next-door block and its neighbours, palms, and writes assets/world/windsor_grounds.txt.

The roads, the pavements' lines, the next-door building and the shore are those of OpenStreetMap (ODbL), as asked of Overpass by

    [out:json];(way["building"](B);way["highway"](B);way["natural"~"coastline|beach|sand"](B);way["leisure"](B);
                way["amenity"="parking"](B);node["natural"="tree"](B););out geom;       B = -23.0148,-43.3255,-23.0084,-43.3183

Heights and storeys, the palms, the pavement's pattern, the kerbs' places and the parked cars are our guesses (see docs/WINDSOR.md).
The plan is the hotel's own, as in windsor.py: metres, x along the front, y towards the sea.

    python3 tools/world/windsor_grounds.py OSM.json
"""
import json, math, random, sys
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

LAT0, LON0 = -23.0116, -43.3219
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110950.0
T = math.radians(12.7)
EAST0, NORTH0 = 2.75, 48.58
AREA = box(-170, -125, 175, 205)
HOTEL = box(-0.6, -0.6, 40.6, 65.4)
FORECOURT = box(-14, 25.2, 0, 43.2)
WIDE = {'secondary': 8.0, 'tertiary': 9.0, 'residential': 7.0, 'living_street': 5.5, 'service': 5.0, 'secondary_link': 6.0}
rnd = random.Random(11)
out = []
num = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
pts = lambda ps: ' '.join(f'{num(x)},{num(y)}' for x, y in ps)


def plan(lat, lon):
    """The hotel's plan from a point on the map (the inverse of windsor.py's `world`)."""
    de, dn = (lon - LON0) * KX - EAST0, (lat - LAT0) * KY - NORTH0
    return de * math.cos(T) - dn * math.sin(T), -de * math.sin(T) - dn * math.cos(T)


def polys(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(p, Polygon) and p.area > .5]


def flat(stuff, y, shape):
    for p in polys(shape.simplify(.1)):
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


def house(p, h, storeys, look):
    p = shapely.geometry.polygon.orient(Polygon(p.exterior).simplify(.25))
    out.append(f'house h={num(h)} storeys={storeys} look={look} {pts(list(p.exterior.coords)[:-1])}')
    flat('concrete', h - .6, p)


def main():
    els = json.load(open(sys.argv[1]))['elements']
    ways = {e['id']: (e.get('tags', {}), [plan(p['lat'], p['lon']) for p in e['geometry']]) for e in els if e['type'] == 'way'}
    roads, lines, built, lots, courts = [], {}, [], [], []
    for i, (t, p) in ways.items():
        if len(p) < 2: continue
        if 'highway' in t:
            l = LineString(p).intersection(AREA)
            for q in (l.geoms if hasattr(l, 'geoms') else [l]):
                if q.is_empty or q.length < 2: continue
                if t['highway'] in WIDE: roads.append((q, WIDE[t['highway']]))
                elif t['highway'] == 'cycleway': lines['cycleway'] = q
        elif 'building' in t and len(p) > 3 and i == 732563379: built.append(Polygon(p).buffer(0))
        elif t.get('amenity') == 'parking' and len(p) > 3: lots.append(Polygon(p).buffer(0).intersection(AREA))
        elif t.get('leisure') == 'pitch' and len(p) > 3: courts.append(Polygon(p).buffer(0).intersection(AREA))
        elif t.get('natural') == 'coastline': lines['coast'] = LineString(p)
    # Neighbours that the map doesn't show but the photographs do: tall blocks in the gated estate west of the park, and one more beside
    # the hotel's north end. Their heights are guesses.
    guessed = [box(-150, 10, -120, 38), box(-110, -40, -82, -14), box(-120, 40, -94, 60), box(46, -92, 66, -60)]
    homes = built + guessed
    block = unary_union(homes + [HOTEL, FORECOURT])
    tarmac = unary_union([l.buffer(w / 2, join_style=1) for l, w in roads]).difference(block.buffer(.5)).intersection(AREA)
    # The front drive: from Rua Martinho de Mesquita to the hotel's forecourt, with a layby.
    drive = box(-27, 24, -14, 44)
    paved = unary_union([drive, FORECOURT.buffer(0)]).difference(HOTEL)
    cyc = lines['cycleway']
    # The orla: the cycle path, and the Portuguese pavement of the promenade on both sides of it, then sand down to the coast line.
    path = cyc.buffer(1.6, cap_style=2)
    prom = cyc.buffer(7.5, cap_style=2).difference(path).difference(tarmac)
    coast = lines['coast']
    edge = [(x, y + 7.5) for x, y in cyc.coords]
    shore = [(x, coast.interpolate(coast.project(Point(x, 197))).y) for x in range(-170, 176, 5)]
    sand = Polygon(edge + [shore[-1]] + list(reversed(shore)) + [shore[0]]).buffer(0).intersection(AREA).difference(prom)
    pavements = unary_union([l.buffer(w / 2 + 2.6, join_style=1) for l, w in roads]).difference(tarmac).difference(block.buffer(.3))
    pavements = pavements.difference(prom).difference(path).difference(sand).difference(drive).intersection(AREA)
    flat('road', .02, tarmac.difference(block).difference(drive))
    flat('paving', .10, paved)
    flat('sidewalk', .10, pavements.difference(paved))
    flat('concrete', .10, unary_union(lots).difference(tarmac).difference(block) if lots else Point(0, 0).buffer(.1))
    flat('concrete', .10, unary_union(courts).difference(block)) if courts else None
    flat('road', .06, path.difference(tarmac))
    flat('mosaic', .10, prom)
    flat('sand', .02, sand.difference(path))
    for p in polys(pavements.difference(paved)):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.simplify(.15).coords)
            for a, b in zip(c, c[1:]):
                l = LineString((a, b))
                if l.length > .5 and l.interpolate(.5, normalized=True).buffer(.4).intersects(tarmac): out.append(f'kerb {pts((a, b))}')
    for l, w in roads:
        if w >= 8:
            for q, turn in along(l, 8, 2):
                if tarmac.contains(q.buffer(1.2)) and not block.contains(q): out.append(f'mark line {num(q.x)},{num(q.y)} {num(math.degrees(turn))} 3 .12')
    # Our guess, for the heights and the looks: the neighbour next door is a cream block of fourteen storeys.
    for p in built: house(p, 46, 14, 'outside')
    for p in guessed: house(p, rnd.choice((30, 34, 38)), 9, rnd.choice(('outside', 'panel', 'panel')))
    # Palms: both sides of the avenue, along the promenade, the hotel's front and Rua Martinho de Mesquita (the positions are guesses; the
    # photographs show them at the door and in the park).
    for l, w in roads:
        if w >= 8 and l.length > 60:
            for q, turn in along(l, 15, 3):
                for side in (-1, 1):
                    x, y = q.x - math.sin(turn) * side * (w / 2 + 2.2), q.y + math.cos(turn) * side * (w / 2 + 2.2)
                    if pavements.contains(Point(x, y)) and not block.buffer(2).contains(Point(x, y)): out.append(f'thing palm {num(x)},{num(y)} .1 {rnd.randrange(360)}')
    for q, turn in along(cyc.intersection(AREA), 12, 4):
        x, y = q.x - math.sin(turn) * 6.5, q.y + math.cos(turn) * 6.5
        out.append(f'thing palm {num(x)},{num(y)} .1 {rnd.randrange(360)}')
    for x, y in ((-12, 24), (-12, 44), (-4, 25), (-4, 43), (-26 + 3.5, 8), (-26 + 3.5, 60), (-22, 12), (-22, 56)): out.append(f'thing palm {x},{y} .1 {rnd.randrange(360)}')
    for i, (x, y) in enumerate(((-21, 20), (-21, 26), (-21, 33), (-21, 40), (-21, 47))):
        if i in (1, 2): continue
        out.append(f'car {x},{y} {rnd.choice((88, 90, 92))} {rnd.randrange(1000)}')
    head = ['# The ground round Windsor Tower, made by tools/world/windsor_grounds.py: don\'t edit. Map data (c) OpenStreetMap contributors, ODbL 1.0.',
            '# Plan points are the hotel\'s own, as in windsor.txt. Roads, the next-door block, the shore and the cycle path are the map\'s; heights, looks, palms,',
            '# cars, the pavement pattern and the four neighbours the map lacks are guesses. See docs/WINDSOR.md.']
    open('assets/world/windsor_grounds.txt', 'w').write('\n'.join(head + out) + '\n')
    print(len(out), 'lines', len(built), 'mapped and', len(guessed), 'guessed blocks')


if __name__ == '__main__':
    main()
