#!/usr/bin/env python3
"""Lays out the mall "Shopping Cajueiro" on the site of BarraShopping, Barra da Tijuca, Rio de Janeiro, and writes assets/world/mall.txt.

What is real and what is guessed is in docs/game/MALL.md. In short: the outline of the building is OpenStreetMap's (relation 15800919, snapped
to a 6 m grid, so slanting faces are stepped); the storeys' names and order, the entrances' letters, the medical centre, the underground
parking and the stores' character come from public pages; every wall, shop, gallery and fitting inside is our own plan.

File metres: x runs east and y runs south (the world's z). The map's metres are

    world x = -4040 + x        world z = -1700 + y          (map origin 23.0116 S, 43.3219 W; east +x, south +z)

Storeys: B1 (parking), 1 "Lagoa", 2 "Americas", 3 and 4 "Centro Medico I and II".

    python3 tools/world/mall.py [--draw DIR]
"""
import collections, json, math, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHIFT = (40, 55)                              # plan metres -> file metres (keeps every coordinate positive)
WORLD0 = (-4040.0, -1700.0)                   # the file's (0, 0) on the map
G = 6                                         # the outline is snapped to this grid
EPS = 1e-6
OPEN = {'garage', 'gallery', 'atrium', 'entrance', 'foodcourt', 'escalator', 'concourse', 'lift_lobby', 'plaza', 'cinema_foyer'}   # no walls between these
OUTSIDE = {'street', 'terrace'}
BACKS = {'store', 'cinema', 'clinic', 'anchor', 'hotzone', 'toilet'}
FRONTS = {'shop', 'unit', 'food', 'supermarket'}
DOORABLE = OPEN | {'service'}
NOWINDOW = {'stairs', 'lift', 'shaft', 'store', 'service', 'dock', 'garage', 'toilet', 'plant', 'cinema', 'unit', 'clinic_store'}
WIDE = {'shop': 1.5, 'anchor': 2.4, 'supermarket': 2.4, 'lift': 1.3, 'toilet': 1.2, 'store': 1.4, 'cinema_foyer': 2.4, 'service': 1.5, 'dock': 2.6, 'clinic': 1.2,
        'cinema': 1.6, 'food': 1.6, 'unit': 1.6, 'garage': 1.4, 'stairs': 1.5}


def load_outline():
    rings = json.load(open(os.path.join(HERE, 'mall_outline.json')))
    class P(list): pass
    def wrap(pts):
        q = P(pts); q.lo = (min(a for a, b in pts), min(b for a, b in pts)); q.hi = (max(a for a, b in pts), max(b for a, b in pts)); return q
    outs = [wrap(r['pts']) for r in rings if r['role'] == 'outer']
    ins = [wrap(r['pts']) for r in rings if r['role'] == 'inner']
    return outs, ins


def inside(x, y, pts):
    if x < pts.lo[0] or x > pts.hi[0] or y < pts.lo[1] or y > pts.hi[1]: return False
    r, j = False, len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: r = not r
        j = i
    return r


def footprint():
    """Whole metres that are inside the building (snapped to the 6 m grid by a vote of nine points), and those in its open courtyards."""
    outs, ins = load_outline()
    cells, courts = set(), set()
    for gj in range(0, 228 // G):
        for gi in range(0, 546 // G):
            c = h = 0
            for a in (.2, .5, .8):
                for b in (.2, .5, .8):
                    x, y = (gi + a) * G, (gj + b) * G
                    c += any(inside(x, y, p) for p in outs); h += any(inside(x, y, p) for p in ins)
            for dj in range(G):
                for di in range(G):
                    if c >= 5 and h < 5: cells.add((gi * G + di, gj * G + dj))
                    if c >= 5 and h >= 5: courts.add((gi * G + di, gj * G + dj))
    return cells, courts


class Level:
    def __init__(s, name, floor, h, mask):
        s.name, s.floor, s.h, s.mask = name, floor, h, set(mask)
        s.rooms, s.things, s.own, s.cell, s.label, s.shops = {}, [], {}, {}, {}, []
        s.extra_cells = set()

    def free(s, x0, y0, x1, y1):
        return all((i, j) in s.mask and (i, j) not in s.cell for i in range(x0, x1) for j in range(y0, y1))

    def room(s, name, kind, x0, y0, x1, y1, own=None, label=None, outdoors=False):
        full = f'{s.name}.{name}'
        assert full not in s.rooms, full
        assert x1 - x0 >= 1 and y1 - y0 >= 1, (full, x0, y0, x1, y1)
        for i in range(x0, x1):
            for j in range(y0, y1):
                assert (i, j) not in s.cell, ('overlap', full, s.cell[i, j], i, j)
                assert outdoors or (i, j) in s.mask, ('outside the building', full, i, j)
                s.cell[i, j] = full
        s.rooms[full] = (kind, x0, y0, x1, y1)
        if own: s.own[full] = f'{s.name}.{own}'
        if label: s.label[full] = label
        return full

    def thing(s, kind, x, y, heading=0):
        s.things.append((kind, round(x, 2), round(y, 2), round(heading) % 360))


def decompose(cells):
    """Free cells as rectangles, widest runs first from the top left."""
    left, out = set(cells), []
    while left:
        i, j = min(left, key=lambda c: (c[1], c[0]))
        w = 0
        while (i + w, j) in left: w += 1
        d = 1
        while all((i + k, j + d) in left for k in range(w)): d += 1
        out.append((i, j, i + w, j + d))
        for a in range(i, i + w):
            for b in range(j, j + d): left.discard((a, b))
    return out


def merge_strips(rects):
    """Neighbouring rectangles of one width and the same x range joined, so there are fewer."""
    changed = True
    rects = list(rects)
    while changed:
        changed = False
        for a in rects:
            for b in rects:
                if a is not b and a[0] == b[0] and a[2] == b[2] and a[3] == b[1]:
                    rects.remove(a); rects.remove(b); rects.append((a[0], a[1], a[2], b[3])); changed = True; break
            if changed: break
    return rects


# ---- the plan: where things are, in plan metres (the outline's own: x east, y south) ---------------------------------------------

# Galleries: name -> (x0, y0, x1, y1). Ten metres wide; shops stand on both sides.
GALLERIES = dict(
    G1=(6, 64, 300, 74),                       # the long west gallery, through both rings and past the atria
    R1N=(14, 28, 60, 38), R1W=(14, 38, 24, 64), R1E=(50, 38, 60, 64),     # a ring round the first courtyard
    R2N=(90, 28, 138, 38), R2W=(90, 38, 100, 64), R2E=(128, 38, 138, 64),  # and the second
    X1=(150, 22, 160, 112), X2=(210, 33, 220, 112),
    G4=(14, 90, 60, 100), T1=(72, 74, 82, 150),
    C1=(300, 10, 310, 150), C2=(350, 56, 360, 212), C3=(440, 124, 450, 216),
    G6=(310, 138, 520, 148), G9=(310, 84, 395, 94), G8=(360, 176, 440, 186),
)
# Atria: open on level 1, a void with a five metre walk round it on level 2, a skylight over it.
ATRIA = dict(A1=(138, 52, 172, 74), A2=(200, 54, 230, 74), A3=(284, 54, 326, 74), A4=(335, 126, 375, 160))
FOOD = (450, 148, 512, 182)                     # the food court: an atrium too, with stalls round it
# Escalator pairs in a gallery: (name, gallery, start along it, length). Lanes run along the gallery.
ESCALATORS = [('esc1', 'G1', 100, 14), ('esc2', 'G1', 244, 14), ('esc3', 'G6', 400, 14), ('esc4', 'X1', 84, 14)]

FIT_X = 355
ANCHORS = [  # name, kind, rect, levels that have it, label
    ('grande_rio', 'anchor', (160, 74, 210, 112), '12', 'Lojas Grande Rio (department store)'),
    ('estrela', 'anchor', (220, 74, 300, 112), '12', 'Magazine Estrela (home and electronics)'),
    ('compra_certa', 'supermarket', (232, 40, 284, 64), '1', 'Supermercado Compra Certa'),
    ('hotzone', 'hotzone', (400, 152, 438, 214), '1', 'Zona Quente (play park)'),
    ('moda_total', 'anchor', (400, 152, 438, 214), '2', 'Moda Total (clothes megastore)'),
]
ENTRANCES = [  # name, gallery, end, label
    ('portaria_k', 'G1', 'W', 'K'), ('portaria_l', 'T1', 'S', 'L'), ('portaria_p', 'X1', 'S', 'P'), ('portaria_a', 'X2', 'S', 'A'),
    ('portaria_b', 'C1', 'S', 'B'), ('portaria_c', 'C2', 'S', 'C'), ('portaria_d', 'G6', 'E', 'D'), ('portaria_e', 'C3', 'S', 'E'),
    ('portaria_f', 'C1', 'N', 'F'), ('portaria_g', 'X1', 'N', 'G'),
]
CORES = [  # a stairs room and two lifts on a gallery's side: name, gallery, side, along, levels
    ('core1', 'G1', 'N', 40, 'B1,1,2'), ('core2', 'G1', 'S', 120, 'B1,1,2'), ('core3', 'G1', 'N', 188, 'B1,1,2'), ('core4', 'G1', 'S', 270, 'B1,1,2'),
    ('core5', 'T1', 'E', 106, 'B1,1,2,3,4'), ('core6', 'C1', 'W', 60, '1,2'), ('core7', 'C2', 'E', 90, '1,2'), ('core8', 'G6', 'S', 330, '1,2'), ('core9', 'C3', 'W', 190, '1,2'),
    ('core10', 'G4', 'N', 20, 'B1,1,2'),
]
TOILETS = [('wc_a', 'G1', 'N', 70, '1,2'), ('wc_b', 'G1', 'S', 20, '1,2'), ('wc_c', 'X2', 'W', 70, '1,2'), ('wc_d', 'C1', 'E', 90, '1,2'), ('wc_e', 'G6', 'N', 470, '1,2'),
           ('wc_f', 'T1', 'W', 100, '1,3')]


def rect_cells(r): return {(i, j) for i in range(r[0], r[2]) for j in range(r[1], r[3])}
def horizontal(g): return g[2] - g[0] >= g[3] - g[1]


def claim(l, name, kind, cells, **kw):
    """The cells that are free and in the building as rooms of one kind, named name, name_2 and so on; the names."""
    cells = {c for c in cells if c in l.mask and c not in l.cell or kw.get('outdoors') and c not in l.cell}
    out = []
    for k, r in enumerate(sorted(merge_strips(decompose(cells)))):
        out.append(l.room(name if k == 0 else f'{name}_{k + 1}', kind, *r, **kw))
    return out


def side_rect(g, side, a, length, depth):
    """A rectangle beside gallery g: side N, S, W or E; `a` is where along it (a coordinate, not an offset)."""
    x0, y0, x1, y1 = g
    return {'N': (a, y0 - depth, a + length, y0), 'S': (a, y1, a + length, y1 + depth), 'W': (x0 - depth, a, x0, a + length), 'E': (x1, a, x1 + depth, a + length)}[side]


def sub(c, r): return c - rect_cells(r)


def level_masks(cells):
    in_box = lambda b: {c for c in cells if b[0] <= c[0] < b[2] and b[1] <= c[1] < b[3]}
    return dict(B1=in_box((10, 22, 276, 158)), L1=cells, L2=cells, L3=in_box((60, 72, 100, 156)), L4=in_box((60, 88, 100, 156)))


def make_levels():
    cells, courts = footprint()
    m = level_masks(cells)
    L = collections.OrderedDict()
    for name, floor, h, mk in (('B1', -4.2, 4.2, 'B1'), ('1', 0.0, 5.0, 'L1'), ('2', 5.0, 5.0, 'L2'), ('3', 10.0, 3.8, 'L3'), ('4', 13.8, 3.8, 'L4')):
        L[name] = Level(name, floor, h, m[mk])
    for name, l in L.items(): plan_level(l, courts)
    return list(L.values())


def plan_level(l, courts):
    top = l.name in ('2',)
    rng = random.Random(1981 + len(l.name) * 7 + (ord(l.name[-1])))
    lv = l.name
    # courtyards: open to the sky, level 1 only
    if lv == '1': claim(l, 'court', 'terrace', courts, outdoors=True)
    if lv in ('1', '2'):
        for n, r in ATRIA.items():
            if lv == '1': claim(l, n, 'atrium', rect_cells(r))
            else: atrium_upper(l, n, r)
        r = FOOD
        if lv == '1': claim(l, 'food_court', 'foodcourt', rect_cells(r))
        else: atrium_upper(l, 'food_court', r, ring_kind='gallery')
    for n, g, side, a, lvls in CORES:
        if lv in lvls.split(','): core(l, n, GALLERIES[g], side, a, lv)
    for n, g, side, a, lvls in TOILETS:
        if lv in lvls.split(','): toilets(l, n, GALLERIES[g], side, a)
    for n, kind, r, lvls, label in ANCHORS:
        if lv in lvls: claim(l, n, kind, rect_cells(r), label=label)
    if lv in ('1', '2'):
        for n, g, a, length in ESCALATORS: escalator(l, n, GALLERIES[g], a, length)
    if lv == 'B1': return plan_garage(l)
    if lv in ('1', '2'):
        for k in range(3):
            if lv == '1': claim(l, f'dock{k + 1}', 'dock', rect_cells((62 + 8 * k, 22, 70 + 8 * k, 34)))
        claim(l, 'service', 'service', rect_cells((60, 34, 90, 40)) if lv == '1' else rect_cells((62, 22, 90, 40)))
        if lv == '1': claim(l, 'yard', 'street', {(i, j) for i in range(60, 90) for j in range(8, 22)}, outdoors=True)
    if lv == '2': cinema(l)
    gal = [n for n in sorted(GALLERIES)]
    entr = {}
    if lv == '1':
        for n, g, end, letter in ENTRANCES: entr[n] = entrance(l, n, GALLERIES[g], end, letter)
    for n in gal:
        if lv in ('3', '4') and n not in ('G4', 'T1'): continue
        claim(l, n, 'gallery', rect_cells(GALLERIES[n]))
    for n in gal:
        if lv in ('3', '4') and n not in ('G4', 'T1'): continue
        fill_gallery(l, n, GALLERIES[n], rng)
    if lv == '1': fill_food(l, rng)
    leftovers(l)


def cinema(l):
    claim(l, 'cinema_foyer', 'cinema_foyer', rect_cells((450, 182, 522, 194)), label='Cine Estrela do Mar (foyer)')
    for k in range(6): claim(l, f'screen{k + 1}', 'cinema', rect_cells((450 + 12 * k, 194, 462 + 12 * k, 216)), label=f'Sala {k + 1}')


def atrium_upper(l, name, r, ring_kind='gallery'):
    """On the upper level: a void inside, a walk five metres wide round it."""
    inner = (r[0] + 5, r[1] + 5, r[2] - 5, r[3] - 5)
    claim(l, name + '_skylight', 'skylight', rect_cells(inner))
    claim(l, name + '_ring', ring_kind, rect_cells(r) - rect_cells(inner))


def core(l, name, g, side, a, lv):
    """Stairs and two lifts on the gallery's side, one stack on every level it serves: stairs 6 x 8 m, lifts 3 x 3 m against the gallery."""
    x0, y0, x1, y1 = side_rect(g, side, a, 12 if horizontal(g) else 14, 8)
    if horizontal(g):
        ly = (y1 - 3, y1) if side == 'N' else (y0, y0 + 3)
        parts = [('stairs', (x0, y0, x0 + 6, y1)), ('lift1', (x0 + 6, ly[0], x0 + 9, ly[1])), ('lift2', (x0 + 9, ly[0], x0 + 12, ly[1]))]
    else:
        lx = (x1 - 3, x1) if side == 'W' else (x0, x0 + 3)
        sx = (x1 - 6, x1) if side == 'W' else (x0, x0 + 6)
        parts = [('stairs', (sx[0], y0, sx[1], y0 + 8)), ('lift1', (lx[0], y0 + 8, lx[1], y0 + 11)), ('lift2', (lx[0], y0 + 11, lx[1], y0 + 14))]
    for n, pr in parts: claim(l, f'{name}_{n}', 'stairs' if n == 'stairs' else 'lift', rect_cells(pr))


def toilets(l, name, g, side, a):
    r = side_rect(g, side, a, 16, 8) if horizontal(g) else side_rect(g, side, a, 16, 8)
    x0, y0, x1, y1 = r
    if horizontal(g): parts = [('m', (x0, y0, x0 + 8, y1)), ('f', (x0 + 8, y0, x1, y1))]
    else: parts = [('m', (x0, y0, x1, y0 + 8)), ('f', (x0, y0 + 8, x1, y1))]
    for n, pr in parts: claim(l, f'{name}_{n}', 'toilet', rect_cells(pr))


def escalator(l, name, g, a, length):
    """A pair of escalators in the middle of a gallery: the pair's room four metres wide, a walk of three metres each side."""
    x0, y0, x1, y1 = g
    if horizontal(g):
        mid = (y0 + y1) // 2
        claim(l, name, 'escalator', rect_cells((a, mid - 2, a + length, mid + 2)))
        claim(l, name + '_walk_n', 'gallery', rect_cells((a, y0, a + length, mid - 2)))
        claim(l, name + '_walk_s', 'gallery', rect_cells((a, mid + 2, a + length, y1)))
    else:
        mid = (x0 + x1) // 2
        claim(l, name, 'escalator', rect_cells((mid - 2, a, mid + 2, a + length)))
        claim(l, name + '_walk_w', 'gallery', rect_cells((x0, a, mid - 2, a + length)))
        claim(l, name + '_walk_e', 'gallery', rect_cells((mid + 2, a, x1, a + length)))


def entrance(l, name, g, end, letter):
    """The last twelve metres of a gallery are an entrance hall; the street room is what lies outside it."""
    x0, y0, x1, y1 = g
    ext = {'W': (x0 - 24, y0, x1, y1), 'E': (x0, y0, x1 + 24, y1), 'N': (x0, y0 - 24, x1, y1), 'S': (x0, y0, x1, y1 + 24)}[end]
    cs = {c for c in rect_cells(ext) if c in l.mask and c not in l.cell}
    if end == 'W': edge = min(c[0] for c in cs); hall = {c for c in cs if c[0] < edge + 12}; out = (edge - 14, y0 - 3, edge, y1 + 3)
    elif end == 'E': edge = max(c[0] for c in cs) + 1; hall = {c for c in cs if c[0] >= edge - 12}; out = (edge, y0 - 3, edge + 14, y1 + 3)
    elif end == 'N': edge = min(c[1] for c in cs); hall = {c for c in cs if c[1] < edge + 12}; out = (x0 - 3, edge - 14, x1 + 3, edge)
    else: edge = max(c[1] for c in cs) + 1; hall = {c for c in cs if c[1] >= edge - 12}; out = (x0 - 3, edge, x1 + 3, edge + 14)
    claim(l, name, 'entrance', hall, label=f'Portaria {letter}')
    outside = {c for c in rect_cells(out) if c not in l.mask and c not in l.cell}
    claim(l, 'out_' + name[9:], 'street', outside, outdoors=True)
    return name


WIDTHS = [6, 7, 8, 8, 9, 9, 10, 10, 11, 12, 14, 16]
DEPTHS = [12, 14, 14, 16, 18]


def fill_gallery(l, gname, g, rng):
    x0, y0, x1, y1 = g
    horiz = horizontal(g)
    fit = (x0 + x1) / 2 < FIT_X
    for side in ('N', 'S') if horiz else ('W', 'E'):
        lo, hi = (x0, x1) if horiz else (y0, y1)
        pos = lo
        while pos < hi:
            def free_front(p):
                c = {'N': (p, y0 - 1), 'S': (p, y1), 'W': (x0 - 1, p), 'E': (x1, p)}[side]
                return c in l.mask and c not in l.cell
            def run_depth(p):
                n = 0
                while True:
                    c = {'N': (p, y0 - 1 - n), 'S': (p, y1 + n), 'W': (x0 - 1 - n, p), 'E': (x1 + n, p)}[side]
                    if c in l.mask and c not in l.cell: n += 1
                    else: return n
            if not free_front(pos): pos += 1; continue
            run = 0
            while pos + run < hi and free_front(pos + run): run += 1
            minw = 6 if fit else 12
            if run < minw: pos += run; continue
            w = rng.choice(WIDTHS) if fit else rng.choice([14, 16, 18, 20, 24, 28])
            if run - w < minw: w = run
            w = min(w, run)
            while w >= minw:
                d = min(run_depth(p) for p in range(pos, pos + w))
                if d >= 6: break
                w -= 1
            else: pos += 1; continue
            tgt = rng.choice(DEPTHS) if fit else rng.choice([16, 20, 24, 28])
            depth = d if d - tgt < 7 else tgt
            r = {'N': (pos, y0 - depth, pos + w, y0), 'S': (pos, y1, pos + w, y1 + depth), 'W': (x0 - depth, pos, x0, pos + w), 'E': (x1, pos, x1 + depth, pos + w)}[side]
            n = len(l.shops) + 1
            name = f's{n:03d}'
            face = {'N': 'S', 'S': 'N', 'W': 'E', 'E': 'W'}[side]
            l.room(name, 'clinic' if l.name in '34' else 'shop' if fit else 'unit', *r)
            l.shops.append((f'{l.name}.{name}', face, fit))
            pos += w


def fill_food(l, rng):
    """Stalls round the food court: its south and east sides."""
    x0, y0, x1, y1 = FOOD
    for side, rng_ in (('S', (x0, x1)), ('E', (y0, y1))):
        pos = rng_[0]
        while pos < rng_[1]:
            w = 7
            if rng_[1] - pos < 12: w = rng_[1] - pos
            r = (pos, y1, pos + w, y1 + 14) if side == 'S' else (x1, pos, x1 + 11, pos + w)
            cells = rect_cells(r)
            if not all(c in l.mask and c not in l.cell for c in cells): pos += 1; continue
            n = len(l.shops) + 1
            name = f's{n:03d}'
            l.room(name, 'food', *r)
            l.shops.append((f'{l.name}.{name}', 'N' if side == 'S' else 'W', True))
            pos += w


def leftovers(l):
    """Whatever is not a room yet: stores where a rectangle is big enough to walk into, risers where it is not."""
    free = {c for c in l.mask if c not in l.cell}
    for k, r in enumerate(sorted(merge_strips(decompose(free)))):
        small = min(r[2] - r[0], r[3] - r[1]) < 3
        l.room(f'back{k + 1}', 'shaft' if small else 'store', *r)


def plan_garage(l):
    free = {c for c in l.mask if c not in l.cell}
    for k, r in enumerate(sorted(merge_strips(decompose(free)))): l.room(f'bay{k + 1}', 'garage' if min(r[2] - r[0], r[3] - r[1]) >= 3 else 'shaft', *r)


# ---- walls, doors, windows, links --------------------------------------------------------------------------------------------

SHOPKINDS = {'shop', 'anchor', 'food', 'supermarket', 'hotzone', 'cinema_foyer', 'clinic'}


def base(n): return re.sub(r'_\d+$', '', n) if n else n


def join(l):
    """Walls along every edge between two rooms that aren't open to each other, with doors where a room wants one, shop windows, links."""
    kind = lambda n: l.rooms[n][0] if n else 'outside'
    spans = collections.defaultdict(list)     # (axis, position, low-side room, high-side room) -> [a, b] runs
    def add(ax, q, s, t, a):
        runs = spans[ax, q, s, t]
        if runs and runs[-1][1] == a: runs[-1][1] = a + 1
        else: runs.append([a, a + 1])
    seen = set()
    for (i, j), n in sorted(l.cell.items()):
        east, south = l.cell.get((i + 1, j)), l.cell.get((i, j + 1))
        if east != n: add('x', i + 1, n, east, j)
        if south != n: add('y', j + 1, n, south, i)
        if (i - 1, j) not in l.cell: add('x', i, None, n, j)
        if (i, j - 1) not in l.cell: add('y', j, None, n, i)
    # The unit runs above are added in sorted order; for a run to grow the cells must come in order along the line, which they do per row
    # only for 'y' edges. Rebuild 'x' runs by sorting.
    for key, runs in list(spans.items()):
        runs.sort()
        merged = []
        for a, b in runs:
            if merged and merged[-1][1] == a: merged[-1][1] = b
            else: merged.append([a, b])
        spans[key] = merged
    doors, windows, walls, links, made = [], [], [], [], collections.defaultdict(list)
    best = {}
    for (ax, q, s, t), runs in spans.items():
        for a, b in runs:
            for me, other in ((s, t), (t, s)):
                if not me or not other: continue
                k = kind(me)
                if k in OPEN or k in OUTSIDE or k in ('shaft', 'skylight'): continue
                if me in l.own: ok = other == l.own[me]
                else: ok = kind(other) in DOORABLE or (k in BACKS and kind(other) in BACKS | FRONTS)
                if not ok or b - a < 1.7 or base(me) == base(other): continue
                score = (b - a) + (100 if kind(other) in OPEN and kind(other) != 'escalator' else 0) - (50 if kind(other) == 'service' else 0)
                if me not in best or score > best[me][0]: best[me] = (score, ax, q, a, b, me, other)
    # Every room must be reachable from the open rooms of its storey: a room with no way through gets a door to a neighbour that has one.
    def reached():
        near = collections.defaultdict(set)
        for me, other, *_ in [(v[5], v[6]) for v in best.values()] + [(d[0], d[1]) for d in extra_doors]: near[me].add(other); near[other].add(me)
        for (ax_, q_, s_, t_) in spans:
            if s_ and t_ and base(s_) == base(t_): near[s_].add(t_); near[t_].add(s_)
        seed = [n for n in l.rooms if kind(n) in OPEN or kind(n) in OUTSIDE or kind(n) in ('stairs', 'lift', 'escalator', 'shaft', 'skylight')]
        got = set(seed); todo = list(seed)
        while todo:
            for m in near[todo.pop()] - got: got.add(m); todo.append(m)
        return got
    extra_doors = []
    for _ in range(40):
        got = reached()
        add_ = {}
        for (ax, q, s, t), runs in spans.items():
            for a, b in runs:
                if not s or not t or b - a < 1.7: continue
                for me, other in ((s, t), (t, s)):
                    if me in got or other not in got: continue
                    if kind(me) in OPEN or kind(me) in OUTSIDE or kind(other) in ('shaft', 'skylight'): continue
                    if me not in add_ or b - a > add_[me][4] - add_[me][3]: add_[me] = (None, ax, q, a, b, me, other)
        if not add_: break
        for me, v in add_.items():
            best[('fix', me)] = (0,) + v[1:]
    extra = []
    for (ax, q, s, t), runs in spans.items():
        for a, b in runs:
            if not s or not t: continue
            ks, kt = kind(s), kind(t)
            if (ks in OUTSIDE) != (kt in OUTSIDE) and ({ks, kt} & (OPEN | {'dock'})): extra.append((ax, q, a, b, s, t))
    for _, ax, q, a, b, me, other in best.values():
        km = kind(me)
        w = min(WIDE.get(km, 1.2), b - a - .6)
        assert w > .7, ('no space for a door', me, a, b)
        centres = [(a + b) / 2]
        if km in ('anchor', 'supermarket', 'hotzone') and b - a > 14: centres = [a + (b - a) * f for f in (.28, .72)]
        if km == 'cinema_foyer' and b - a > 10: centres = [a + (b - a) * f for f in (.3, .7)]
        for c in centres:
            made[ax, q].append((c - w / 2, c + w / 2, me)); doors.append((me, other, ax, q, c - w / 2, w))
    for ax, q, a, b, s, t in extra:
        w = 3.0 if b - a > 6 else 1.8
        cs = [a + (b - a) * f for f in (.3, .7)] if b - a > 14 else [(a + b) / 2]
        if b - a > 40: cs = [a + (b - a) * f for f in (.2, .4, .6, .8)]
        for c in cs:
            made[ax, q].append((c - w / 2, c + w / 2, s)); doors.append((s, t, ax, q, c - w / 2, w))
    for (ax, q, s, t), runs in spans.items():
        ks, kt = kind(s), kind(t)
        for a, b in runs:
            if ks in OPEN and kt in OPEN or base(s) == base(t) and s != t: links.append((s, t, ax, q, (a + b) / 2)); continue
            if {ks, kt} <= OUTSIDE | {'outside'}:
                if {ks, kt} == {'terrace', 'outside'}: walls.append((ax, q, a, b, 1.1, .2, ''))
                continue
            outer = ks in OUTSIDE | {'outside'} or kt in OUTSIDE | {'outside'}
            balustrade = 'skylight' in (ks, kt) and not outer
            if 'skylight' in (ks, kt) and not (ks in OPEN or kt in OPEN): outer = False
            cut = sorted((g0, g1) for g0, g1, _ in made[ax, q] if g0 > a - EPS and g1 < b + EPS)
            u = a
            for g0, g1 in cut + [(b, b)]:
                if g0 > u + EPS:
                    if balustrade: walls.append((ax, q, u, g0, 1.1, .08, 'glass'))
                    else: walls.append((ax, q, u, g0, l.h - .3, .3 if outer else .14, shell_look(l, ks, kt) if outer else ''))
                    ins = ks if kt in OUTSIDE | {'outside'} else kt
                    other = kt if ins == ks else ks
                    if not balustrade: windows += glaze(l, ax, q, u, g0, ks, kt, outer, ins)
                u = g1
    return walls, doors, windows, links


def shell_look(l, ks, kt):
    k = ks if kt in OUTSIDE | {'outside'} else kt
    if k in ('entrance', 'foodcourt'): return 'stone'
    return 'tile'


def glaze(l, ax, q, a, b, ks, kt, outer, ins):
    """Windows along the wall stretch from a to b: a shop's front onto a gallery, the glass of a hall onto a courtyard or the street."""
    out = []
    other = kt if ins == ks else ks
    glass_hall = outer and ins in OPEN and ins != 'garage'
    front = (not outer) and ins in SHOPKINDS and other in OPEN and ins != 'cinema_foyer'
    front = front or ((not outer) and other in SHOPKINDS and ins in OPEN)
    if not (glass_hall or front): return out
    margin = .35
    lo, hi = a + margin, b - margin
    if hi - lo < 1.2: return out
    step = 3.6 if front else 3.0
    n = max(1, int((hi - lo) // step))
    each = (hi - lo) / n
    for i in range(n):
        c = lo + each * (i + .5)
        out.append((ax, q, c, min(each - .3, 3.4), .45 if front else .3, 1.95 if front else l.h - 1.1))
    return out


def trim_windows(windows, doors):
    """Windows that would cut into a door's opening, or each other, are dropped or shortened."""
    out = []
    gaps = collections.defaultdict(list)
    for me, other, ax, q, a, w in doors: gaps[ax, q].append((a - .25, a + w + .25))
    for ax, q, c, w, sill, h in windows:
        lo, hi = c - w / 2, c + w / 2
        hit = [g for g in gaps[ax, q] if g[0] < hi and g[1] > lo]
        if not hit: out.append((ax, q, c, w, sill, h)); continue
        # keep the larger side
        pieces = []
        cur = lo
        for g in sorted(hit):
            if g[0] - cur > 1.0: pieces.append((cur, g[0]))
            cur = max(cur, g[1])
        if hi - cur > 1.0: pieces.append((cur, hi))
        for p0, p1 in pieces: out.append((ax, q, (p0 + p1) / 2, p1 - p0, sill, h))
    return out


# ---- shops and what is in them -------------------------------------------------------------------------------------------------

# What each thing takes of the floor, along its own x and across: a table for `settle`, which keeps doorways clear. mall.blood draws them.
SIZE = dict(shop_counter=(.7, 2.2), shop_shelf=(.5, 1.5), clothes_rack=(.8, 1.6), mannequin=(.55, .55), display_table=(1.0, 1.6), display_case=(.7, 1.8), wall_unit=(.45, 2.4),
            bookcase=(.45, 1.8), toy_bin=(.8, 1.2), shoe_bench=(.5, 1.4), fitting_room=(1.3, 1.3), phone_table=(.8, 1.4), salon_chair=(.9, .9), mirror_station=(.5, 1.5),
            salon_basin=(.9, .9), nail_table=(.7, 1.3), tattoo_bed=(.9, 2.0), teller_desk=(.9, 2.4), atm=(.6, .9), bakery_case=(.9, 2.4), cafe_table=(.9, .9), juice_counter=(.8, 2.6),
            cage_stack=(.6, 1.6), aquarium=(.5, 1.5), display_bed=(2.1, 1.7), gondola=(.8, 3.0), freezer=(.9, 2.4), checkout=(1.2, 2.2), produce_stand=(1.0, 2.0), kiosk=(2.0, 2.0),
            info_desk=(1.0, 3.0), fountain=(4.0, 4.0), trash_bin=(.5, .5), directory=(.25, 1.2), food_table=(1.9, 1.9), food_counter=(.9, 3.2), cinema_row=(1.0, 8.0), cinema_screen=(.3, 9.0),
            arcade=(.9, .9), ticket_desk=(.8, 2.4), fascia=(.12, 3.2), truck=(8.0, 2.6), tv_wall=(.35, 3.0), reading_chair=(.8, .8), shop_sofa=(.9, 2.0),
            bench=(.5, 1.8), chair=(.5, .5), desk=(.75, 1.5), couch=(.7, 1.9), sink=(.5, .6), shelf=(.4, 1.5), seat=(.7, .7), planter=(.6, .6), palm=(.8, .8),
            toilet=(.7, .45), stall=(1.3, 1.3), basins=(.55, 1.2), car=(4.6, 1.9), car_red=(4.6, 1.9), car_blue=(4.6, 1.9), column=(.5, .5), bar_stool=(.4, .4), cabinet=(.5, 1.0), sofa=(.85, 2.0), lounge_chair=(.85, .85),
            wardrobe=(.6, 1.4), coffee_table=(.58, 1.08), fridge=(.8, .8), weight_bench=(1.3, 1.8), pallet_rack=(.8, 2.4), plant=(.5, .5), pillar=(.5, .5), mirror_column=(.6, .6))


class Frame:
    """A shop's own axes: u along its front, v inwards from it. `face` is the side of the room that the front is on."""
    def __init__(s, r, face):
        x0, y0, x1, y1 = r
        s.face = face
        if face == 'N': s.o, s.uv, s.vv, s.W, s.D = (x0, y0), (1, 0), (0, 1), x1 - x0, y1 - y0
        elif face == 'S': s.o, s.uv, s.vv, s.W, s.D = (x1, y1), (-1, 0), (0, -1), x1 - x0, y1 - y0
        elif face == 'W': s.o, s.uv, s.vv, s.W, s.D = (x0, y1), (0, -1), (1, 0), y1 - y0, x1 - x0
        else: s.o, s.uv, s.vv, s.W, s.D = (x1, y0), (0, 1), (-1, 0), y1 - y0, x1 - x0
        s.out = []

    def pt(s, u, v): return s.o[0] + s.uv[0] * u + s.vv[0] * v, s.o[1] + s.uv[1] * u + s.vv[1] * v

    def head(s, d):
        du, dv = {'in': (0, 1), 'out': (0, -1), 'left': (-1, 0), 'right': (1, 0)}[d]
        return math.degrees(math.atan2(s.uv[1] * du + s.vv[1] * dv, s.uv[0] * du + s.vv[0] * dv))

    def put(s, kind, u, v, d='in'): s.out.append((kind, *s.pt(u, v), s.head(d)))

    def size(s, kind, d):
        a, b = SIZE[kind]
        return (b, a) if d in ('in', 'out') else (a, b)   # along u, along v

    def back(s, kind, u0=.5, u1=None, gap=.05, d='out'):
        """A run of things against the back wall."""
        a, b = SIZE[kind]
        u1 = s.W - .5 if u1 is None else u1
        u = u0 + b / 2
        while u + b / 2 <= u1 + 1e-6: s.put(kind, u, s.D - a / 2 - .16, d); u += b + gap

    def wall(s, kind, side, v0=2.4, v1=None, gap=.05):
        """A run along the left or right wall, facing across the shop."""
        a, b = SIZE[kind]
        v1 = s.D - .5 if v1 is None else v1
        v = v0 + b / 2
        while v + b / 2 <= v1 + 1e-6:
            s.put(kind, a / 2 + .16 if side == 'left' else s.W - a / 2 - .16, v, 'right' if side == 'left' else 'left'); v += b + gap

    def rows(s, kind, vs, u0=.8, u1=None, gap=.5, d='in', lane=1.0, centre=True):
        """Rows across the shop at depths vs, with the middle kept clear so there's a way in."""
        a, b = SIZE[kind]
        u1 = s.W - .8 if u1 is None else u1
        for v in vs:
            u = u0 + (b if d in ('in', 'out') else a) / 2
            step = (b if d in ('in', 'out') else a)
            while u + step / 2 <= u1 + 1e-6:
                if not (centre and abs(u - s.W / 2) < lane + step / 2): s.put(kind, u, v, d)
                u += step + gap

    def grid(s, kind, v0, v1, u0, u1, du, dv, d='in'):
        v = v0
        while v <= v1 + 1e-6:
            u = u0
            while u <= u1 + 1e-6: s.put(kind, u, v, d); u += du
            v += dv


def r_clothes(f, kind='w'):
    f.back('wall_unit', .6, d='out'); f.wall('clothes_rack', 'left', 3.2); f.wall('clothes_rack', 'right', 3.2)
    f.rows('display_table', [f.D * .45], u0=2.2, u1=f.W - 2.2, d='out'); f.rows('clothes_rack', [f.D * .7], u0=2.2, u1=f.W - 2.2, d='in')
    f.put('mannequin', 1.0, 1.2, 'out'); f.put('mannequin', f.W - 1.0, 1.2, 'out'); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
    f.put('fitting_room', 1.0, f.D - .8, 'right'); f.put('fitting_room', 2.4, f.D - .8, 'right')
def r_menswear(f): r_clothes(f, 'm')
def r_kids(f): r_clothes(f, 'k'); f.put('toy_bin', f.W / 2 - 2.5, f.D * .35, 'in')
def r_lingerie(f):
    f.back('wall_unit', .6, d='out'); f.rows('display_table', [f.D * .5], u0=1.5, u1=f.W - 1.5, d='out'); f.put('mannequin', 1.0, 1.2, 'out'); f.put('mannequin', f.W - 1.0, 1.2, 'out')
    f.put('shop_counter', f.W - 1.5, f.D - 1.3, 'out'); f.put('fitting_room', 1.0, f.D - .8, 'right')
def r_shoes(f):
    f.back('wall_unit', .6, d='out'); f.wall('wall_unit', 'left', 2.6); f.wall('wall_unit', 'right', 2.6)
    f.rows('shoe_bench', [f.D * .5], u0=2.0, u1=f.W - 2.0, d='in'); f.put('shop_counter', f.W - 1.5, f.D - 1.3, 'out')
def r_bags(f):
    f.back('wall_unit', .6, d='out'); f.rows('display_case', [f.D * .45], u0=1.5, u1=f.W - 1.5, d='out'); f.put('shop_counter', f.W - 1.5, f.D - 1.3, 'out'); f.put('mannequin', 1.0, 1.2, 'out')
def r_sports(f):
    f.back('wall_unit', .6, d='out'); f.wall('clothes_rack', 'left', 2.8); f.rows('display_table', [f.D * .5], u0=2.0, u1=f.W - 2.0, d='out')
    f.rows('shoe_bench', [f.D * .75], u0=2.0, u1=f.W - 2.0, d='in'); f.put('shop_counter', 1.6, f.D - 1.3, 'out'); f.put('mannequin', f.W - 1.0, 1.2, 'out')
def r_jewellery(f):
    f.back('display_case', .6, d='out'); f.rows('display_case', [f.D * .45], u0=1.2, u1=f.W - 1.2, d='in'); f.put('shop_counter', f.W / 2, f.D - 1.2, 'out')
def r_watches(f): r_jewellery(f)
def r_optician(f):
    f.back('wall_unit', .6, d='out'); f.wall('wall_unit', 'left', 2.6); f.rows('display_case', [f.D * .4], u0=1.5, u1=f.W - 1.5, d='out')
    f.put('desk', f.W - 1.2, f.D - 1.8, 'left'); f.put('chair', f.W - 2.2, f.D - 1.8, 'right'); f.put('shop_counter', 1.8, f.D - 1.3, 'out')
def r_phones(f):
    f.back('wall_unit', .6, d='out'); f.rows('phone_table', [f.D * .45], u0=1.2, u1=f.W - 1.2, d='out'); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
def r_electronics(f):
    f.back('tv_wall', .6, d='out'); f.wall('wall_unit', 'left', 2.6); f.rows('phone_table', [f.D * .35, f.D * .6], u0=1.2, u1=f.W - 1.2, d='out'); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
def r_books(f):
    f.back('bookcase', .6, d='out'); f.wall('bookcase', 'left', 2.6); f.wall('bookcase', 'right', 2.6)
    f.rows('bookcase', [f.D * .4, f.D * .65], u0=2.4, u1=f.W - 2.4, d='in', gap=1.6); f.put('reading_chair', 1.6, f.D - 1.4, 'right'); f.put('shop_counter', f.W - 1.6, 1.4, 'in')
def r_toys(f):
    f.back('wall_unit', .6, d='out'); f.rows('toy_bin', [f.D * .35, f.D * .6], u0=1.0, u1=f.W - 1.0, d='in', gap=1.0); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
def r_stationery(f):
    f.back('shop_shelf', .6, d='out'); f.rows('display_table', [f.D * .5], u0=1.5, u1=f.W - 1.5, d='out'); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
def r_perfume(f):
    f.back('wall_unit', .6, d='out'); f.rows('display_case', [f.D * .4], u0=1.5, u1=f.W - 1.5, d='out'); f.put('shop_counter', f.W / 2, f.D - 1.2, 'out')
def r_pharmacy(f):
    f.back('shop_shelf', .6, d='out'); f.rows('shop_shelf', [f.D * .35, f.D * .6], u0=1.4, u1=f.W - 1.4, d='in', gap=1.5); f.put('shop_counter', f.W - 1.6, f.D - 3.0, 'left'); f.put('fridge', 1.0, f.D - 1.0, 'right')
def r_nail(f):
    f.rows('nail_table', [f.D * .35, f.D * .6], u0=1.0, u1=f.W - 1.0, d='in', gap=1.6)
    for v in (f.D * .35, f.D * .6):
        for u in (1.6, f.W - 1.6): f.put('chair', u, v + .9, 'out')
    f.back('wall_unit', .6, d='out'); f.put('shop_counter', f.W - 1.4, 1.3, 'in')
def r_hair(f):
    f.back('mirror_station', .6, d='out')
    for u in range(1, int(f.W - 1), 2): f.put('salon_chair', u + .5, f.D - 1.9, 'out')
    f.put('salon_basin', 1.0, f.D * .5, 'right'); f.put('salon_basin', 2.2, f.D * .5, 'right'); f.put('shop_counter', f.W - 1.4, 1.5, 'in'); f.put('seat', 1.0, 1.0, 'in')
def r_bank(f):
    f.back('teller_desk', 1.0, d='out', gap=1.2); f.put('atm', f.W - .5, 1.0, 'left'); f.put('atm', f.W - .5, 2.2, 'left')
    f.rows('seat', [f.D * .5], u0=1.5, u1=f.W - 1.5, d='out', gap=.6); f.put('desk', 1.0, f.D * .72, 'right'); f.put('chair', 2.0, f.D * .72, 'left')
def r_bakery(f):
    f.back('wall_unit', .6, d='out'); f.put('bakery_case', f.W / 2, f.D - 2.2, 'out'); f.put('shop_counter', f.W / 2 + 3, f.D - 2.2, 'out'); f.rows('cafe_table', [f.D * .35], u0=1.0, u1=f.W - 1.0, d='in', gap=1.0)
def r_cafe(f):
    f.back('juice_counter', .8, d='out', gap=0); f.rows('cafe_table', [f.D * .4, f.D * .62], u0=1.0, u1=f.W - 1.0, d='in', gap=1.0)
    for v in (f.D * .4, f.D * .62):
        for u in range(2, int(f.W - 1), 3): f.put('chair', u + .5, v + .7, 'out')
def r_juice(f): f.back('juice_counter', .8, d='out'); f.put('bar_stool', 1.5, f.D - 2.2, 'out'); f.put('bar_stool', 2.5, f.D - 2.2, 'out'); f.put('bar_stool', 3.5, f.D - 2.2, 'out'); f.put('fridge', f.W - .6, f.D - .6, 'left')
def r_icecream(f): f.back('display_case', .8, d='out'); f.put('shop_counter', f.W / 2, f.D - 2.2, 'out'); f.put('fridge', f.W - .6, f.D - .6, 'left'); f.put('cafe_table', 1.2, f.D * .4, 'in')
def r_chocolate(f): f.back('wall_unit', .6, d='out'); f.rows('display_case', [f.D * .5], u0=1.4, u1=f.W - 1.4, d='out'); f.put('shop_counter', f.W / 2, f.D - 1.3, 'out')
def r_tattoo(f):
    f.back('wall_unit', .6, d='out'); f.put('tattoo_bed', 2.2, f.D * .6, 'in'); f.put('tattoo_bed', f.W - 2.2, f.D * .6, 'in'); f.put('shop_counter', f.W / 2, 1.8, 'in'); f.put('seat', 1.0, 1.0, 'in'); f.put('seat', 1.8, 1.0, 'in')
def r_pets(f):
    f.back('cage_stack', .6, d='out'); f.wall('aquarium', 'left', 2.6); f.rows('shop_shelf', [f.D * .45], u0=2.0, u1=f.W - 2.0, d='in', gap=1.4); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')
def r_furniture(f):
    f.back('wardrobe', .6, d='out'); f.put('display_bed', 2.5, f.D * .45, 'in'); f.put('sofa', f.W - 2.5, f.D * .35, 'in'); f.put('coffee_table', f.W - 2.5, f.D * .35 + 1.6, 'in'); f.put('lounge_chair', f.W - 5.0, f.D * .4, 'in'); f.put('shop_counter', 1.8, 1.4, 'in')
def r_homeware(f):
    f.back('shop_shelf', .6, d='out'); f.wall('shop_shelf', 'left', 2.6); f.rows('display_table', [f.D * .45, f.D * .7], u0=1.5, u1=f.W - 1.5, d='out'); f.put('shop_counter', f.W - 1.6, 1.4, 'in')
def r_travel(f):
    for i, u in enumerate((1.6, f.W / 2, f.W - 1.6)): f.put('desk', u, f.D - 1.0, 'out'); f.put('chair', u, f.D - 2.0, 'in')
    f.put('seat', 1.0, 1.2, 'in'); f.put('seat', 1.8, 1.2, 'in'); f.put('plant', f.W - .6, 1.0, 'in')
def r_keys(f): f.back('shop_shelf', .6, d='out'); f.put('shop_counter', f.W / 2, f.D - 2.0, 'out')
def r_photo(f): f.put('desk', f.W / 2, f.D - 1.0, 'out'); f.put('shop_counter', 1.8, 1.4, 'in'); f.put('chair', f.W / 2, f.D - 2.0, 'in'); f.back('shop_shelf', .6, d='out')
def r_gifts(f): f.back('shop_shelf', .6, d='out'); f.wall('shop_shelf', 'left', 2.6); f.rows('display_table', [f.D * .5], u0=1.5, u1=f.W - 1.5, d='out'); f.put('shop_counter', f.W - 1.6, f.D - 1.3, 'out')


# kind, how many, name, floor area (m2) that suits it, recipe, name pool
KINDS = [
    ('clothes_w', 14, 70, 260, r_clothes), ('clothes_m', 8, 70, 220, r_menswear), ('kids', 6, 70, 180, r_kids), ('lingerie', 5, 40, 120, r_lingerie),
    ('shoes', 9, 70, 200, r_shoes), ('bags', 4, 50, 130, r_bags), ('sports', 5, 100, 300, r_sports), ('jewellery', 7, 40, 120, r_jewellery), ('watches', 3, 40, 100, r_watches),
    ('optician', 5, 50, 120, r_optician), ('phones', 7, 40, 110, r_phones), ('electronics', 4, 100, 250, r_electronics), ('books', 4, 120, 300, r_books), ('toys', 5, 100, 260, r_toys),
    ('stationery', 3, 60, 150, r_stationery), ('perfume', 5, 50, 130, r_perfume), ('pharmacy', 3, 80, 220, r_pharmacy), ('nail', 4, 50, 120, r_nail), ('hair', 4, 70, 200, r_hair),
    ('bank', 3, 100, 300, r_bank), ('bakery', 4, 60, 160, r_bakery), ('cafe', 6, 80, 250, r_cafe), ('juice', 4, 40, 90, r_juice), ('icecream', 3, 40, 90, r_icecream),
    ('chocolate', 3, 40, 90, r_chocolate), ('tattoo', 2, 60, 130, r_tattoo), ('pets', 3, 80, 220, r_pets), ('furniture', 3, 150, 300, r_furniture), ('homeware', 4, 100, 260, r_homeware),
    ('travel', 3, 50, 120, r_travel), ('keys', 2, 30, 90, r_keys), ('photo', 2, 50, 100, r_photo), ('gifts', 4, 60, 150, r_gifts),
]


def r_cinema(f): pass


NAMES = {
    'clothes_w': ['Moda Dona Rita', 'Boutique Chique no Último', 'Casa da Vovó Fashion', 'Camisaria Pé de Vento', 'Empório Arrasou', 'Ateliê Cara de Pau', 'Moda Meio Termo',
                  'Boutique Capricho de Rico', 'Vestido Já', 'Moda Sem Vergonha', 'Estilo Caipira Chic', 'Armário da Nega', 'Moda Deu Match', 'Tropical Chic'],
    'clothes_m': ['Camisaria do Zé', 'Alfaiataria Sem Pressa', 'Bermuda Livre', 'Homem de Bem', 'Gravata e Chinelo', 'Moda Seu Jorge', 'Camisa Dez', 'Paletó Elegante do Tião'],
    'kids': ['Moda Mini Mundo', 'Pula-Pula Kids', 'Baby Fofura', 'Casa do Pirralho', 'Bolinha de Sabão Kids', 'Pequeno Cangaceiro'],
    'lingerie': ['Segredo de Dona Flor', 'Lingerie Cai Bem', 'Noite de Gala Íntima', 'Rendinha', 'Cetim e Café'],
    'shoes': ['Pé de Moleque Calçados', 'Sapataria Pé na Estrada', 'Calçados Passo Firme', 'Chinelaria Pisa Leve', 'Salto Alto Baixo Preço', 'Tênis Corre Corre', 'Sandália da Madrinha',
              'Calçados Dois Pés Esquerdos', 'Pisada Mansa'],
    'bags': ['Bolsas Alça Larga', 'Mala e Cuia', 'Couro de Boi Bolsas', 'Bolsa Sem Fundo'],
    'sports': ['Esportes Fôlego', 'Arena do Pelada', 'Corre Que Dá', 'Mundo da Bola Murcha', 'Surf Calmaria'],
    'jewellery': ['Joias Brilho Fino', 'Ouro de Tolo', 'Semijoias Dona Perolina', 'Prata da Casa Joias', 'Aliança Eterna (Quase)', 'Brilhante Falso Verdadeiro', 'Colar de Mamãe'],
    'watches': ['Relojoaria Tic-Tac Tem', 'Hora Certa Relógios', 'Atrasado Nunca'],
    'optician': ['Ótica Olho Vivo', 'Óculos do Seu Zeca', 'Ótica Vê Bem', 'Lente Imediata', 'Enxerga Mais'],
    'phones': ['Celular Alô Alô', 'Fone de Ouvido do Beto', 'Tela Trincada Conserto', 'Chip Rápido', 'Telefonia Sinal Cheio', 'Capinha Mania', 'Bateria Eterna'],
    'electronics': ['Eletro Liga Já', 'TV Gigante Casa', 'Som da Praia Eletro', 'Casa dos Cabos'],
    'books': ['Livraria Página Dois', 'Sebo Folha Amarela', 'Livraria Capítulo Final', 'Leitura de Praia'],
    'toys': ['Brinquedos Pula-Pula', 'Mundo do Faz de Conta', 'Casa do Boneco Feliz', 'Brinca Mais', 'Carrinho de Rolimã'],
    'stationery': ['Papelaria Rabisco', 'Caderno Cheio', 'Borracha e Lápis'],
    'perfume': ['Perfumaria Cheirinho', 'Essência de Maresia', 'Água de Cheiro da Nonna', 'Cosméticos Pele de Pêssego', 'Fragrância Boa Vizinha'],
    'pharmacy': ['Farmácia Dona Benta', 'Drogaria Santo Remédio', 'Farmácia Saúde de Ferro'],
    'nail': ['Unhas da Cleide', 'Esmalteria Garra Fina', 'Cutícula Feliz', 'Manicure Mão de Fada'],
    'hair': ['Salão Cacho de Ouro', 'Barbearia Navalha Mansa', 'Cabelo e Cia', 'Tesoura Dourada'],
    'bank': ['Banco do Povão', 'Banco Cofrinho', 'Caixa Forte Agência'],
    'bakery': ['Padaria Pão Quente', 'Confeitaria Bolo de Rolo', 'Padoca da Esquina', 'Pão de Queijo Express'],
    'cafe': ['Café do Bule', 'Cafezinho Pingado', 'Bar do Cafuné', 'Café Gota Preta', 'Boteco da Estação', 'Chá das Cinco e Meia'],
    'juice': ['Sucos Bagaço Bom', 'Açaí na Tigela Fria', 'Vitamina da Vó', 'Caldo de Cana Moenda'],
    'icecream': ['Sorvetes Gelo Fino', 'Picolé do Tio', 'Sorveteria Língua Azul'],
    'chocolate': ['Chocolates Doce Pecado', 'Bombom de Primeira', 'Casa do Brigadeiro'],
    'tattoo': ['Tatuagem Tinta Forte', 'Estúdio Agulha Alegre'],
    'pets': ['Pet Rabo Feliz', 'Casa do Papagaio Falante', 'Peixe Fora da Água'],
    'furniture': ['Móveis Sono Bom', 'Sofá e Companhia', 'Armário Gigante Casa'],
    'homeware': ['Casa e Cozinha Panela Cheia', 'Utilidades Bom Uso', 'Cama Mesa e Banho Todo Dia', 'Tudo Pra Casa'],
    'travel': ['Viagens Vai e Volta', 'Câmbio Dólar Camarada', 'Turismo Pé na Areia'],
    'keys': ['Chaveiro Abre Tudo', 'Sapateiro Conserta Já'],
    'photo': ['Foto Revelada na Hora', 'Estúdio Clique Certo'],
    'gifts': ['Presentes Lembrancinha', 'Casa dos Mimos', 'Artesanato do Mercadão', 'Presente de Última Hora'],
}
STALLS = ['Hambúrguer Pé de Boi', 'Pizza Express da Mamma', 'Japa Sem Pressa', 'Pastel da Feira', 'Acarajé da Baiana', 'Churrasco Fogo Alto', 'Macarrão Rápido', 'Tapioca Brasileira',
          'Esfiha de Beirute', 'Salada Verde Fresca', 'Feijoada Express', 'Coxinha de Rei']


def slug(text):
    import unicodedata
    t = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return ''.join(ch if ch.isalnum() else '_' for ch in t).strip('_')


def assign_kinds(levels):
    """Which kind of shop each fitted shop is: by quota, the roomier shops getting the kinds that want room."""
    rng = random.Random(7)
    pool = []
    for lv in levels:
        for name, face, fit in lv.shops:
            kd = lv.rooms[name][0]
            if kd == 'shop': pool.append((lv, name, face))
    need = collections.OrderedDict((k, n) for k, n, *_ in KINDS)
    spec = {k: (a, b, r) for k, n, a, b, r in KINDS}
    rng.shuffle(pool)
    out = {}
    # biggest first, so the kinds that want room get it
    pool.sort(key=lambda p: -area(p[0], p[1]))
    kinds = [k for k, n in need.items() for _ in range(n)]
    # more shops than kinds: the rest are the commonest kinds again; fewer: the kinds in the order of the table are cut from the end of each class
    while len(kinds) < len(pool): kinds += ['clothes_w', 'shoes', 'cafe', 'phones', 'jewellery', 'clothes_m', 'gifts', 'bakery', 'perfume', 'optician'][:len(pool) - len(kinds)]
    kinds.sort(key=lambda k: -(spec[k][0] + spec[k][1]))
    # take shops in area order, hand out kinds in the order of the room they like, with a little shuffle among neighbours
    for i, (lv, name, face) in enumerate(pool):
        out[name] = (kinds[min(i, len(kinds) - 1)], lv, face)
    return out


def area(l, name):
    k, x0, y0, x1, y1 = l.rooms[name]
    return (x1 - x0) * (y1 - y0)


COLOURS = dict(gallery=(238, 228, 205), atrium=(250, 235, 200), entrance=(255, 215, 150), foodcourt=(255, 200, 150), escalator=(120, 200, 120), stairs=(170, 120, 200), lift=(120, 130, 220),
               shop=(190, 215, 240), unit=(215, 215, 220), anchor=(150, 190, 235), supermarket=(170, 230, 170), hotzone=(240, 160, 200), food=(250, 190, 150), toilet=(190, 230, 235),
               store=(225, 215, 195), shaft=(60, 60, 70), skylight=(30, 30, 40), street=(190, 190, 195), terrace=(150, 205, 140), garage=(200, 200, 205), service=(210, 200, 170),
               clinic=(190, 240, 235), cinema=(200, 150, 200), cinema_foyer=(230, 200, 230), dock=(220, 180, 140))


def draw(folder, levels, joined=None):
    from PIL import Image, ImageDraw
    for l in levels:
        s = 3
        im = Image.new('RGB', (int(580 * s), int(250 * s)), 'white'); d = ImageDraw.Draw(im)
        X = lambda x: (x + 20) * s; Y = lambda y: (y + 30) * s
        for n, (k, x0, y0, x1, y1) in l.rooms.items(): d.rectangle([X(x0), Y(y0), X(x1), Y(y1)], fill=COLOURS.get(k, (225, 225, 228)))
        if joined:
            walls, doors, windows, links = joined[l.name]
            P = lambda ax, q, v: (X(q), Y(v)) if ax == 'x' else (X(v), Y(q))
            for ax, q, a, b, h, t, look in walls: d.line([P(ax, q, a), P(ax, q, b)], fill=(40, 40, 45), width=2 if t < .2 else 3)
            for ax, q, c, w, sill, h in windows: d.line([P(ax, q, c - w / 2), P(ax, q, c + w / 2)], fill=(60, 150, 255), width=2)
            for s_, t_, ax, q, a, w in doors: d.line([P(ax, q, a), P(ax, q, a + w)], fill=(255, 0, 0), width=3)
        for k, x, y, h in l.things: d.rectangle([X(x) - 1, Y(y) - 1, X(x) + 1, Y(y) + 1], fill=(200, 60, 40))
        d.text((6, 6), f'storey {l.name}: floor {l.floor} m, height {l.h} m, {len(l.rooms)} rooms, {len(l.things)} things', fill=(0, 0, 0))
        im.save(os.path.join(folder, f'level_{l.name}.png'))


# ---- furnishing the rest ------------------------------------------------------------------------------------------------------

def inner(r, m): return (r[0] + m, r[1] + m, r[2] - m, r[3] - m)


def lay(l, kind, r, du, dv, heading=0, margin=1.5, skip=None):
    """Things of one kind on a grid inside rectangle r, every du by dv metres."""
    x = r[0] + margin
    i = 0
    while x <= r[2] - margin + 1e-6:
        y = r[1] + margin
        j = 0
        while y <= r[3] - margin + 1e-6:
            if not (skip and skip(i, j, x, y)): l.thing(kind, x, y, heading)
            y += dv; j += 1
        x += du; i += 1


def furnish_room(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    w, d = x1 - x0, y1 - y0
    r = (x0, y0, x1, y1)
    if k == 'toilet':
        cols = int((w - 1) // 1.4) if w >= d else 0
        if w >= d:
            for i in range(int((w - 1.2) // 1.4)): l.thing('toilet', x0 + 1.1 + 1.4 * i, y1 - .6, 270); l.thing('stall', x0 + 1.1 + 1.4 * i, y1 - .6, 270)
            l.thing('basins', x0 + w / 2, y0 + .4, 90)
        else:
            for i in range(int((d - 1.2) // 1.4)): l.thing('toilet', x1 - .6, y0 + 1.1 + 1.4 * i, 180); l.thing('stall', x1 - .6, y0 + 1.1 + 1.4 * i, 180)
            l.thing('basins', x0 + .4, y0 + d / 2, 0)
    elif k == 'store':
        if min(w, d) >= 4:
            if w >= d:
                y = y0 + 1.5
                while y + 1 < y1: lay(l, 'pallet_rack', (x0, y - .2, x1, y + .2), 2.6, 9, 90, margin=1.2); y += 3.2
            else:
                x = x0 + 1.5
                while x + 1 < x1: lay(l, 'pallet_rack', (x - .2, y0, x + .2, y1), 9, 2.6, 0, margin=1.2); x += 3.2
    elif k == 'anchor' or k == 'hotzone' or k == 'supermarket':
        furnish_anchor(l, name, k, r, rng)
    elif k == 'food':
        pass
    elif k == 'clinic':
        l.thing('desk', x0 + w / 2, y0 + d - 1.0, 270); l.thing('chair', x0 + w / 2, y0 + d - 2.0, 90); l.thing('couch', x0 + 1.0, y0 + 1.4, 0); l.thing('sink', x1 - .5, y0 + .5, 180); l.thing('chair', x0 + w / 2 + 1.0, y0 + d - 2.0, 90)
    elif k == 'cinema':
        rows = int((d - 4) // 1.2)
        for i in range(rows): l.thing('cinema_row', x0 + w / 2, y0 + 2.6 + 1.2 * i, 90)
        l.thing('cinema_screen', x0 + w / 2, y1 - .3, 270)
    elif k == 'cinema_foyer':
        l.thing('ticket_desk', x0 + 3, y0 + 1.0, 90); l.thing('ticket_desk', x0 + 6, y0 + 1.0, 90); l.thing('food_counter', x0 + 30, y0 + 1.0, 90); l.thing('food_counter', x0 + 36, y0 + 1.0, 90)
        lay(l, 'seat', (x0 + 12, y0 + 5, x1 - 14, y1 - 1), 3.0, 99, 90, margin=0)
    elif k == 'dock':
        pass
    elif k == 'service':
        pass


def furnish_anchor(l, name, k, r, rng):
    x0, y0, x1, y1 = r
    if k == 'supermarket':
        lay(l, 'gondola', (x0 + 4, y0 + 6, x1 - 4, y1 - 8), 3.15, 3.6, 90, margin=0, skip=lambda i, j, x, y: i % 7 == 6)
        for i in range(int((x1 - x0 - 4) // 3)): l.thing('freezer', x0 + 3 + 3 * i, y0 + 1.0, 90)
        for i in range(3): l.thing('produce_stand', x1 - 1.6, y0 + 5 + 4 * i, 180)
        for i in range(5): l.thing('checkout', x0 + 4 + 5 * i, y1 - 2.0, 270)
    elif k == 'hotzone':
        lay(l, 'arcade', (x0, y0, x1, y1), 3.6, 4.4, 90, margin=3.0, skip=lambda i, j, x, y: j % 3 == 2)
        l.thing('shop_counter', x0 + 3, y1 - 1.5, 90)
    else:
        lay(l, 'clothes_rack', (x0, y0, x1, y1), 4.8, 5.2, 90, margin=4.0, skip=lambda i, j, x, y: abs(x - (x0 + x1) / 2) < 3)
        lay(l, 'display_table', (x0, y0, x1, y1), 9.6, 10.4, 90, margin=6.4)
        for i in range(3): l.thing('shop_counter', x0 + 6 + 8 * i, y1 - 2.5, 90)


def furnish_gallery(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    w, d = x1 - x0, y1 - y0
    if k == 'gallery' and min(w, d) >= 8 and max(w, d) >= 24:
        long_x = w >= d
        n = int(max(w, d) // 24)
        for i in range(n):
            t = (i + .5) * max(w, d) / n
            cx, cy = (x0 + t, (y0 + y1) / 2) if long_x else ((x0 + x1) / 2, y0 + t)
            if i % 3 == 0: l.thing('kiosk', cx, cy, 90 if long_x else 0)
            elif i % 3 == 1:
                off = 2.4
                for s_ in (-1, 1): l.thing('bench', cx + (0 if long_x else s_ * off), cy + (s_ * off if long_x else 0), 90 if long_x else 0 if s_ < 0 else 180)
                l.thing('planter', cx + (1.2 if long_x else 0), cy + (0 if long_x else 1.2), 0)
            else: l.thing('directory', cx, cy, 90 if long_x else 0)
    if k == 'atrium':
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if min(w, d) >= 12: l.thing('fountain', cx, cy, 0)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if w > 12 and d > 12: l.thing('palm', cx + dx * (w / 2 - 2.5), cy + dy * (d / 2 - 2.5), 0); l.thing('bench', cx + dx * (w / 2 - 6), cy + dy * (d / 2 - 2.5), 90)


def furnish_food(l, rng):
    x0, y0, x1, y1 = FOOD
    lay(l, 'food_table', (x0, y0, x1, y1), 4.4, 4.4, 0, margin=3.4)
    for x, y in ((x0 + 1.2, y0 + 1.2), (x1 - 1.2, y0 + 1.2)): l.thing('planter', x, y, 0)


def furnish_street(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    if name.endswith('yard') or 'yard' in name:
        for i, x in enumerate(range(x0 + 6, x1 - 4, 11)): l.thing('truck', x, y0 + 9, 270)
        return
    for x in range(x0 + 4, x1 - 2, 8): l.thing('palm', x + .5, (y0 + y1) / 2 - 1, 0)
    l.thing('bench', (x0 + x1) / 2, y1 - 1.2 if y1 - y0 > 3 else y0 + 1, 90)


def furnish_court(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    if min(x1 - x0, y1 - y0) < 5: return
    lay(l, 'palm', (x0, y0, x1, y1), 6.0, 6.0, 0, margin=2.0, skip=lambda i, j, x, y: (i + j) % 2)
    lay(l, 'bench', (x0, y0, x1, y1), 12.0, 12.0, 90, margin=3.5)


def furnish_garage(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    if min(x1 - x0, y1 - y0) < 8: return
    y = y0 + 3.0
    cars = ('car', 'car_blue', 'car_red')
    while y + 2.5 <= y1 - .5:
        for row in (0, 5.2):
            x = x0 + 1.6
            while x + 1.3 <= x1 - .4 and y + row + 2.6 <= y1 - .3:
                if rng.random() < .72: l.thing(rng.choice(cars), x, y + row, 90 if row == 0 else 270)
                x += 2.6
        y += 16.4
    for gx in range(x0 + 4, x1 - 2, 8):
        for gy in range(y0 + 3, y1 - 2, 16):
            l.thing('pillar', gx, gy + 5.2 + 2.6, 0)


def furnish_fascia(l):
    """A sign over every shop's front, in the gallery's side of its wall."""
    for name, face, fit in l.shops:
        k, x0, y0, x1, y1 = l.rooms[name]
        if k not in ('shop', 'food', 'clinic'): continue
        f = Frame((x0, y0, x1, y1), face)
        n = max(1, int((f.W - .4) // 3.2))
        for i in range(n):
            u = f.W / 2 + (i - (n - 1) / 2) * 3.2
            l.things.append(('fascia', *[round(v, 2) for v in f.pt(u, -.12)], round(f.head('out')) % 360))
    for name, (k, x0, y0, x1, y1) in l.rooms.items():
        if k in ('anchor', 'supermarket', 'hotzone'):
            # the sign goes on the side that meets a gallery: the longer one that has a neighbour of kind gallery
            for face in 'NSWE':
                cs = {'N': [(i, y0 - 1) for i in range(x0, x1)], 'S': [(i, y1) for i in range(x0, x1)], 'W': [(x0 - 1, j) for j in range(y0, y1)], 'E': [(x1, j) for j in range(y0, y1)]}[face]
                if sum(1 for c in cs if c in l.cell and l.rooms[l.cell[c]][0] in OPEN) > len(cs) * .5:
                    f = Frame((x0, y0, x1, y1), face)
                    for i in range(max(1, int((f.W - .4) // 3.2))): l.things.append(('fascia', *[round(v, 2) for v in f.pt(f.W / 2 + (i - (max(1, int((f.W - .4) // 3.2)) - 1) / 2) * 3.2, -.12)], round(f.head('out')) % 360))
                    break


# ---- keeping doorways clear, checking, writing ----------------------------------------------------------------------------------

def spread(t):
    k, x, y, h = t
    a, b = SIZE.get(k, (.5, .5))
    if round(h) % 180: a, b = b, a
    return x - a / 2, y - b / 2, x + a / 2, y + b / 2


def meet(a, b): return min(a[2], b[2]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[1], b[1]) > EPS


def ways_in(l, doors):
    """The floor to keep clear on both sides of each door: a trolley's turn deep, a little wider than the door."""
    out = []
    for me, other, ax, q, a, w in doors:
        for deep in ((-1.6, 0), (0, 1.6)):
            out.append((q + deep[0], a - .2, q + deep[1], a + w + .2) if ax == 'x' else (a - .2, q + deep[0], a + w + .2, q + deep[1]))
    return out


def settle(l, doors):
    """Things that stand in a doorway slide along the wall to the nearest free place, or are taken out. Things outside their room, or on
    each other, go. Returns what was lost, by kind."""
    ways = ways_in(l, doors)
    lost = collections.Counter()
    keep = []
    cell_of = lambda x, y: l.cell.get((math.floor(x), math.floor(y)))
    placed = []
    def ok(t):
        if t[0] == 'fascia': return not any(meet(spread(t), w) and False for w in ways)
        b = spread(t)
        home = {cell_of(b[0] + .02, b[1] + .02), cell_of(b[2] - .02, b[1] + .02), cell_of(b[0] + .02, b[3] - .02), cell_of(b[2] - .02, b[3] - .02), cell_of((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)}
        if len(home) != 1 or None in home: return False
        if any(meet(b, w) for w in ways): return False
        return True
    # Things are tried in order; one that doesn't fit tries nearby places along its wall.
    bins = collections.defaultdict(list)       # 2 m cells of what's placed, to find neighbours quickly
    def cells(b):
        return [(i, j) for i in range(math.floor(b[0] / 2), math.floor(b[2] / 2) + 1) for j in range(math.floor(b[1] / 2), math.floor(b[3] / 2) + 1)]
    def free(t):
        b = spread(t)
        if t[0] == 'fascia': return True
        return not any(meet(b, spread(o)) for c in cells(b) for o in bins[c])
    for t in l.things:
        k, x, y, h = t
        cand = [t]
        if k != 'fascia':
            for step in sorted((i * .1 for i in range(-40, 41) if i), key=abs):
                cand.append((k, round(x + step, 2), y, h) if round(h) % 180 else (k, x, round(y + step, 2), h))
        for c in cand:
            if (c is t and ok(c) or c is not t and ok(c)) and free(c):
                keep.append(c)
                if c[0] != 'fascia':
                    for cc in cells(spread(c)): bins[cc].append(c)
                break
        else: lost[k] += 1
    l.things = keep
    return dict(lost)


def check(levels, joined):
    """No rooms overlap (they can't: a cell has one room), and every room can be reached from the street."""
    near = collections.defaultdict(set)
    for l in levels:
        walls, doors, windows, links = joined[l.name]
        for d in doors: near[d[0]].add(d[1]); near[d[1]].add(d[0])
        for s, t, *_ in links: near[s].add(t); near[t].add(s)
    for lo, hi in zip(levels, levels[1:]):
        for n, r in lo.rooms.items():
            m = f'{hi.name}.{n.split(".", 1)[1]}'
            if r[0] in ('stairs', 'lift', 'escalator') and m in hi.rooms: near[n].add(m); near[m].add(n)
    seen, todo = set(), []
    for l in levels:
        for n, r in l.rooms.items():
            if r[0] == 'street': seen.add(n); todo.append(n)
    while todo:
        for m in near[todo.pop()] - seen: seen.add(m); todo.append(m)
    lost = [n for l in levels for n, r in l.rooms.items() if n not in seen and r[0] not in ('shaft', 'skylight', 'terrace')]
    return lost


def link_kind(r): return {'stairs': 'stairs', 'lift': 'lift', 'escalator': 'stairs'}[r[0]]


def write(path, levels, joined, info):
    sx, sy = SHIFT
    g = lambda v: f'{round(v, 2):g}'
    P = lambda x, y: f'{g(x + sx)},{g(y + sy)}'
    xy = lambda ax, q, v: P(q, v) if ax == 'x' else P(v, q)
    with open(path, 'w') as f:
        p = lambda *a: print(*a, file=f)
        p('# Made by tools/world/mall.py: the mall "Shopping Cajueiro" on the site of BarraShopping, Barra da Tijuca. A plan of our own inside;')
        p('# the outline is OpenStreetMap\'s (relation 15800919, (c) OpenStreetMap contributors, ODbL 1.0), snapped to a 6 m grid. See docs/game/MALL.md.')
        p(f'# Metres. This file\'s (x, y) are the map\'s: world x = {g(WORLD0[0])} + x, world z = {g(WORLD0[1])} + y (east +x, south +z; the map\'s origin is 23.0116 S, 43.3219 W).')
        p('place Shopping Cajueiro')
        for l in levels:
            walls, doors, windows, links = joined[l.name]
            p(f'level {l.name} floor={g(l.floor)} h={g(l.h)}')
            for n, (k, x0, y0, x1, y1) in l.rooms.items():
                if n in l.label: p(f'# {n.split(".", 1)[1]}: {l.label[n]}')
                p(f'room {n} {P(x0, y0)} {P(x1, y0)} {P(x1, y1)} {P(x0, y1)} kind={k} group=mall')
            for ax, q, a, b, h, t, look in walls: p(f'wall {xy(ax, q, a)} {xy(ax, q, b)} h={g(h)} t={g(t)}' + (f' look={look}' if look else ''))
            for j, (s, t, ax, q, a, w) in enumerate(doors): p(f'door {l.name}.door{j + 1} rooms={s},{t} hinge={xy(ax, q, a)} width={g(w)} heading={90 if ax == "x" else 0}')
            for ax, q, c, w, sill, h in windows: p(f'window {xy(ax, q, c)} width={g(w)} heading={90 if ax == "x" else 0} sill={g(sill)} h={g(h)}')
            for s, t, ax, q, c in links: p(f'link rooms={s},{t} at={xy(ax, q, c)}')
            for j, (k, x, y, h) in enumerate(l.things): p(f'thing {l.name}.{k}{j + 1} kind={k} at={P(x, y)} heading={h}')
        for lo, hi in zip(levels, levels[1:]):
            for n, r in lo.rooms.items():
                m = f'{hi.name}.{n.split(".", 1)[1]}'
                if r[0] in ('stairs', 'lift', 'escalator') and m in hi.rooms: p(f'link rooms={n},{m} at={P((r[1] + r[3]) / 2, (r[2] + r[4]) / 2)} kind={link_kind(r)}')


def main():
    levels = make_levels()
    rng = random.Random(1981)
    assign = assign_kinds(levels)
    pools = {k: list(v) for k, v in NAMES.items()}
    shop_names = {}
    stalls = list(STALLS)
    for l in levels:
        if l.name in ('3', '4'):
            for k, (n, *_) in enumerate(l.shops): l.label[n] = f'Consultorio {k + 1}'
            continue
        for name, face, fit in l.shops:
            kd = l.rooms[name][0]
            if kd == 'food': l.label[name] = stalls.pop(0) if stalls else 'Barraca'
            elif kd == 'shop':
                kind = assign[name][0]
                l.label[name] = (pools[kind].pop(0) if pools[kind] else f'{NAMES[kind][0]} {len(NAMES[kind]) + 1}') + f' ({kind})'
            else: l.label[name] = 'Loja vazia (unit)'
    for l in levels:
        for n, (k, x0, y0, x1, y1) in list(l.rooms.items()):
            if k == 'gallery' and min(x1 - x0, y1 - y0) < 5: l.rooms[n] = ('store', x0, y0, x1, y1)
    for l in levels:
        for n, (k, x0, y0, x1, y1) in list(l.rooms.items()):
            if k != 'store' or min(x1 - x0, y1 - y0) > 4: continue
            touch = collections.Counter()
            for i in range(x0, x1):
                for c in ((i, y0 - 1), (i, y1)): touch[l.cell.get(c)] += 1
            for j in range(y0, y1):
                for c in ((x0 - 1, j), (x1, j)): touch[l.cell.get(c)] += 1
            if sum(v for m, v in touch.items() if m and l.rooms[m][0] in OPEN) >= 2: l.rooms[n] = ('gallery', x0, y0, x1, y1)
    # rename the shops after what they sell, so the file reads
    for l in levels:
        ren = {}
        for name in list(l.rooms):
            if name in l.label and l.rooms[name][0] in ('shop', 'food') and l.name in ('1', '2'):
                ren[name] = f'{name.split(".")[0]}.{name.split(".")[1]}_{slug(l.label[name].split(" (")[0])}'
        for old, new in ren.items():
            l.rooms[new] = l.rooms.pop(old); l.label[new] = l.label.pop(old)
            for c, v in list(l.cell.items()):
                if v == old: l.cell[c] = new
            l.shops = [(new if a == old else a, b, c) for a, b, c in l.shops]
            l.own = {(new if k == old else k): (new if v == old else v) for k, v in l.own.items()}
            if old in assign: assign[new] = assign.pop(old)
        l.rooms = collections.OrderedDict(sorted(l.rooms.items(), key=lambda kv: kv[0]))
    joined = {}
    for _ in range(3):
        for l in levels: joined[l.name] = list(join(l))
        gone = [n for n in check(levels, joined) if levels[[x.name for x in levels].index(n.split('.')[0])].rooms[n][0] == 'store']
        if not gone: break
        for n in gone:
            l = levels[[x.name for x in levels].index(n.split('.')[0])]
            for c in [c for c, v in l.cell.items() if v == n]: del l.cell[c]
            del l.rooms[n]
    for l in levels:
        w, d, wi, li = join(l)
        joined[l.name] = [w, d, trim_windows(wi, d), li]
    # things
    lostall = {}
    for l in levels:
        for name, face, fit in l.shops:
            if name in assign and l.rooms[name][0] == 'shop':
                k, x0, y0, x1, y1 = l.rooms[name]
                fr = Frame((x0, y0, x1, y1), face)
                dict((kd, fn) for kd, n, a, b, fn in KINDS)[assign[name][0]](fr)
                for t in fr.out: l.things.append((t[0], round(t[1], 2), round(t[2], 2), round(t[3]) % 360))
            elif l.rooms[name][0] == 'food':
                k, x0, y0, x1, y1 = l.rooms[name]
                fr = Frame((x0, y0, x1, y1), face); fr.put('food_counter', fr.W / 2, 1.6, 'out'); fr.back('shop_shelf', .6, d='out')
                for t in fr.out: l.things.append((t[0], round(t[1], 2), round(t[2], 2), round(t[3]) % 360))
        for name in list(l.rooms):
            k = l.rooms[name][0]
            if k in ('toilet', 'store', 'anchor', 'hotzone', 'supermarket', 'clinic', 'cinema', 'cinema_foyer'): furnish_room(l, name, rng)
            elif k in ('gallery', 'atrium'): furnish_gallery(l, name, rng)
            elif k == 'street': furnish_street(l, name.split('.', 1)[1], rng) if False else furnish_street_room(l, name, rng)
            elif k == 'terrace': furnish_court(l, name, rng)
            elif k == 'garage': furnish_garage(l, name, rng)
        if l.name == '1': furnish_food(l, rng)
        if l.name in ('1', '2'): furnish_fascia(l)
        lostall[l.name] = settle(l, joined[l.name][1])
    return levels, joined, lostall


def furnish_street_room(l, name, rng):
    k, x0, y0, x1, y1 = l.rooms[name]
    if 'yard' in name:
        for x in range(x0 + 6, x1 - 4, 11): l.thing('truck', x, y0 + 9, 270)
        return
    for x in range(x0 + 4, x1 - 2, 8): l.thing('palm', x + .5, (y0 + y1) / 2 - 1, 0)
    l.thing('bench', (x0 + x1) / 2, y1 - 1.2 if y1 - y0 > 3 else y0 + 1, 90)


if __name__ == '__main__':
    levels, joined, lost = main()
    print('taken out of the way:', lost)
    bad = check(levels, joined)
    print('not reachable from the street:', len(bad), bad[:12])
    out = os.path.join(HERE, '../../assets/world/mall.txt')
    write(out, levels, joined, {})
    for l in levels:
        c = collections.Counter(r[0] for r in l.rooms.values())
        print(l.name, len(l.rooms), 'rooms', len(joined[l.name][0]), 'walls', len(joined[l.name][1]), 'doors', len(l.things), 'things', dict(c))
    if '--draw' in sys.argv: draw(sys.argv[sys.argv.index('--draw') + 1], levels, joined)
