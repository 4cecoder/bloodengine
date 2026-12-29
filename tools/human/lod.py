"""Makes simpler bodies from the body with toes: about 12,000 and 3,000 vertices, for people who are far away.

usage: lod.py gnm_body.npz base.obj out.belod [--levels=12000,3000] [--measure]

Edges are collapsed in the order of a quadric error (Garland and Heckbert, "Surface Simplification Using Quadric Error
Metrics", 1997), with penalty planes along edges that must stay (where materials, lips or the mouth meet, and the rim of any
hole), and a collapse that moves one end onto the other: no new vertices are made. The simpler body is then a subset of the
full body's vertices. That is what lets every person have every level in their own shape: a person's level is the same
vertices of their own full shape, and the identity basis, expression basis and skinning weights of a vertex carry over as
they are. The weights are written out for each level all the same, so a level can be drawn without the full model.
Meshoptimizer's method (collapse to an endpoint, lock what must stay, refuse flips) was followed; none of its code is used.
Needs only numpy.

The file (little-endian): "BELOD001", the number of levels, then for each level: vertices, triangles, the triangles in each of
the model's 7 materials (as `convert.py` orders them), the vertices kept (indices into the full body), the triangles (3
indices each, into the vertices kept, by material), 8 skin joints and 8 weights for each vertex, and the error against the
full body in millimetres: the largest, the mean and the 99.9th percentile, of the full body's vertices from this level's
surface, then the largest of this level's surface from the full body's. They are 0 unless `--measure` is given, which
takes a few minutes: it checks the average body and two made-up people.
"""

import heapq
import math
import sys

import numpy as np

from convert import MATERIALS
from feet import give_feet
from hands import ease_hands

MAGIC = b"BELOD001"
INFLUENCES = 8
# The weight of the penalty planes along edges that must stay, over a triangle's own: large, so they go last.
FEATURE = 200.0
# A collapse that turns a triangle's normal by more than this (cosine) is refused.
FLIP = 0.3
# Eyes are collapsed this many times less willingly: they are small and people look at them.
EYE_LOCK = 300.0


def triangle_materials(data):
    """Which of the model's materials each triangle is in, as convert.py works it out."""
    groups = dict(zip(map(str, data["vertex_group_names"]), data["vertex_groups"] > 1e-4))
    triangles = data["triangles"]
    material = np.full(len(triangles), -1)
    for i, (both, wanted) in enumerate(MATERIALS):
        inside = both.reduce([groups[name] for name in wanted])[triangles].all(axis=1)
        material[inside] = i
    if (material == -1).any():
        raise ValueError("a triangle is in no material")
    return material, groups


def triangle_class(data, material, groups):
    """What a triangle is, for telling where one kind meets another: its material, and whether it is all lip or all inside the
    mouth."""
    tri = data["triangles"]
    lips = groups["upper_lip"] | groups["lower_lip"]
    mouth = groups["mouth_sock"]
    return material * 4 + lips[tri].all(axis=1) * 1 + mouth[tri].all(axis=1) * 2


def quadrics(points, tris, klass):
    """A quadric for each vertex, as the 10 numbers of a symmetric 4 by 4 matrix: the squared distances to the planes of its
    triangles (weighted by area), and to planes standing on the edges that must stay."""
    q = np.zeros((len(points), 10))
    p0, p1, p2 = points[tris[:, 0]], points[tris[:, 1]], points[tris[:, 2]]
    cross = np.cross(p1 - p0, p2 - p0)
    area2 = np.linalg.norm(cross, axis=1)
    ok = area2 > 1e-14
    n = np.zeros_like(cross)
    n[ok] = cross[ok] / area2[ok, None]
    d = -(n * p0).sum(1)
    add_plane(q, tris, n, d, area2 / 2)
    # Edges with one triangle, or two of different kinds.
    edges = np.sort(np.stack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], 1).reshape(-1, 2), 1)
    owner = np.repeat(np.arange(len(tris)), 3)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, owner = edges[order], owner[order]
    same = (edges[1:] == edges[:-1]).all(1)
    first = np.concatenate([[True], ~same])
    last = np.concatenate([~same, [True]])
    single = first & last
    pair_a = np.flatnonzero(same)
    differ = klass[owner[pair_a]] != klass[owner[pair_a + 1]]
    feature = [(edges[single], owner[single])]
    feature.append((edges[pair_a[differ]], owner[pair_a[differ]]))
    feature.append((edges[pair_a[differ]], owner[pair_a[differ] + 1]))
    for e, t in feature:
        if len(e) == 0:
            continue
        along = points[e[:, 1]] - points[e[:, 0]]
        length = np.linalg.norm(along, axis=1)
        side = np.cross(along, n[t])
        norm = np.linalg.norm(side, axis=1)
        good = norm > 1e-14
        side[good] /= norm[good, None]
        dd = -(side * points[e[:, 0]]).sum(1)
        add_plane(q, e, side, dd, FEATURE * length * length / 2)
    return q


def add_plane(q, vertices, n, d, weight):
    """Adds the planes (normal n, offset d), each with its weight, to the quadrics of the vertices they belong to."""
    coeff = np.stack([n[:, 0] * n[:, 0], n[:, 0] * n[:, 1], n[:, 0] * n[:, 2], n[:, 0] * d, n[:, 1] * n[:, 1],
                      n[:, 1] * n[:, 2], n[:, 1] * d, n[:, 2] * n[:, 2], n[:, 2] * d, d * d], 1) * weight[:, None]
    for k in range(vertices.shape[1]):
        np.add.at(q, vertices[:, k], coeff)


def error_of(q, p):
    x, y, z = p
    return (q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z
            + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9])


class Mesh:
    """Triangles that lose vertices one edge at a time."""

    def __init__(self, points, tris, klass, lock):
        self.p = [tuple(map(float, x)) for x in points]
        self.tris = [list(map(int, t)) for t in tris]
        self.alive_tri = [True] * len(tris)
        self.q = quadrics(points, tris, klass).tolist()
        self.lock = lock
        n = len(points)
        self.vt = [set() for _ in range(n)]
        for t, tri in enumerate(self.tris):
            for v in tri:
                self.vt[v].add(t)
        self.nbr = [set() for _ in range(n)]
        for v in range(n):
            self.recompute(v)
        # Which kinds of triangle meet at each vertex.
        self.kinds = [0] * n
        for t, tri in enumerate(self.tris):
            for v in tri:
                self.kinds[v] |= 1 << int(klass[t] % 62)
        self.version = [0] * n
        self.vertices = sum(1 for v in range(n) if self.vt[v])

    def recompute(self, v):
        s = set()
        for t in self.vt[v]:
            s.update(self.tris[t])
        s.discard(v)
        self.nbr[v] = s

    def cost(self, a, b):
        """What removing b onto a costs."""
        qa, qb = self.q[a], self.q[b]
        return error_of([x + y for x, y in zip(qa, qb)], self.p[a]) * max(self.lock[a], self.lock[b])

    def normal(self, t, move=None):
        i, j, k = self.tris[t]
        if move is not None:
            i, j, k = (move[1] if x == move[0] else x for x in (i, j, k))
        a, b, c = self.p[i], self.p[j], self.p[k]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])

    def legal(self, a, b, flip):
        """Whether b can be removed onto a without breaking the surface: only vertices that stand for more kinds of triangle
        than a does stay, the two share only the corners of the triangles they share, and no triangle turns over."""
        if self.kinds[b] & ~self.kinds[a]:
            return False
        shared = self.vt[a] & self.vt[b]
        if not shared or len(shared) > 2:
            return False
        apex = set()
        for t in shared:
            apex.update(self.tris[t])
        apex.discard(a)
        apex.discard(b)
        if (self.nbr[a] & self.nbr[b]) != apex:
            return False
        for t in self.vt[b] - shared:
            n0 = self.normal(t)
            n1 = self.normal(t, (b, a))
            l0 = math.sqrt(n0[0] ** 2 + n0[1] ** 2 + n0[2] ** 2)
            l1 = math.sqrt(n1[0] ** 2 + n1[1] ** 2 + n1[2] ** 2)
            if l0 < 1e-18:
                continue
            if l1 < 1e-12 or (n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]) / (l0 * l1) < flip:
                return False
        return True

    def collapse(self, a, b):
        shared = self.vt[a] & self.vt[b]
        for t in shared:
            self.alive_tri[t] = False
            for v in self.tris[t]:
                self.vt[v].discard(t)
        for t in list(self.vt[b]):
            self.tris[t] = [a if x == b else x for x in self.tris[t]]
            self.vt[a].add(t)
        self.vt[b] = set()
        self.q[a] = [x + y for x, y in zip(self.q[a], self.q[b])]
        old = self.nbr[b]
        self.nbr[b] = set()
        for v in {a} | old | self.nbr[a]:
            if v != b:
                self.recompute(v)
        self.version[a] += 1
        self.version[b] += 1
        self.vertices -= 1

    def reduce(self, target, flip=FLIP):
        heap = []
        for a in range(len(self.p)):
            for b in self.nbr[a]:
                heap.append((self.cost(a, b), a, b, self.version[a], self.version[b]))
        heapq.heapify(heap)
        while self.vertices > target and heap:
            cost, a, b, va, vb = heapq.heappop(heap)
            if va != self.version[a] or vb != self.version[b] or not self.vt[a] or not self.vt[b]:
                continue
            if b not in self.nbr[a] or not self.legal(a, b, flip):
                continue
            self.collapse(a, b)
            for n in self.nbr[a]:
                heapq.heappush(heap, (self.cost(a, n), a, n, self.version[a], self.version[n]))
                heapq.heappush(heap, (self.cost(n, a), n, a, self.version[n], self.version[a]))
        return self.vertices


def simplify(points, tris, klass, lock, target):
    """The triangles (still on the old vertex numbers) of the surface with about `target` vertices."""
    mesh = Mesh(points, tris, klass, lock)
    left = mesh.reduce(target)
    # Some collapses were refused for a triangle turning over; with the rest done, allow a little more.
    for flip in (0.0, -0.5):
        if left <= target:
            break
        left = mesh.reduce(target, flip)
    alive = [t for t in range(len(mesh.tris)) if mesh.alive_tri[t] and len(set(mesh.tris[t])) == 3]
    return np.array([mesh.tris[t] for t in alive]), np.array(alive)


# ---- how far a simpler surface is from the full one ----

def closest_squared(p, a, b, c):
    """Squared distance from each point p (n, 3) to its own triangle abc (n, 3 each). Ericson, Real-Time Collision Detection,
    5.1.5."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    vc, vb, va = d1 * d4 - d3 * d2, d5 * d2 - d1 * d6, d3 * d6 - d5 * d4
    with np.errstate(all="ignore"):
        denom = va + vb + vc
        v = np.where(denom != 0, vb / denom, 0.0)
        w = np.where(denom != 0, vc / denom, 0.0)
        t_ab = d1 / (d1 - d3)
        t_ac = d2 / (d2 - d6)
        t_bc = (d4 - d3) / ((d4 - d3) + (d5 - d6))
    out_a = (d1 <= 0) & (d2 <= 0)
    out_b = (d3 >= 0) & (d4 <= d3)
    out_c = (d6 >= 0) & (d5 <= d6)
    on_ab = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    on_ac = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    on_bc = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    u = 1 - v - w
    for sel, (uu, vv, ww) in [(on_bc, (0.0, 1 - t_bc, t_bc)), (on_ac, (1 - t_ac, 0.0, t_ac)), (on_ab, (1 - t_ab, t_ab, 0.0)),
                              (out_c, (0.0, 0.0, 1.0)), (out_b, (0.0, 1.0, 0.0)), (out_a, (1.0, 0.0, 0.0))]:
        u = np.where(sel, uu, u)
        v = np.where(sel, vv, v)
        w = np.where(sel, ww, w)
    q = a * u[:, None] + b * v[:, None] + c * w[:, None]
    return ((p - q) ** 2).sum(1)


class Surface:
    """Triangles listed by the cell of a grid they are near (in it, or next to it), so that every triangle within a cell's
    width of a point is in the list of the cell the point is in."""

    def __init__(self, points, tris):
        self.points, self.tris = points, tris
        self.grids = {}

    def grid(self, cell):
        if cell in self.grids:
            return self.grids[cell]
        a, b, c = (self.points[self.tris[:, k]] for k in range(3))
        lo = np.minimum(np.minimum(a, b), c)
        hi = np.maximum(np.maximum(a, b), c)
        origin = lo.min(0) - 2 * cell
        low = np.floor((lo - origin) / cell).astype(np.int64) - 1
        high = np.floor((hi - origin) / cell).astype(np.int64) + 1
        size = np.floor((hi.max(0) - origin) / cell).astype(np.int64) + 4
        keys, owner = [], []
        span = (high - low).max(0)
        for i in range(span[0] + 1):
            for j in range(span[1] + 1):
                for k in range(span[2] + 1):
                    ok = (low[:, 0] + i <= high[:, 0]) & (low[:, 1] + j <= high[:, 1]) & (low[:, 2] + k <= high[:, 2])
                    t = np.flatnonzero(ok)
                    keys.append(((low[t, 0] + i) * size[1] + low[t, 1] + j) * size[2] + low[t, 2] + k)
                    owner.append(t)
        keys, owner = np.concatenate(keys), np.concatenate(owner)
        order = np.argsort(keys, kind="stable")
        keys, owner = keys[order], owner[order]
        unique, start = np.unique(keys, return_index=True)
        self.grids[cell] = (origin, size, unique, np.concatenate([start, [len(keys)]]), owner)
        return self.grids[cell]

    def distances(self, points):
        """How far each point is from the nearest triangle."""
        out = np.full(len(points), np.inf)
        todo = np.arange(len(points))
        a, b, c = (self.points[self.tris[:, k]] for k in range(3))
        for cell in (0.008, 0.05, 0.2, 1.0):
            if len(todo) == 0:
                break
            origin, size, unique, start, owner = self.grid(cell)
            p = points[todo]
            cells = np.floor((p - origin) / cell).astype(np.int64)
            key = (cells[:, 0] * size[1] + cells[:, 1]) * size[2] + cells[:, 2]
            at = np.searchsorted(unique, key)
            at[at == len(unique)] = 0
            has = unique[at] == key
            first = np.where(has, start[at], 0)
            count = np.where(has, start[at + 1] - start[at], 0)
            best = np.full(len(todo), np.inf)
            # Chunks of points, so that the pairs of a point and a triangle stay a few million.
            done = 0
            while done < len(todo):
                end = done + 1
                total = count[done]
                while end < len(todo) and total + count[end] < 3_000_000:
                    total += count[end]
                    end += 1
                n = count[done:end]
                if total > 0:
                    row = np.repeat(np.arange(done, end), n)
                    inner = np.arange(total) - np.repeat(np.cumsum(n) - n, n)
                    t = owner[first[row] + inner]
                    d = closest_squared(p[row], a[t], b[t], c[t])
                    cut = np.concatenate([[0], np.cumsum(n)[:-1]])
                    keep = n > 0
                    best[done:end][keep] = np.sqrt(np.minimum.reduceat(d, cut[keep]))
                done = end
            sure = best <= cell
            out[todo[sure]] = best[sure]
            todo = todo[~sure]
        out[todo] = np.inf
        return out


def samples(points, tris):
    """Points on triangles: the middle and the middle of each edge."""
    a, b, c = points[tris[:, 0]], points[tris[:, 1]], points[tris[:, 2]]
    m = (a + b + c) / 3
    return np.concatenate([m, (a + b) / 2, (b + c) / 2, (c + a) / 2])


def measure(full_tris, shape_points, tris):
    """The error of a level, in millimetres, for a person whose shape is `shape_points`: the full body's vertices from the
    level's surface (largest, mean, 99.9th percentile), and the level's surface from the full body's (largest)."""
    a = Surface(shape_points, tris).distances(shape_points[np.unique(full_tris)]) * 1000
    b = Surface(shape_points, full_tris).distances(samples(shape_points, tris)) * 1000
    return a.max(), a.mean(), np.percentile(a, 99.9), b.max()


def random_identity(data, rng, variety=0.8):
    """As `Model.random_identity`: normals of 12 uniform numbers, and the first of them mapped to limb lengths that go together."""
    names = len(data["identity_names"])
    out = (rng.random((names, 12)).sum(1) - 6.0) * variety
    s = len(data["skeletal_pca_mapping"])
    out[:s] = out[:s] @ data["skeletal_pca_mapping"]
    return out


# ---- the file ----

def build(data, targets, do_measure):
    material, groups = triangle_materials(data)
    klass = triangle_class(data, material, groups)
    # Nobody draws the inside of an eye, so it is left out.
    drawn = ~np.isin(material, [1, 3])
    tris_all = data["triangles"]
    tris = tris_all[drawn]
    mat = material[drawn]
    klass = klass[drawn]
    points = data["template_vertex_positions"].astype(np.float64)
    eyes = (groups["left_eye"] | groups["right_eye"]) & groups["eye_exteriors"]
    weights = data["deformation_rig/skinning_weights"] if "deformation_rig/skinning_weights" in data else data["skinning_weights"]
    influence = [np.flatnonzero(weights[:, v]) for v in range(weights.shape[1])]
    rng = np.random.default_rng(7)
    people = [None]
    if do_measure:
        basis = data["vertex_identity_basis"]
        for _ in range(2):
            coeff = random_identity(data, rng)
            people.append(points + np.tensordot(coeff, basis, axes=1))
    levels = []
    for target in targets:
        used = np.zeros(len(points), bool)
        used[tris] = True
        lock = np.where(eyes, EYE_LOCK, 1.0).tolist()
        new, which = simplify(points, tris, klass, lock, target)
        keep = np.unique(new)
        index = np.full(len(points), -1)
        index[keep] = np.arange(len(keep))
        local = index[new]
        order = np.argsort(mat[which], kind="stable")
        local, which = local[order], which[order]
        counts = np.bincount(mat[which], minlength=len(MATERIALS))
        joints = np.zeros((len(keep), INFLUENCES), "<u4")
        weight = np.zeros((len(keep), INFLUENCES), "<f4")
        for n, v in enumerate(keep):
            js = influence[v]
            joints[n, :len(js)] = js
            weight[n, :len(js)] = weights[js, v]
        error = (0.0, 0.0, 0.0, 0.0)
        if do_measure:
            results = [measure(tris, p if p is not None else points, new) for p in people]
            error = (max(r[0] for r in results), float(np.mean([r[1] for r in results])), max(r[2] for r in results), max(r[3] for r in results))
        print(f"{len(keep):6d} vertices, {len(local):6d} triangles; error mm: largest {error[0]:.2f}, mean {error[1]:.3f}, "
              f"99.9% {error[2]:.2f}; surface from body {error[3]:.2f}")
        levels.append((keep, local, counts, joints, weight, error))
    out = [MAGIC, np.uint32(len(levels)).tobytes()]
    for keep, local, counts, joints, weight, error in levels:
        out += [np.array([len(keep), len(local)], "<u4").tobytes(), counts.astype("<u4").tobytes(), keep.astype("<u4").tobytes(),
                local.astype("<u4").tobytes(), joints.tobytes(), weight.tobytes(), np.array(error, "<f4").tobytes()]
    return b"".join(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    if len(args) != 3:
        raise SystemExit(__doc__)
    targets = [12000, 3000]
    for f in flags:
        if f.startswith("--levels="):
            targets = [int(x) for x in f.split("=")[1].split(",")]
    with np.load(args[0], allow_pickle=False) as npz:
        data = ease_hands(give_feet({key: npz[key] for key in npz.files}, args[1]))
    result = build(data, targets, "--measure" in flags)
    with open(args[2], "wb") as out:
        out.write(result)
    print(f"{args[2]}: {len(result) / 1e6:.1f} MB")
