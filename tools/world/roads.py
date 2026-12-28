#!/usr/bin/env python3
"""Writes the roads' own line kinds into the ground files, for the roads solver (be.roads) to read. Pure Python 3, standard library only.

The roads, their junctions, crossings and driveways are those of OpenStreetMap (c) OpenStreetMap contributors, ODbL 1.0. The widths,
lane counts and pavements are our table (below), not the map's: OpenStreetMap rarely has them. Nothing here is randomised: the same
input gives the same bytes.

Lines (plan metres `x,y` as in the other ground lines, y being the world's z; numbers to two decimals):

    road KIND [lanes=N] [width=M] [one=1] [walkm=W] [walkp=W] [granite=1] [mosaic=1] [seed=N] [name=text] x,y x,y ...
        One road from junction to junction, a centre line in the direction of travel (the way's direction; reversed for oneway=-1).
        lanes counts both directions; width is kerb to kerb; walkm / walkp are the pavements on the negative / positive side, and
        positive is the RIGHT of travel (unit vector (-sin h, cos h) for heading h = atan2(dy, dx)). seed is the way id modulo 10^6
        (plus 7 per extra piece of a split way); name has underscores for spaces and no accents.
    footprint x,y x,y ...                a closed ring (no repeated first point) of a building that roads keep clear of
    crossing x,y long=L side=0           a pedestrian crossing where a footway=crossing way meets a road
    drive x,y long=L side=S              a driveway (service=driveway) meeting a road that has pavements; S is the side of the road the
                                          driveway lies on (+1 right of travel, -1 left); L is the driveway's width
    end x,y KIND                         what a road end is: join (another road's end is there), edge (the plan's boundary cut it),
                                          loop (the road's two ends are the same point), park (a free end inside or on an amenity=parking
                                          lot), entrance (a free end of a driveway or service way at a garage). Free ends elsewhere are
                                          left out. turn, hammer and bay ends, and `hump` and `bay` lines, are never written: the map
                                          has no such data (traffic_calming and bus lay-bys are node tags, which `out geom` of ways omits).

Kinds, from the highway tag (widths in metres, per lane in brackets; Brazil's DNIT and CET-Rio lanes are 2.75 to 3.5 m, and NACTO's
Urban Street Design Guide gives 3.0 to 3.4 m for city streets and 3.0 to 3.7 m for arterials):
    highway                      kind      lanes (tag, else)   width                          pavement each side
    service (plain)              service   tag, else 2 / 1     6.0 two way, 4.0 one way        none
    service=parking_aisle        service   2 / 1               6.0 two way, 4.5 one way        none
    service=driveway             service   1                   4.2                             none
    residential, unclassified    street    tag, else 2 / 1     lanes*3.0 (3.25 unclassified)   2.0
    living_street                street    2 / 1               5.5                             1.5
    tertiary                     street    tag, else 2 / 1     lanes*3.5                       2.0
    secondary, primary           avenue    tag, else 2 / 1     lanes*3.5                       3.0
    *_link                       as the road it links, one lane unless tagged
    cycleway                     cycle     1 / 2               2.0 one way, 3.0 two way        none
    cycleway named "Orla"        promenade 2                   3.2 (the cycle path)            5.9 and mosaic=1
A one-way road with one lane is never narrower than 4.5 m. A `width` tag in metres overrides the table. Sidewalk tags are obeyed
(sidewalk=left/right/both/no/none/separate; left is the negative side). Hill roads (the hospital hill approach, see below) are kind hill,
walk 0, width 7.0 (Livingston Street) or 5.5 (service ways). footway, steps and path ways are not roads: footway=crossing ones become
`crossing` lines. Windsor's streets get granite=1 (Rio's kerbs are granite).

The hospital hill approach is what tools/world/grade.py's `approach` keeps: from the plan point (56.3, -200) towards (267, -296), south
of the campus plan area. The way that runs along it (the tertiary road Livingston Street) is kind hill throughout; service ways within
25 m of it are hill outside the plan area; every other way is cut at the plan area's edge (`end ... edge`).

Splicing:

    python3 tools/world/roads.py splice assets/world/grounds.txt mission.json
    python3 tools/world/roads.py splice assets/world/windsor_grounds.txt windsor_osm.json

removes every old `road `, `footprint `, `crossing `, `drive `, `hump `, `bay ` and `end ` line (and the old `# roads:` comment) and appends
the new ones, the last a one-line `# roads:` comment. Run twice, the file is the same bytes. mission.json is Overpass's answer used by grounds.py;
windsor_osm.json that of windsor_grounds.py (its docstring has the query). Windsor needs its map: with `none` the splice stops.
"""
import json, math, sys, unicodedata

KINDS = ('service', 'street', 'avenue', 'hill', 'cycle', 'promenade')
OWN = ('road ', 'footprint ', 'crossing ', 'drive ', 'hump ', 'bay ', 'end ', '# roads:')

# --- the hospital's campus (the same plan as grounds.py: keep the constants in step) ---
MAIN = 269645404
CKX, CKY = 111320 * math.cos(math.radians(35.5767)), 110950
LEAN = math.radians(-23.8)
CAMPUS_AREA = (-262, -190, 300, 230)
NORTH_TOWER, FRONT, BAY = (0, 0, 114, 78), (10, 78, 104, 96), (-22, 0, 0, 32)
HILL_FOOT, HILL_AXIS, HILL_REACH = (56.317, -200.0), (221.46948, -100.7536), 25.0   # grade.py `approach`; service ways this near

# --- Windsor (the same plan as windsor_grounds.py) ---
LAT0, LON0 = -23.0116, -43.3219
WKX, WKY = 111320 * math.cos(math.radians(LAT0)), 110950.0
WT = math.radians(12.7)
EAST0, NORTH0 = 2.75, 48.58
WINDSOR_AREA = (-170, -125, 175, 205)
HOTEL = (-0.6, -0.6, 40.6, 65.4)


def campus_plan(els):
    """The plan function of grounds.py's `load`: a point {'lat','lon'} to the hospital's plan (x, y)."""
    g = next(e for e in els if e['id'] == MAIN)['geometry']
    lon = (min(p['lon'] for p in g) + max(p['lon'] for p in g)) / 2
    lat = (min(p['lat'] for p in g) + max(p['lat'] for p in g)) / 2

    def plan(p):
        x, y = (p['lon'] - lon) * CKX, (lat - p['lat']) * CKY
        u, v = x * math.cos(LEAN) + y * math.sin(LEAN), -x * math.sin(LEAN) + y * math.cos(LEAN)
        return -73 - v, u + 60
    return plan


def windsor_plan(p):
    """The plan function of windsor_grounds.py's `plan`, for a point {'lat','lon'}."""
    de, dn = (p['lon'] - LON0) * WKX - EAST0, (p['lat'] - LAT0) * WKY - NORTH0
    return de * math.cos(WT) - dn * math.sin(WT), -de * math.sin(WT) - dn * math.cos(WT)


def num(v):
    s = f'{v:.2f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def txt(p):
    return f'{num(p[0])},{num(p[1])}'


def pts(ps):
    return ' '.join(txt(p) for p in ps)


def dedupe(ps):
    """Drops consecutive points that print the same."""
    out = []
    for p in ps:
        if not out or txt(p) != txt(out[-1]): out.append(p)
    return out


def length(ps):
    return sum(math.dist(a, b) for a, b in zip(ps, ps[1:]))


def inside(area, p, eps=0.0):
    return area[0] - eps <= p[0] <= area[2] + eps and area[1] - eps <= p[1] <= area[3] + eps


def cut(area, ps):
    """Cuts a polyline at the area's edge. Returns [(points, inside?, start_is_cut, end_is_cut)]."""
    x0, y0, x1, y1 = area
    q = [ps[0]]
    for a, b in zip(ps, ps[1:]):
        ts = []
        for lo, hi, i in ((x0, x1, 0), (y0, y1, 1)):
            d = b[i] - a[i]
            if d:
                ts += [t for t in ((lo - a[i]) / d, (hi - a[i]) / d) if 0 < t < 1]
        for t in sorted(ts): q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        q.append(b)
    runs = []
    for a, b in zip(q, q[1:]):
        if a == b: continue
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ins = inside(area, m)
        if runs and runs[-1][1] == ins: runs[-1][0].append(b)
        else: runs.append([[a, b], ins])
    return [(r, ins, i > 0, i < len(runs) - 1) for i, (r, ins) in enumerate(runs)]


def seg_hit(a, b, c, d):
    """Where segments ab and cd cross, or None."""
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12: return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
    u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    return (a[0] + r[0] * t, a[1] + r[1] * t) if 0 <= t <= 1 and 0 <= u <= 1 else None


def near_seg(p, a, b):
    """The nearest point of segment ab to p, and the distance."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = dx * dx + dy * dy
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)) if l else 0
    q = (a[0] + t * dx, a[1] + t * dy)
    return q, math.dist(p, q)


def near_line(p, ps):
    best = (None, 1e18, 0)
    for i, (a, b) in enumerate(zip(ps, ps[1:])):
        q, d = near_seg(p, a, b)
        if d < best[1]: best = (q, d, i)
    return best


def in_ring(p, ring):
    c = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]): c = not c
    return c


def ring_dist(p, ring):
    return 0.0 if in_ring(p, ring) else near_line(p, ring + ring[:1])[1]


def ascii_name(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return ''.join(c if c.isalnum() or c in '-.' else '_' for c in s).strip('_')


def first_num(v, default=None):
    try: return float(str(v).split(';')[0].replace(',', '.').split()[0])
    except (ValueError, IndexError): return default


# --- the table ---
def spec(t, hill=False, windsor=False):
    """(kind, lanes, width, walk) for a highway tag set, or None when it is no road. walk is the pavement each side."""
    h = t.get('highway')
    base = h[:-5] if h and h.endswith('_link') else h
    link = base != h
    one = t.get('oneway') in ('yes', '1', '-1', 'true') or t.get('junction') in ('roundabout', 'circular')
    lanes = first_num(t.get('lanes'))
    lanes = int(lanes) if lanes else None
    if base == 'cycleway':
        if 'orla' in t.get('name', '').lower(): return 'promenade', 2, 3.2, 5.9
        return 'cycle', 1 if one else 2, 2.0 if one else 3.0, 0.0
    if base == 'service':
        if t.get('service') == 'driveway' or t.get('service') == 'drive-through': kind, ln, w = 'service', 1, 4.2
        elif t.get('service') == 'parking_aisle': kind, ln, w = 'service', lanes or (1 if one else 2), 4.5 if one else 6.0
        else: kind, ln, w = 'service', lanes or (1 if one else 2), 4.0 if one else 6.0
        if hill: kind, w = 'hill', 5.5
        return kind, ln, w, 0.0
    if base in ('residential', 'unclassified', 'living_street', 'tertiary'):
        ln = lanes or (1 if (one or link) else 2)
        per = {'tertiary': 3.5, 'unclassified': 3.25, 'living_street': 2.75}.get(base, 3.0)
        w = 5.5 if base == 'living_street' and ln == 2 else ln * per
        walk = 1.5 if base == 'living_street' else 2.0
        if ln == 1: w = max(w, 4.5)
        if hill: return 'hill', ln, 7.0, 0.0
        return 'street', ln, w, walk
    if base in ('secondary', 'primary'):
        ln = lanes or (1 if link else 2)
        if hill: return 'hill', ln, 7.0, 0.0
        return 'avenue', ln, max(ln * 3.5, 4.5), 3.0
    return None


def walks(t, walk, rev):
    """(walkm, walkp) from the sidewalk tag; left is negative. A reversed way swaps them."""
    s = t.get('sidewalk')
    m = p = walk
    if s in ('no', 'none', 'separate'): m = p = 0.0
    elif s == 'left': p = 0.0
    elif s == 'right': m = 0.0
    if rev: m, p = p, m
    return m, p


def key(p):
    return txt(p)


def lines_for(ways, area, plan_hill=None, windsor=False, lots=(), garages=(), crossings=()):
    """The road, crossing, drive and end lines. ways: [(id, tags, plan points)]. plan_hill(id, tags, pts) -> 'all' / 'outside' / None."""
    pieces = []
    for wid, t, ps in ways:
        h = t.get('highway')
        if not h or h in ('footway', 'steps', 'path', 'pedestrian', 'corridor', 'bridleway', 'construction', 'proposed'): continue
        ps = dedupe(ps)
        if len(ps) < 2: continue
        rev = t.get('oneway') == '-1'
        if rev: ps = ps[::-1]
        mode = plan_hill(wid, t, ps) if plan_hill else None
        if spec(t, False) is None: continue
        if mode == 'all': runs = [(ps, True, False, False)]
        else: runs = cut(area, ps)
        for k, (r, ins, c0, c1) in enumerate(runs):
            if not ins and mode != 'outside': continue
            hill = mode == 'all' or (mode == 'outside' and not ins)
            kind, lanes, width, walk = spec(t, hill)
            pieces.append(dict(id=wid, k=k, tags=t, pts=r, kind=kind, lanes=lanes, width=width, walk=walk, rev=rev, c0=c0 and mode != 'all', c1=c1 and mode != 'all'))
    # Where another way's vertex lies on this one, split it.
    count = {}
    for p in pieces:
        for q in p['pts']: count[key(q)] = count.get(key(q), 0) + 1
    roads = []
    for p in pieces:
        ps = p['pts']
        idx = [0] + [i for i in range(1, len(ps) - 1) if count[key(ps[i])] >= 2] + [len(ps) - 1]
        for n, (a, b) in enumerate(zip(idx, idx[1:])):
            sub = ps[a:b + 1]
            if len(sub) < 2: continue
            roads.append(dict(p, pts=sub, k=p['k'] * 100 + n, c0=p['c0'] and a == 0, c1=p['c1'] and b == len(ps) - 1))
    out = []
    for r in roads:
        t = r['tags']
        m, q = walks(t, r['walk'], r['rev'])
        a = [f'road {r["kind"]}', f'lanes={r["lanes"]}', f'width={num(first_num(t.get("width"), r["width"]))}']
        one = t.get('oneway') in ('yes', '1', '-1', 'true') or t.get('junction') in ('roundabout', 'circular')
        if one: a.append('one=1')
        if r['kind'] in ('street', 'avenue', 'promenade') and (m or q):
            a += [f'walkm={num(m)}', f'walkp={num(q)}']
        if windsor and r['kind'] in ('street', 'avenue'): a.append('granite=1')
        if r['kind'] == 'promenade': a.append('mosaic=1')
        a.append(f'seed={(r["id"] % 1000000 + 7 * r["k"]) % 1000000}')
        if t.get('name'): a.append('name=' + ascii_name(t['name']))
        a.append(pts(r['pts']))
        r['line'] = ' '.join(a)
        out.append(r['line'])
    # Ends.
    ends = {}
    for r in roads:
        for i, (q, c) in enumerate(((r['pts'][0], r['c0']), (r['pts'][-1], r['c1']))):
            e = ends.setdefault(key(q), dict(p=q, n=0, cut=False, loop=False, drive=False, service=False))
            e['n'] += 1
            e['cut'] = e['cut'] or c
            e['loop'] = e['loop'] or key(r['pts'][0]) == key(r['pts'][-1])
            e['drive'] = e['drive'] or r['tags'].get('service') in ('driveway', 'drive-through')
            e['service'] = e['service'] or r['kind'] in ('service', 'hill') and r['tags'].get('highway') == 'service'
    for k, e in ends.items():
        p = e['p']
        if e['loop']: kind = 'loop'
        elif e['cut']: kind = 'edge'
        elif e['n'] >= 2: kind = 'join'
        elif any(ring_dist(p, l) <= 1.0 for l in lots): kind = 'park'
        elif e['service'] and any(ring_dist(p, g) <= 3.0 for g in garages): kind = 'entrance'
        else: continue
        out.append(f'end {k} {kind}')
    # Crossings: where a footway=crossing way meets a road.
    done = set()
    for c in crossings:
        hit = None
        for r in roads:
            for a, b in zip(c, c[1:]):
                for d, e in zip(r['pts'], r['pts'][1:]):
                    hit = hit or (seg_hit(a, b, d, e), r)
            if hit and hit[0]: break
        if not hit or not hit[0]:
            best = min(((near_line(q, r['pts']), r) for q in c for r in roads), key=lambda z: z[0][1], default=None)
            if not best or best[0][1] > 3.0: continue
            hit = (best[0][0], best[1])
        p, r = hit
        if txt(p) in done: continue
        done.add(txt(p))
        out.append(f'crossing {txt(p)} long={"4" if r["kind"] == "avenue" else "3" if r["kind"] in ("service", "hill") else "3.5"} side=0')
    # Drives: a driveway's end on a road that has pavements.
    done = set()
    for r in roads:
        if r['tags'].get('service') not in ('driveway', 'drive-through'): continue
        for end, nxt in ((r['pts'][0], r['pts'][1]), (r['pts'][-1], r['pts'][-2])):
            for o in roads:
                if o is r or not o['walk'] or o['kind'] == 'hill': continue
                ks = [key(q) for q in o['pts']]
                if key(end) not in ks: continue
                i = ks.index(key(end))
                a, b = o['pts'][max(i - 1, 0)], o['pts'][min(i + 1, len(o['pts']) - 1)]
                h = math.atan2(b[1] - a[1], b[0] - a[0])
                side = 1 if (nxt[0] - end[0]) * -math.sin(h) + (nxt[1] - end[1]) * math.cos(h) > 0 else -1
                m, q = walks(o['tags'], o['walk'], o['rev'])
                if (q if side > 0 else m) and key(end) not in done:
                    done.add(key(end))
                    out.append(f'drive {key(end)} long={num(r["width"])} side={side}')
    return out


def ring_lines(rings):
    out = []
    for r in rings:
        r = dedupe(r)
        if len(r) > 1 and txt(r[0]) == txt(r[-1]): r = r[:-1]
        if len(r) >= 3: out.append('footprint ' + pts(r))
    return out


def box_ring(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def lots_garages(items, area):
    """Parking lots (amenity=parking rings) and garage-like building rings of the plan, from [(id, tags, pts)]."""
    lots, garages = [], []
    for i, t, p in items:
        if len(p) < 4 or 'highway' in t: continue
        r = dedupe(p)[:-1] if txt(p[0]) == txt(p[-1]) else dedupe(p)
        if len(r) < 3: continue
        if t.get('building') in ('garage', 'garages', 'carport', 'parking') or t.get('parking') == 'multi-storey': garages.append(r)
        if t.get('amenity') == 'parking': lots.append(r)
    return lots, garages


def plan_items(els, plan_fn):
    return [(e['id'], e.get('tags', {}), [plan_fn(p) for p in e['geometry']]) for e in els if e.get('type', 'way') == 'way' and 'geometry' in e]


def deck_rings(existing):
    """The garage decks grounds.py laid, from its `garage x,y turn=T long=L wide=W levels=N` lines: rect(long + 12, wide) turned."""
    out = []
    for l in existing:
        w = l.split()
        if not w or w[0] != 'garage': continue
        x, y = map(float, w[1].split(','))
        kv = dict(s.split('=') for s in w[2:] if '=' in s)
        turn, lo, wi = math.radians(float(kv['turn'])), float(kv['long']) + 12, float(kv['wide'])
        c, s = math.cos(turn), math.sin(turn)
        out.append([(x + a * c - b * s, y + a * s + b * c) for a, b in ((-lo / 2, -wi / 2), (lo / 2, -wi / 2), (lo / 2, wi / 2), (-lo / 2, wi / 2))])
    return out


def finish(lines, src):
    """The lines and, last, the one-line `# roads:` comment."""
    n = sum(l.startswith('road ') for l in lines)
    return lines + [f'# roads: {n} roads and {len(lines)} lines for the roads solver from OpenStreetMap (ODbL), {src}; made by tools/world/roads.py']


def campus_lines(els, plan_fn, area, existing=()):
    """The new lines for the hospital campus. els: Overpass elements (`out geom`); plan_fn: point {'lat','lon'} -> plan (x, y);
    area: (x0, y0, x1, y1) or anything with .bounds, the plan area; existing: the file's other lines (the `garage` ones give the decks)."""
    area = tuple(getattr(area, 'bounds', area))
    items = plan_items(els, plan_fn)
    foot, a = [], area
    main = None
    for i, t, p in items:
        if i == MAIN: main = p
        elif 'building' in t and 'highway' not in t and len(p) >= 4 and all(inside(a, q) for q in p): foot.append(p)
    foot += [box_ring(b) for b in (NORTH_TOWER, FRONT, BAY)] + ([main] if main else []) + deck_rings(existing)
    lots, garages = lots_garages(items, a)
    ax = (HILL_AXIS[0], HILL_AXIS[1])
    n = math.hypot(*ax)
    ax = (ax[0] / n, ax[1] / n)
    far = (HILL_FOOT[0] + ax[0] * 96 / -ax[1], HILL_FOOT[1] + ax[1] * 96 / -ax[1])

    def hill(i, t, ps):
        if 'highway' not in t or t['highway'] in ('footway', 'steps', 'path'): return None
        d = min(near_line(q, [HILL_FOOT, far])[1] for q in ps)
        if t['highway'] == 'tertiary' and d < 5: return 'all'
        return 'outside' if d <= HILL_REACH and not all(inside(a, q) for q in ps) else None
    crossings = [p for i, t, p in items if t.get('footway') == 'crossing' and all(inside(a, q) for q in p)]
    rs = lines_for(items, a, hill, False, lots, garages, crossings)
    return finish(ring_lines(foot) + rs, 'the campus streets, parking aisles and buildings')


def windsor_lines(els, plan_fn, area, existing=()):
    """The new lines for the ground round Windsor Tower; arguments as campus_lines (existing is unused)."""
    area = tuple(getattr(area, 'bounds', area))
    items = plan_items(els, plan_fn)
    lots, garages = lots_garages(items, area)
    crossings = [p for i, t, p in items if t.get('footway') == 'crossing' and all(inside(area, q) for q in p)]
    return finish(ring_lines([box_ring(HOTEL)]) + lines_for(items, area, None, True, lots, garages, crossings), 'the streets, the orla and the hotel')


def report(lines):
    """Prints counts per kind, road length per kind and the road ends that touch nothing; returns the numbers."""
    count, total, ends = {}, {}, []
    for l in lines:
        w = l.split()
        if not w or w[0] == '#': continue
        count[w[0]] = count.get(w[0], 0) + 1
        if w[0] == 'road':
            ps = [tuple(map(float, s.split(','))) for s in w if ',' in s and s[0] in '-0123456789']
            total[w[1]] = total.get(w[1], 0) + length(ps)
            ends += [ps[0], ps[-1]]
    lone = [e for i, e in enumerate(ends) if not any(math.dist(e, o) <= 1.0 for j, o in enumerate(ends) if j != i)]
    print('lines:', ', '.join(f'{k} {v}' for k, v in sorted(count.items())))
    print('road length (m):', ', '.join(f'{k} {total[k]:.0f}' for k in sorted(total)))
    print('road ends touching no other road end (within 1 m):', len(lone), 'of', len(ends))
    return count, total, len(lone)


def splice(path, lines):
    raw = open(path, 'rb').read().split(b'\n')
    if raw and raw[-1] == b'': raw.pop()
    keep = [l for l in raw if not l.decode('utf-8', 'replace').startswith(OWN)]
    new = b'\n'.join(keep + [l.encode('utf-8') for l in lines]) + b'\n'
    open(path, 'wb').write(new)


def main():
    if len(sys.argv) != 4 or sys.argv[1] != 'splice':
        sys.exit('usage: roads.py splice FILE OSM.json|none')
    path, osm = sys.argv[2], sys.argv[3]
    old = [l for l in open(path, encoding='utf-8').read().split('\n') if not l.startswith(OWN)]
    if 'windsor' in path.replace('\\', '/').split('/')[-1]:
        if osm == 'none': sys.exit('windsor_grounds.txt needs the map: give the Overpass answer of windsor_grounds.py')
        els = json.load(open(osm))['elements']
        lines = windsor_lines(els, windsor_plan, WINDSOR_AREA)
    else:
        els = json.load(open(osm))['elements']
        lines = campus_lines(els, campus_plan(els), CAMPUS_AREA, old)
    splice(path, lines)
    report(lines)


if __name__ == '__main__':
    main()
