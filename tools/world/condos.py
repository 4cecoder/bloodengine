"""Fenced plots for Barra's towers: condos.py [--source out/rio.pbf] [--keys 176,172] [--out assets/world/condos.bin].

Reads the shipped maps (city.bin, streets.bin, alleys.bin, land.bin, the sites' grades) plus, if given, the OpenStreetMap extract for its
parks (ODbL, (c) OpenStreetMap contributors), and writes `assets/world/condos.bin`: for each tower of more than three storeys that has
room, a plot with its fence, gates, guardhouse, drive, parking bays, beds and trees, laid out the way a Barra condominium is: a street
fence set back from the pavement, walls between neighbours, a pedestrian gate on the line of the lobby door and a vehicle gate with a
drive to the garage. Everything is worked out from the data alone, with no random numbers: the same files give the same bytes.

File layout, little-endian, metres in centimetres (see docs/game/CONDOS.md):

    header   "CND1", u16 version (1), u16 0, u32 plots
    plot     u32 key (the tower's key in city.bin), i32 ox, i32 oz (the plot's origin, world cm),
             u8 style (fence kind 0..4), u8 flags (1 pilotis, 2 pool, 4 playground),
             u8 front (the tower's wall of the lobby, an index into its ring), u8 garage (its wall of the garage mouth),
             u16 lobby (cm along the front wall to the lobby door's middle), u16 mouth (cm along the garage wall to the mouth's middle),
             u16 ring points, u16 gates, u16 items, u16 rects
    ring     points x (i16 x, i16 z) from the origin, anticlockwise seen from above, then one u8 per edge:
             0 street fence, 1 wall between neighbours, 2 garden fence
    gate     u8 kind (0 pedestrian, 1 vehicle, 2 service), i16 x, i16 z (the middle), u16 angle (the way out, 1e-4 rad), u16 width (cm)
    item     u8 kind, i16 x, i16 z, u16 angle (1e-4 rad), u16 a, u16 b (cm: sizes)
    rect     u8 kind, i16 x, i16 z, u16 angle, u16 half length, u16 half width (cm)
"""
import argparse
import math
import struct
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import LineString, MultiPoint, Point, Polygon, STRtree, box

import city
from city_test import records
from streets_test import tiles

VERSION = 1
REACH = 30.0        # a plot reaches this far from its tower, at most
STREET_GAP = 0.8    # the fence stands this far from the pavement's edge
GROUND_GAP = 1.5    # and this far from water, sand and parks
NEIGHBOUR_GAP = 0.5  # from another building's wall
WALL_GAP = 0.4      # what stands in a plot keeps this far from its fence

# Fence kinds
RAILING_STEEL, RAILING_ALUMINIUM, GLASS, HEDGE, CREEPER = range(5)
# Edge kinds
STREET, NEIGHBOUR, GARDEN = range(3)
# Gate kinds
PEDESTRIAN, VEHICLE, SERVICE = range(3)
# Items
GUARDHOUSE, BIN, PALM, SHRUB, CAR, POOL, PLAY, BENCH, LAMP, SHELTER = range(10)
# Rects (laid on the ground): the kinds of apps/town/plots.blood
R_PATH, R_DRIVE, R_BAY, R_LINE, R_BED, R_DECK, R_WATER, R_SAND = range(8)


class World:
    """Everything a plot must keep off, indexed for look-ups near a tower."""

    def __init__(self, parks=None, near=None):
        rows = list(records())
        self.rows = rows
        self.polys = [Polygon(r[3]) for r in rows]
        self.tree = STRtree(self.polys)
        self.keys = [r[0] for r in rows]
        pts, kinds = [], []
        for x, z, r, p, k in tiles(True):
            if near is not None and (x > near[2] or x + 256 < near[0] or z > near[3] or z + 256 < near[1]):
                continue
            pts.append(p)
            kinds.append(k)
        self.street_tris = sh.polygons(np.concatenate(pts))
        self.street_tree = STRtree(self.street_tris)
        h, wet, _ = city.terrain()
        f = np.memmap(city.WORLD/"land.bin", "B", "r", offset=12+2*h.size, shape=h.shape)
        self.ground = wet | ((f & 2) != 0)
        self.parks = STRtree(parks) if parks else None
        self.park_polys = parks or []
        self.sites = city.sites().buffer(1)
        sh.prepare(self.sites)
        # What the sea front takes inland of its cycle path: the avenue's 8 m, the kerb and the planting.
        line = np.loadtxt(city.WORLD/"front.csv", delimiter=",")
        self.front = LineString(line).buffer(12)
        sh.prepare(self.front)
        a = (city.WORLD/"alleys.bin").read_bytes()
        n, m = struct.unpack_from("<II", a)
        rec = np.frombuffer(a[len(a)-36*m:], np.dtype([("name", "<u4"), ("x", "<i4"), ("z", "<i4"), ("rest", "<i4", 6)]))
        self.alley_points = MultiPoint(np.stack([rec["x"], rec["z"]], 1) * .01)
        self.alley_geoms = sh.points(np.stack([rec["x"], rec["z"]], 1) * .01)
        self.alley_tree = STRtree(self.alley_geoms)

    def alleys(self, area):
        hit = self.alley_tree.query(area)
        return sh.union_all([self.alley_geoms[i] for i in hit]) if len(hit) else Polygon()

    def streets(self, area):
        return sh.union_all(self.street_tris[self.street_tree.query(area)])

    def wet(self, area):
        return sh.union_all(city.raster(area, self.ground))

    def park(self, area):
        if self.parks is None:
            return Polygon()
        return sh.union_all([self.park_polys[i] for i in self.parks.query(area)])


def ring_points(poly, step=2.0):
    """The outline's corners with extra points along long edges, for the nearest-building cells."""
    out = []
    c = list(poly.exterior.coords)
    for (x0, z0), (x1, z1) in zip(c, c[1:]):
        n = max(1, int(math.dist((x0, z0), (x1, z1))//step))
        out.extend((x0+(x1-x0)*i/n, z0+(z1-z0)*i/n) for i in range(n))
    return out


def cell_of(world, idx, area, street):
    """The part of `area` that belongs to building `idx`: the block cut by one straight line for each neighbour, parallel to the
    wall of this building that faces it and midway across the gap. Returns the cell and the cuts (long segments, for naming edges)."""
    mine = world.polys[idx]
    cell = area
    cuts = []
    big = 400.0
    for i in world.tree.query(area.buffer(REACH)):
        if i == idx:
            continue
        other = world.polys[i]
        if other.distance(mine) > 2*REACH+6:
            continue
        # One line for each pair, worked out from the same side whichever of the two is asking, so that the plots never overlap.
        lo, hi = (mine, other) if idx < i else (other, mine)
        pa, pb = shortest_points(lo, hi)
        v = (pb[0]-pa[0], pb[1]-pa[1])
        dist = math.hypot(*v)
        if dist < .2:
            continue
        # A road between the two is the boundary already: no wall is cut across it.
        across = LineString([pa, pb]).intersects(street)
        # The wall of the first building nearest the other whose outward normal looks at it, or else the line of sight.
        c = list(lo.exterior.coords)
        n = None
        best = 1e9
        for (x0, z0), (x1, z1) in zip(c, c[1:]):
            e = Point(pa).distance(LineString([(x0, z0), (x1, z1)]))
            if e < .05:
                o = out_of((x0, z0), (x1, z1))
                cosv = (o[0]*v[0]+o[1]*v[1])/dist
                if cosv > .5 and e < best:
                    best, n = e, o
        if n is None or across:
            # With a road between them the road is the boundary; the straight line is only for where the land joins round its end.
            n = (v[0]/dist, v[1]/dist)
        # Where the other's nearest point lies along that normal, from the wall.
        t = (v[0]*n[0]+v[1]*n[1])*.5
        if t <= .1:
            continue
        m = (pa[0]+n[0]*t, pa[1]+n[1]*t)
        d = (-n[1], n[0])
        sign = 1 if idx < i else -1      # keep the side of `lo` for the lower index, the other for the higher
        nn = (n[0]*sign, n[1]*sign)
        keep = Polygon([(m[0]-d[0]*big, m[1]-d[1]*big), (m[0]+d[0]*big, m[1]+d[1]*big),
                        (m[0]+d[0]*big-nn[0]*big, m[1]+d[1]*big-nn[1]*big), (m[0]-d[0]*big-nn[0]*big, m[1]-d[1]*big-nn[1]*big)])
        cell = cell.intersection(keep)
        cuts.append(LineString([(m[0]-d[0]*big, m[1]-d[1]*big), (m[0]+d[0]*big, m[1]+d[1]*big)]))
    if cell.geom_type != "Polygon":
        cell = max(sh.get_parts(cell), key=lambda g: g.area)
    return cell, sh.union_all(cuts) if cuts else LineString()


def shortest_points(a, b):
    from shapely.ops import nearest_points
    p, q = nearest_points(a, b)
    return (p.x, p.y), (q.x, q.y)


class Ctx:
    """A plot with what it was cut from, to say what each stretch of its edge is."""

    def __init__(self, world, idx):
        self.world, self.idx = world, idx
        self.foot = world.polys[idx]
        self.key = world.keys[idx]
        self.floors = world.rows[idx][2]
        region = self.foot.buffer(REACH+4)
        self.region = region
        self.street = world.streets(region)
        self.cell, self.cuts = cell_of(world, idx, region, self.street)
        self.rect = self.foot.minimum_rotated_rectangle.buffer(REACH, join_style="mitre", mitre_limit=1.5)
        # A road's bend is many short edges and every edge costs a fence panel: take the margin a little wider and straighten its outline, so
        # that the fence is never nearer the pavement than STREET_GAP and has few corners.
        streets = self.street.buffer(STREET_GAP+.3, quad_segs=2).simplify(.3)
        self.others = sh.union_all([world.polys[i] for i in world.tree.query(region) if i != idx] or [Polygon()])
        ground = world.wet(region).buffer(GROUND_GAP, quad_segs=2)
        park = world.park(region).buffer(GROUND_GAP)
        alley = world.alleys(region).buffer(1.5, quad_segs=2)
        avail = (self.rect.intersection(self.cell).difference(streets).difference(self.others.buffer(NEIGHBOUR_GAP))
                 .difference(ground).difference(park).difference(world.front).difference(world.sites).difference(alley))
        avail = avail
        parts = [g for g in sh.get_parts(avail) if g.geom_type == "Polygon" and g.intersects(self.foot.buffer(.5))]
        self.poly = None
        if not parts:
            return
        plot = sh.union_all(parts).union(self.foot)
        plot = Polygon(max(sh.get_parts(plot), key=lambda g: g.area).exterior)
        # Round off slivers and spurs: what a fence would have to follow in a corner can't be built.
        plot = plot.buffer(-1.2, join_style="mitre").buffer(1.2, join_style="mitre").union(self.foot)
        plot = Polygon(max(sh.get_parts(plot), key=lambda g: g.area).exterior)
        # Straight sides, then the set-backs again: simplifying must not move a fence nearer a road or a wall.
        plot = plot.simplify(.35).difference(streets).difference(self.others.buffer(NEIGHBOUR_GAP)).difference(alley).union(self.foot)
        plot = Polygon(max(sh.get_parts(plot), key=lambda g: g.area).exterior)
        plot = sh.set_precision(plot.simplify(.25).union(self.foot.buffer(.05, join_style="mitre")), .01)
        plot = Polygon(max(sh.get_parts(plot), key=lambda g: g.area).exterior)
        if plot.geom_type != "Polygon" or plot.is_empty:
            return
        self.poly = sh.orient_polygons(plot)
        self.shared = self.cuts
        self.alley = alley
        for g in (self.street, self.others, self.shared, self.rect.boundary):
            sh.prepare(g)

    def edge_kind(self, p):
        q = Point(p)
        if self.street.distance(q) < STREET_GAP+.9:
            return STREET
        if (self.others.distance(q) < NEIGHBOUR_GAP+.9 or self.world.sites.distance(q) < 1.9
                or self.shared.distance(q) < 1.2):
            return NEIGHBOUR
        return GARDEN

    def ring(self):
        """The boundary as corners and a kind for each edge: runs of one kind at least 2 m long, cut where the kind changes."""
        c = list(self.poly.exterior.coords)[:-1]
        pts, kinds = [], []
        samples = []
        for i, a in enumerate(c):
            b = c[(i+1) % len(c)]
            n = max(1, int(math.dist(a, b)//1.0))
            for k in range(n):
                t = (k+.5)/n
                samples.append((i, k, n, self.edge_kind((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))))
        # Short runs take the kind of their longer neighbour.
        kinds_ = [s[3] for s in samples]
        for _ in range(3):
            i = 0
            while i < len(kinds_):
                j = i
                while j < len(kinds_) and kinds_[j] == kinds_[i]:
                    j += 1
                if j-i < 2 and len(set(kinds_)) > 1:
                    left = kinds_[i-1]
                    right = kinds_[j % len(kinds_)]
                    for k in range(i, j):
                        kinds_[k] = left if left == right or (i > 0) else right
                i = j
        out_pts, out_kinds = [], []
        for (i, k, n, _), kind in zip(samples, kinds_):
            a = c[i]
            b = c[(i+1) % len(c)]
            t = k/n
            q = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
            if k == 0 or kind != out_kinds[-1]:
                out_pts.append(q)
                out_kinds.append(kind)
        # Edges of the same kind between two corners that were only sample points merge back.
        res_p, res_k = [], []
        for i, (q, kd) in enumerate(zip(out_pts, out_kinds)):
            res_p.append(q)
            res_k.append(kd)
        return res_p, res_k


def unit(a, b):
    d = math.dist(a, b)
    return ((b[0]-a[0])/d, (b[1]-a[1])/d) if d else (1.0, 0.0)


def out_of(a, b):
    """The outward normal of the edge a to b of an anticlockwise ring."""
    u = unit(a, b)
    return (u[1], -u[0])


def angle_of(v):
    return math.atan2(v[1], v[0]) % math.tau


def at(p, u, s):
    return (p[0]+u[0]*s, p[1]+u[1]*s)


def oriented(c, along, hl, hw):
    """The rectangle about `c`, `hl` each way along the unit vector `along` and `hw` each way across it."""
    v = (-along[1], along[0])
    return Polygon([at(at(c, along, a*hl), v, b*hw) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


class Plot:
    def __init__(self, ctx):
        self.ctx = ctx
        self.key = ctx.key
        self.gates, self.items, self.rects = [], [], []
        self.front = self.garage = 0
        self.lobby = self.mouth = 0
        self.style = 0
        self.flags = 0
        self.keep = []          # polygons that nothing else may overlap: the drive, the path, the pool
        self.drive = []
        self.path_from = (0.0, 0.0)
        self.aisle = None
        self.soft = []

    def hash(self, salt):
        return (self.key*2654435761 + salt*40503) % 4294967291

    def rect(self, kind, c, along, hl, hw):
        self.rects.append((kind, c, angle_of(along), hl, hw))

    def item(self, kind, c, face, a=0.0, b=0.0):
        self.items.append((kind, c, angle_of(face), a, b))


def fit(ctx):
    """Lays out the plot's gates, drive and garden. None if the tower can't be given a way in."""
    if ctx.poly is None:
        return None
    pl = Plot(ctx)
    poly, foot = ctx.poly, ctx.foot
    pts, kinds = ctx.ring()
    pl.ring, pl.kinds = pts, kinds
    n = len(pts)
    edges = [(pts[i], pts[(i+1) % n], kinds[i]) for i in range(n)]
    street = [(i, a, b) for i, (a, b, k) in enumerate(edges) if k == STREET and math.dist(a, b) >= 2.4]
    if not street:
        return None
    fc = list(foot.exterior.coords)[:-1]
    nf = len(fc)
    inner = poly.buffer(-WALL_GAP).difference(ctx.alley)
    room = poly.buffer(-0.05).difference(ctx.alley)
    tower_walls = foot.buffer(0.1)
    # The lobby's wall and the pedestrian gate: the way in is the shortest straight line from a wall's middle out to a street fence, kept
    # square to both.
    best = None
    for fe in range(nf):
        a, b = fc[fe], fc[(fe+1) % nf]
        length = math.dist(a, b)
        if length < 8:
            continue
        o = out_of(a, b)
        d = unit(a, b)
        L = at(at(a, d, length/2), o, 0.05)
        for si, ea, eb in street:
            el = math.dist(ea, eb)
            ed = unit(ea, eb)
            eo = out_of(ea, eb)
            mg = min(1.8, el/2-.5)
            s = mg
            while s <= el-mg:
                G = at(ea, ed, s)
                v = (G[0]-L[0], G[1]-L[1])
                dist = math.hypot(*v)
                if dist > 2.4:
                    cos_w = (v[0]*o[0]+v[1]*o[1])/dist
                    cos_g = (v[0]*eo[0]+v[1]*eo[1])/dist
                    if cos_w > .6 and cos_g > .5:
                        line = LineString([at(L, o, .3), G])
                        if room.buffer(.1).contains(line) and line.intersection(foot).is_empty:
                            cost = dist+25*(1-cos_w)+15*(1-cos_g)-.2*min(el, 25)-.35*min(length, 40)
                            if best is None or cost < best[0]:
                                best = (cost, fe, L, G, si, s, ed, eo, length)
                s += .5
    if best is None:
        return None
    _, fe, L, G, gi, gs, ged, geo, flen = best
    pl.front = fe
    pl.path_from = L
    a, b = fc[fe], fc[(fe+1) % nf]
    pl.lobby = math.dist(a, L)*1.0
    pl.gates.append((PEDESTRIAN, G, geo, 1.3))
    # The path from the gate to the steps, and a forecourt along the wall.
    wd = unit(a, b)
    wo = out_of(a, b)
    pathline = LineString([at(L, wo, .1), G])
    pl.keep.append(pathline.buffer(1.0))
    mid = ((L[0]+G[0])/2, (L[1]+G[1])/2)
    pl.rect(R_PATH, mid, unit(L, G), math.dist(L, G)/2, .8)
    # A forecourt along the wall as big as the plot allows.
    for hl, hw in ((min(flen*.45, 6.0), 2.3), (4.0, 2.0), (3.0, 1.6), (2.2, 1.2)):
        deck = oriented(at(L, wo, hw), wd, hl, hw)
        if room.buffer(-.2).contains(deck) and deck.intersection(foot.buffer(.05)).area < .01:
            pl.rect(R_DECK, at(L, wo, hw), wd, hl, hw)
            pl.keep.append(deck)
            break
    # The garage: a mouth in another wall, and a vehicle gate with a drive to it that crosses nothing else.
    fp = [(fe, pl.lobby)]
    drive_best = None
    for ge in range(nf):
        if ge == fe:
            continue
        a2, b2 = fc[ge], fc[(ge+1) % nf]
        glen = math.dist(a2, b2)
        if glen < 7:
            continue
        gd, go = unit(a2, b2), out_of(a2, b2)
        for frac, D in [(f, d) for d in (7.8, 6.6) for f in (.4, .6)]:
            M = at(a2, gd, glen*frac)
            mouth_w = min(glen*.45, 4.4)
            # Room to turn in front of it: an apron as deep as the aisle that runs along the wall.
            apron = oriented(at(M, go, D/2), gd, mouth_w/2+1.5, D/2)
            if not room.contains(apron.buffer(-.01)) or not apron.buffer(-.02).intersection(foot).is_empty:
                continue
            Q = at(M, go, D)
            open_area = room.difference(foot.buffer(.3)).intersection(Point(Q).buffer(24)).area
            for si, ea, eb in street:
                el = math.dist(ea, eb)
                ed = unit(ea, eb)
                eo = out_of(ea, eb)
                mg = min(2.4, el/2-.5)
                s = mg
                while s <= el-mg:
                    V = at(ea, ed, s)
                    if si == gi and abs(s-gs) < 5.0:
                        s += .5
                        continue
                    P1 = at(V, eo, -3.2)
                    path = LineString([at(V, eo, -1.9), P1, Q])
                    if room.contains(path.buffer(1.7).buffer(-.01)) and path.buffer(1.5).intersection(foot).is_empty and not path.buffer(1.5).intersects(pathline.buffer(.8)):
                        bend = 0 if abs((Q[0]-P1[0])*ed[0]+(Q[1]-P1[1])*ed[1]) < 1 else 1
                        cost = path.length+9*bend+(0 if si == gi else 6)-min(open_area/60, 30)
                        if drive_best is None or cost < drive_best[0]:
                            drive_best = (cost-(5 if D > 7 else 0), ge, frac, M, go, gd, glen, mouth_w, V, si, s, ed, eo, P1, Q, apron, D)
                    s += .75
    if drive_best is None:
        # No way for a car: the garage wall is the back one and there is no mouth in it (the engine reads 655.35 m as none).
        pl.garage = (fe+nf//2) % nf
        pl.mouth = 655.35
    if drive_best is not None:
        _, ge, frac, M, go, gd, glen, mouth_w, V, vi, vs, ved, veo, P1, Q, apron, D = drive_best
        pl.aisle = (M, go, gd, mouth_w, D)
        pl.garage = ge
        pl.mouth = glen*frac
        pl.gates.append((VEHICLE, V, veo, 3.5))
        pl.drive = [V, P1, Q]
        for j, (u, v) in enumerate(((V, P1), (P1, Q))):
            # The first stretch starts at the gate, not beyond it; each turns 1.7 m past the corner so that the two meet square.
            d = unit(u, v)
            lo, hi = (0.0, math.dist(u, v)+1.7) if j == 0 else (-1.7, math.dist(u, v))
            pl.rect(R_DRIVE, at(u, d, (lo+hi)/2), d, (hi-lo)/2, 1.7)
        pl.rect(R_DRIVE, at(M, go, D/2), gd, mouth_w/2+1.5, D/2)
        pl.soft = [LineString(pl.drive).buffer(1.7), apron]
        pl.keep.extend(pl.soft)
    # The engine insets a footprint 3.2 m for the recessed storey only if it is convex with walls of at least 11 m.
    fcs = list(foot.exterior.coords)
    edge_min = min(math.dist(fcs[i], fcs[i+1]) for i in range(len(fcs)-1))
    roomy = foot.convex_hull.area < foot.area*1.01 and edge_min >= 11.0
    if ctx.floors >= 8 and roomy and pl.hash(77) % 2 == 0:
        # Open columns under the first floor: the lobby stands back behind them, and the path goes in under the slab.
        pl.flags |= 1
        pl.rect(R_PATH, at(L, wo, -1.7), wo, 1.8, .8)
    garden(pl, inner, foot, fc, street, edges)
    return pl


def free_of(pl, shape, foot, clear=1.0, bays=True):
    """Whether `shape` keeps off the footprint, the way in, the drive and the pool, and off the bays laid so far."""
    if shape.intersection(foot.buffer(clear)).area > .01:
        return False
    if any(shape.intersection(k).area > .01 for k in pl.keep):
        return False
    return not bays or all(shape.intersection(b).area < .01 for b in pl.bay_shapes)


def garden(pl, inner, foot, fc, street, edges):
    ctx = pl.ctx
    pl.bay_shapes = []
    # Where gates and the guardhouse stand along the street fence, in metres along each edge: nothing is planted there.
    zones = {}
    def zone(i, s0, s1):
        zones.setdefault(i, []).append((s0, s1))
    for k, G, eo, w in pl.gates:
        for i, (a, b, kind) in enumerate(edges):
            if kind != STREET:
                continue
            ed = unit(a, b)
            rel = (G[0]-a[0], G[1]-a[1])
            s = rel[0]*ed[0]+rel[1]*ed[1]
            off = abs(rel[0]*ed[1]-rel[1]*ed[0])
            if 0 <= s <= math.dist(a, b) and off < .3:
                zone(i, s-w/2-.5, s+w/2+.5)
    # The guardhouse beside the vehicle gate, inside the fence.
    veh = [g for g in pl.gates if g[0] == VEHICLE]
    ped = [g for g in pl.gates if g[0] == PEDESTRIAN]
    if veh:
        _, V, veo, _ = veh[0]
        ved = (-veo[1], veo[0])
        best = None
        for side in (-1, 1):
            for dist in (3.5, 4.2):
                c = at(at(V, ved, side*dist), veo, -1.65)
                box_ = oriented(c, ved, 1.1, 1.1)
                if inner.contains(box_) and free_of(pl, box_.buffer(.4), foot, 1.5, False):
                    # Towards the pedestrian gate if it is on the same stretch: the guard sees both.
                    d = math.dist(c, ped[0][1])
                    if best is None or d < best[0]:
                        best = (d, c, box_, side)
        if best:
            _, c, box_, side = best
            pl.item(GUARDHOUSE, c, veo, 2.2, 2.2)
            pl.keep.append(box_.buffer(.5))
        # Bins in a shelter on the other side of the vehicle gate, with a service door in the fence beside it.
        for side in (1, -1):
            c = at(at(V, ved, side*(3.6 if best is None or side != best[3] else 99)), veo, -1.3)
            sh_ = oriented(c, ved, 1.1, .8)
            door = at(V, ved, side*3.6)
            if inner.contains(sh_.buffer(.2)) and free_of(pl, sh_.buffer(.4), foot, 1.5, False) and ctx.poly.exterior.distance(Point(door)) < .25 and all(ctx.poly.exterior.distance(Point(at(door, ved, f))) < .3 for f in (-.5, .5)):
                pl.item(SHELTER, c, veo, 2.2, 1.6)
                for j in (-.55, 0, .55):
                    pl.item(BIN, at(at(c, ved, j), veo, .9), veo, 0, 0)
                pl.keep.append(sh_.buffer(.6))
                pl.gates.append((SERVICE, at(door, veo, 0), veo, 1.0))
                break
        # Bays along the drive, then a car park along the garage wall: an aisle with a row of bays each side.
        flats = ctx.floors*4
        target = max(12, min(30, flats//3))
        drive = LineString(pl.drive)
        def bay(ctr, nrm, d, sgn, ps=None):
            shape = oriented(ctr, nrm, 2.6, 1.25)
            if len(pl.bay_shapes) < target and inner.contains(shape) and free_of(pl, shape, foot, .4):
                pl.bay_shapes.append(shape)
                pl.rect(R_BAY, ctr, nrm, 2.6, 1.25)
                pl.rect(R_LINE, at(ctr, d, 1.25), nrm, 2.6, .05)
                pl.rect(R_LINE, at(ctr, d, -1.25), nrm, 2.6, .05)
                if pl.hash(len(pl.bay_shapes)) % 5 < 3:
                    pl.item(CAR, ctr, at((0, 0), nrm, -sgn), pl.hash(len(pl.bay_shapes)+9) % 7)
                return True
            return False
        if pl.aisle:
            M, go, gd, mouth_w, D = pl.aisle
            centre = at(M, go, D)
            for direction in (1, -1):
                k = 0
                while k < 14:
                    c = at(centre, gd, direction*(mouth_w/2+1.5+1.25+2.5*k) if False else direction*(2.5*k))
                    piece = oriented(c, gd, 1.25+.01, 2.75)
                    if direction == -1 and k == 0:
                        k += 1
                        continue
                    if not (inner.contains(piece) and piece.intersection(foot.buffer(.3)).area < .01 and all(piece.intersection(q).area < .01 for q in pl.keep if not any(q is z for z in pl.soft))):
                        break
                    pl.rect(R_DRIVE, c, gd, 1.26, 2.75)
                    pl.aisle_shapes = getattr(pl, "aisle_shapes", []) + [piece]
                    for sgn in (1, -1):
                        if sgn == -1 and D < 7:
                            continue
                        ctr = at(c, go, sgn*5.25)
                        # Not in front of the garage mouth.
                        if sgn == -1 and abs((ctr[0]-M[0])*gd[0]+(ctr[1]-M[1])*gd[1]) < mouth_w/2+1.0:
                            continue
                        bay(ctr, go, gd, -sgn)
                    k += 1
            for sh_ in getattr(pl, "aisle_shapes", []):
                pl.keep.append(sh_)
        for t in [6.0+2.6*k for k in range(int((drive.length-6.0)/2.6)+1)]:
            if t > drive.length-.3:
                break
            c = drive.interpolate(t)
            c2 = drive.interpolate(min(t+.5, drive.length))
            c1 = drive.interpolate(max(t-.5, 0))
            d = unit((c1.x, c1.y), (c2.x, c2.y))
            nrm = (-d[1], d[0])
            for sgn in (-1, 1):
                bay(at((c.x, c.y), nrm, sgn*(1.7+2.6)), nrm, d, sgn)
    # Planting.
    lobby_zone = pl.keep[0]
    palms = 0
    for i, (a, b, kind) in enumerate(edges):
        length = math.dist(a, b)
        if kind != STREET or length < 4:
            continue
        ed = unit(a, b)
        eo = out_of(a, b)
        cuts = sorted(zones.get(i, []))
        s = .8
        spans = []
        for c0, c1 in cuts + [(length+1, length+2)]:
            if c0-.3 > s+2:
                spans.append((s, c0-.3))
            s = max(s, c1+.3)
        for s0, s1 in spans:
            ctr = at(at(a, ed, (s0+s1)/2), eo, -1.15)
            shape = oriented(ctr, ed, (s1-s0)/2, .6)
            if inner.contains(shape) and free_of(pl, shape, foot, 1.0):
                pl.rect(R_BED, ctr, ed, (s1-s0)/2, .6)
                for k in range(int((s1-s0)//2.4)+1):
                    q = at(at(a, ed, s0+1.0+2.4*k), eo, -1.15)
                    if s0+1.0+2.4*k < s1-.3:
                        pl.item(SHRUB, q, eo, pl.hash(k+i) % 3, 0)
        # Royal palms inside the fence, in a row.
        step = 9.0
        s = 3.0+pl.hash(i) % 4
        while s < length-3:
            q = at(at(a, ed, s), eo, -3.0)
            if inner.contains(Point(q).buffer(1.2)) and free_of(pl, Point(q).buffer(1.5), foot, 2.0) and all(not (c0-1.5 < s < c1+1.5) for c0, c1 in cuts) and palms < 12:
                pl.item(PALM, q, eo, pl.hash(s*10) % 5, 0)
                palms += 1
            s += step
    # Beds each side of the path to the door, with a palm in each.
    ped_g = ped[0][1]
    L = pl.path_from
    pd = unit(ped_g, L)
    pn = (-pd[1], pd[0])
    dist = math.dist(ped_g, L)
    for sgn in (-1, 1):
        for t0 in (dist*.25, ):
            c = at(at(ped_g, pd, t0+1.2), pn, sgn*2.3)
            shape = oriented(c, pd, 1.2, 1.0)
            if inner.contains(shape) and free_of(pl, shape, foot, .8):
                pl.rect(R_BED, c, pd, 1.2, 1.0)
                pl.item(PALM, c, pd, 1, 0)
                pl.item(SHRUB, at(c, pd, .6), pd, 2, 0)
        c = at(at(L, pd, -1.0), pn, sgn*5.5)
        shape = oriented(c, pn, 1.4, 1.0)
        if inner.contains(shape) and free_of(pl, shape, foot, .7):
            pl.rect(R_BED, c, pn, 1.4, 1.0)
            pl.item(SHRUB, c, pd, 0, 0)
    pool_and_play(pl, inner, foot)


def pool_and_play(pl, inner, foot):
    """A small pool, or failing that a playground, on a plot with room to spare."""
    free = inner.difference(foot.buffer(3.0))
    for k in pl.keep:
        free = free.difference(k.buffer(1.2))
    for b in pl.bay_shapes:
        free = free.difference(b.buffer(.8))
    area = free.area
    if area < 700:
        return
    along = unit(*[tuple(foot.minimum_rotated_rectangle.exterior.coords)[i] for i in (0, 1)])
    inner_edge = inner.boundary
    lobby = pl.path_from
    best = None
    x0, z0, x1, z1 = free.bounds
    sizes = [("pool", 6.6, 3.2), ("play", 3.6, 3.6)]
    placed = []
    for name, hl, hw in sizes:
        if name == "play" and "pool" in [p[0] for p in placed] and area < 2500:
            continue
        best = None
        gx = x0
        while gx < x1:
            gz = z0
            while gz < z1:
                for al in (along, (-along[1], along[0])):
                    c = (gx, gz)
                    shape = oriented(c, al, hl, hw)
                    margin = 1.4 if name == "pool" else 0.0
                    if free.buffer(-.01).contains(oriented(c, al, hl+margin, hw+margin)) and all(shape.distance(q) > 1.5 for _, q, *_ in placed):
                        near_foot = shape.distance(foot)
                        edge = shape.distance(inner_edge)
                        cost = abs(near_foot-6)+max(0, 9-edge)*.8+max(0, 12-math.dist(c, lobby))*.5+(3 if name == "play" else 0)
                        if best is None or cost < best[0]:
                            best = (cost, c, al, shape)
                gz += 2.0
            gx += 2.0
        if best:
            _, c, al, shape = best
            placed.append((name, shape, c, al, hl, hw))
            pl.keep.append(shape.buffer(1.0))
            if name == "pool":
                pl.flags |= 2
                pl.rect(R_DECK, c, al, hl+1.4, hw+1.4)
                pl.rect(R_WATER, c, al, hl, hw)
                pl.item(POOL, c, al, hl*2, hw*2)
                for sgn in (-1, 1):
                    pl.item(BENCH, at(at(c, (-al[1], al[0]), sgn*(hw+.9)), al, -2), (-al[1]*-sgn, al[0]*-sgn), 0, 0)
            else:
                pl.flags |= 4
                pl.rect(R_SAND, c, al, hl, hw)
                pl.item(PLAY, c, al, hl*2, hw*2)


def style_of(plot):
    h = plot.hash(5) % 100
    if plot.ctx.floors >= 14:
        return GLASS if h < 45 else HEDGE if h < 70 else RAILING_STEEL if h < 90 else CREEPER
    return (RAILING_STEEL if h < 35 else RAILING_ALUMINIUM if h < 60 else HEDGE if h < 80 else CREEPER if h < 95 else GLASS)


def encode(plots):
    """The bytes of condos.bin for these plots, in the order of their keys."""
    out = bytearray(b"CND1")
    out += struct.pack("<HHI", VERSION, 0, len(plots))
    for pl in plots:
        ox, oz = round(pl.ctx.foot.centroid.x*100), round(pl.ctx.foot.centroid.y*100)
        pl.style = style_of(pl)
        rel = lambda p: (round(p[0]*100)-ox, round(p[1]*100)-oz)
        ang = lambda a: round(a*1e4) % 62832
        out += struct.pack("<Iii", pl.key, ox, oz)
        out += struct.pack("<BBBBHH", pl.style, pl.flags, pl.front, pl.garage, round(pl.lobby*100), round(pl.mouth*100))
        out += struct.pack("<HHHH", len(pl.ring), len(pl.gates), len(pl.items), len(pl.rects))
        for p in pl.ring:
            out += struct.pack("<hh", *rel(p))
        out += bytes(pl.kinds)
        for kind, G, eo, w in pl.gates:
            out += struct.pack("<Bhh", kind, *rel(G)) + struct.pack("<HH", ang(angle_of(eo)), round(w*100))
        for kind, c, a, p, q in pl.items:
            out += struct.pack("<Bhh", kind, *rel(c)) + struct.pack("<HHH", ang(a), round(p*100) % 65536, round(q*100) % 65536)
        for kind, c, a, hl, hw in pl.rects:
            out += struct.pack("<Bhh", kind, *rel(c)) + struct.pack("<HHH", ang(a), round(hl*100), round(hw*100))
    return bytes(out)


def encode_dicts(plots):
    """`encode` for what `decode` gives back (for the round-trip test): the same bytes up to the origin each plot is written round."""
    class P:
        pass
    out = []
    for d in plots:
        pl = P()
        pl.ctx = P()
        pl.ctx.foot = Polygon(d["ring"])
        pl.ctx.floors = 0
        pl.key, pl.flags, pl.front, pl.garage = d["key"], d["flags"], d["front"], d["garage"]
        pl.lobby, pl.mouth, pl.ring, pl.kinds = d["lobby"], d["mouth"], d["ring"], d["kinds"]
        pl.gates = [(k, c, (math.cos(a), math.sin(a)), w) for k, c, a, w in d["gates"]]
        pl.items, pl.rects = d["items"], d["rects"]
        pl.style = d["style"]
        pl.hash = lambda salt: 1
        out.append(pl)
    saved = globals()["style_of"]
    globals()["style_of"] = lambda pl: pl.style
    try:
        return encode(out)
    finally:
        globals()["style_of"] = saved


def decode(data):
    """The plots of a condos.bin as dictionaries, with world metres: for tests and pictures."""
    assert data[:4] == b"CND1"
    version, _, n = struct.unpack_from("<HHI", data, 4)
    assert version == VERSION
    i = 12
    plots = []
    for _ in range(n):
        key, ox, oz = struct.unpack_from("<Iii", data, i)
        style, flags, front, garage, lobby, mouth = struct.unpack_from("<BBBBHH", data, i+12)
        np_, ng, ni, nr = struct.unpack_from("<HHHH", data, i+20)
        i += 28
        w = lambda x, z: ((ox+x)*.01, (oz+z)*.01)
        ring = [w(*struct.unpack_from("<hh", data, i+4*k)) for k in range(np_)]
        i += 4*np_
        kinds = list(data[i:i+np_])
        i += np_
        gates = []
        for _ in range(ng):
            k, x, z, a, wd = struct.unpack_from("<BhhHH", data, i)
            gates.append((k, w(x, z), a*1e-4, wd*.01))
            i += 9
        items = []
        for _ in range(ni):
            k, x, z, a, p, q = struct.unpack_from("<BhhHHH", data, i)
            items.append((k, w(x, z), a*1e-4, p*.01, q*.01))
            i += 11
        rects = []
        for _ in range(nr):
            k, x, z, a, hl, hw = struct.unpack_from("<BhhHHH", data, i)
            rects.append((k, w(x, z), a*1e-4, hl*.01, hw*.01))
            i += 11
        plots.append(dict(key=key, style=style, flags=flags, front=front, garage=garage, lobby=lobby*.01, mouth=mouth*.01,
                          ring=ring, kinds=kinds, gates=gates, items=items, rects=rects))
    assert i == len(data)
    return plots


def build(source=None, keys=None, parks=None, out=None, jobs=1, near=None):
    box = None if near is None else (near[0]-near[2]-300, near[1]-near[2]-300, near[0]+near[2]+300, near[1]+near[2]+300)
    world = World(parks=parks, near=box)
    plots = []
    for idx, key in enumerate(world.keys):
        row = world.rows[idx]
        if row[1] != 0 or row[2] <= 3 or (keys and key not in keys):
            continue
        if near is not None and world.polys[idx].centroid.distance(Point(near[0], near[1])) > near[2]:
            continue
        pl = fit(Ctx(world, idx))
        if pl is not None:
            plots.append(pl)
    return plots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source")
    ap.add_argument("--keys")
    ap.add_argument("--out", default=str(city.WORLD/"condos.bin"))
    ap.add_argument("--parks")
    ap.add_argument("--near", help="X,Z,R: only towers whose middle is within R metres of the world point X,Z")
    a = ap.parse_args()
    keys = {int(k) for k in a.keys.split(",")} if a.keys else None
    near = tuple(float(v) for v in a.near.split(",")) if a.near else None
    plots = build(a.source, keys, near=near)
    data = encode(plots)
    Path(a.out).write_bytes(data)
    print(len(plots), "plots", len(data), "bytes")


if __name__ == "__main__":
    main()
