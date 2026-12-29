"""Shared vertical alignment and pad solver. Inputs in local plan metres."""

from pathlib import Path
import math
import struct
import numpy as np
from scipy import sparse, ndimage as nd
import clarabel as cb
import shapely as sh
from shapely import box, Polygon, LineString

ROOT = Path("assets/world")
LIMIT = {"city": 0.12, "hill": 0.25, "ambulance": 0.08, "garage": 0.08, "path": 0.05}
PITCH = 8
SHIFTS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def xy(w):
    return tuple(map(float, w.split(",")))


def fields(ws):
    return {
        s.split("=")[0]: float(s.split("=")[1])
        for s in ws
        if "=" in s and not s.startswith(("look=", "door="))
    }


def footprint(line):
    ws = line.split()
    if ws[0] == "house":
        return Polygon([xy(w) for w in ws if "," in w]).buffer(0)
    d = fields(ws)
    a, b = d["long"] / 2, d["wide"] / 2
    shape = box(-a, -b, a, b)
    if ws[0] == "garage":
        shape = shape.union(box(a, -b, a + 5.3, -b + 7.8))
    return sh.affinity.translate(sh.affinity.rotate(shape, d["turn"], origin=(0, 0)), *xy(ws[1]))


def building(name):
    street = "0." if name == "windsor" else "1."      # the level with the front doors
    rooms = {}
    doors = []
    for line in (ROOT / (name + ".txt")).read_text().splitlines():
        w = line.split()
        if line.startswith("room " + street):
            rooms[w[1]] = Polygon([xy(p) for p in w[2:] if "," in p])
        if line.startswith("door " + street) and ("forecourt" in line or "ambulance_bay" in line):
            doors.append((w[1], xy(w[3].split("=")[1])))
    return sh.union_all(list(rooms.values())), doors


def drains(h, blocked, streams):
    """Reverse least-cost search from daylight, then cut a falling invert in cm."""
    n = h.size
    ids = np.arange(n).reshape(h.shape)
    a, b = np.concatenate([np.column_stack([g[:, :-1].ravel(), g[:, 1:].ravel()]) for g in (ids, ids.T)]).T
    a, b = np.r_[a, b], np.r_[b, a]
    fringe = np.unique(np.r_[ids[0], ids[-1], ids[:, 0], ids[:, -1]])
    # Galin et al. (2010, 2011), directional grade and land-use costs.
    cost = 1 + 2000 * np.maximum(h.ravel()[a] - h.ravel()[b], 0) + blocked.ravel()[b] * 6
    cost[streams.ravel()[b]] *= 0.4
    graph = sparse.csr_matrix((cost, (a, b)), shape=(n, n))
    d, parent, _ = sparse.csgraph.dijkstra(graph, indices=fringe, min_only=True, return_predecessors=True)
    order = np.argsort(d)[::-1]
    order = order[d[order] > 0]
    # Round to centimetres before checking. Buried sections serve as culverts.
    surface = np.rint(h.ravel() * 100).astype(int)
    invert = surface - 15
    for i in order:
        j = parent[i]
        invert[j] = min(invert[j], invert[i] - 1)
    if np.any(invert[order] <= invert[parent[order]]):
        raise ValueError("drain: reverse flow")
    code = np.zeros(n, dtype=int)
    for k, offset in enumerate((-1, 1, -h.shape[1], h.shape[1]), 1):
        code[parent - np.arange(n) == offset] = k
    depth = surface - invert
    if depth.max() > 8191 or not code[order].all():
        raise ValueError(f"drain: invalid link or depth {depth.max()} cm")
    print("drains: max depth cm", depth.max())
    return ((depth << 3) | code).astype("<u2")


class Site:
    def __init__(self, name, bounds, origin, turn, floor, anchor=(0, 0)):
        self.name = name
        self.main, self.doors = building(name)
        self.origin = origin
        self.turn = math.radians(turn)
        self.anchor = anchor
        self.floor = floor
        self.x0, self.z0, x1, z1 = bounds
        self.x, self.z = np.meshgrid(np.arange(self.x0, x1 + 1, PITCH), np.arange(self.z0, z1 + 1, PITCH))
        self.zone = box(*bounds)
        self.pads = [self.main]
        self.roads = []
        self.centres = []
        self.lines = []
        self.materials = {}
        self.target = self.survey(self.x, self.z)
        self.reference = self.target.copy()

    def world(self, x, z):
        c, s = math.cos(self.turn), math.sin(self.turn)
        a, b = x - self.anchor[0], z - self.anchor[1]
        return self.origin[0] + c * a - s * b, self.origin[1] + s * a + c * b

    def survey(self, x, z):
        u, v = self.world(x, z)
        grid = np.memmap(ROOT / "land.bin", "<u2", "r", offset=12, shape=(2667, 2667))
        return nd.map_coordinates(grid, [v / 4.5 + 1333, u / 4.5 + 1333], order=1, output=float) * 0.02 - 60

    def road(self, line, kind, width):
        if width <= 0 or kind not in LIMIT:
            raise ValueError(f"{self.name}: bad {kind} width {width}")
        self.roads.append((line, kind, width))
        if line.geom_type == "LineString":
            self.centres.append((line, kind, width))

    def solve(self):
        # One elevation per shared knot, including intersections. Convex earthwork
        # surrogate and curvature penalty after Momo, Hare & Lucet (2023).
        n = self.x.size
        ids = np.arange(n).reshape(self.x.shape)
        edges = np.concatenate(
            [np.column_stack([g[:, :-1].ravel(), g[:, 1:].ravel()]) for g in (ids, ids.T)]
        )
        a, b = edges.T
        eye = sparse.eye(n, format="csr")
        D = eye[b] - eye[a]
        bend = sparse.vstack(
            [
                (eye[g[:, :-2].ravel()] - 2 * eye[g[:, 1:-1].ravel()] + eye[g[:, 2:].ravel()])
                for g in (ids, ids.T)
            ]
        ).tocsr()
        target = self.target.ravel()
        Q = eye + 6 * bend.T @ bend
        x, z = self.x.ravel(), self.z.ravel()
        # Penalize crossfall error at paired pavement edges. At junctions the
        # common surface and hard grade constraints take precedence.
        samples = []
        for line, kind, width in self.centres:
            for d in np.arange(2, line.length, 6):
                a, b = line.interpolate(d - 1), line.interpolate(min(line.length, d + 1))
                if a.distance(b) < 0.01:
                    continue
                c = line.interpolate(d)
                nx, nz = (a.y - b.y) / a.distance(b), (b.x - a.x) / a.distance(b)
                if nx < 0:
                    nx, nz = -nx, -nz
                samples.append((c.x, c.y, nx * width / 2, nz * width / 2, width))
        q = -target
        if samples:
            cx, cz, sx, sz, width = np.array(samples).T

            def weights(u, v):
                u = np.clip((u - self.x0) / PITCH, 0, ids.shape[1] - 1)
                v = np.clip((v - self.z0) / PITCH, 0, ids.shape[0] - 1)
                i = np.minimum(u.astype(int), ids.shape[1] - 2)
                j = np.minimum(v.astype(int), ids.shape[0] - 2)
                u, v = u - i, v - j
                vals = np.stack(
                    [1 - np.maximum(u, v), np.maximum(u - v, 0), np.maximum(v - u, 0), np.minimum(u, v)]
                )
                cols = np.stack([ids[j, i], ids[j, i + 1], ids[j + 1, i], ids[j + 1, i + 1]])
                return sparse.csr_matrix(
                    (vals.ravel(), (np.tile(np.arange(len(u)), 4), cols.ravel())), shape=(len(u), n)
                )

            cross = weights(cx + sx, cz + sz) - weights(cx - sx, cz - sz)
            Q += 80 * cross.T @ cross
            q += 80 * cross.T @ (0.018 * width)
        # A bound on both Cartesian derivatives gives a bound in every direction.
        limits = np.full(n, 0.49)
        for kind, limit in LIMIT.items():
            shapes = [segment.buffer(w / 2) for segment, k, w in self.roads if k == kind]
            if not shapes:
                continue
            near = sh.intersects_xy(sh.union_all(shapes).buffer(PITCH * 1.42 + 1.1), x, z)
            limits[near] = np.minimum(limits[near], limit)
        a, b = edges.T
        grade = (np.minimum(limits[a], limits[b]) - 0.001) * PITCH / np.sqrt(2)
        constraints = [D]
        lo = [-grade]
        hi = [grade]
        # Bound changes in longitudinal grade on the approaches.
        for g in (ids, ids.T):
            prev, mid, nxt = [g[:, s].ravel() for s in (slice(None, -2), slice(1, -1), slice(2, None))]
            mask = limits[mid] < 0.3
            constraints.append((eye[prev] - 2 * eye[mid] + eye[nxt])[mask])
            lo.append(np.full(mask.sum(), -0.34))
            hi.append(np.full(mask.sum(), 0.34))
        for i, p in enumerate(self.pads):
            # Include every vertex supporting the footprint, even across a diagonal.
            j, k = np.where(
                sh.intersects(
                    p.buffer(1.01),
                    sh.box(self.x[:-1, :-1], self.z[:-1, :-1], self.x[1:, 1:], self.z[1:, 1:]),
                )
            )
            inside = np.unique(np.concatenate([ids[j + u, k + v] for u in (0, 1) for v in (0, 1)]))
            if not len(inside) or not self.zone.covers(p):
                raise ValueError(f"{self.name}: pad {i} outside patch {p.bounds}")
            if not i:
                anchor = inside[0]
                tolerance = 15 if self.name == "hospital" else 0
                constraints.append(eye[[anchor]])
                lo.append([self.floor - tolerance])
                hi.append([self.floor + tolerance])
            if len(inside) > 1:
                constraints.append(eye[inside[1:]] - eye[np.repeat(inside[0], len(inside) - 1)])
                y = np.zeros(len(inside) - 1)
                lo.append(y)
                hi.append(y)
        # Keep the global net volume small without a dense quadratic term.
        constraints.append(sparse.csr_matrix(np.full((1, n), 1 / n)))
        allowance = 15 if self.name == "windsor" else 0.02
        lo.append([self.reference.mean() - allowance])
        hi.append([self.reference.mean() + allowance])
        A = sparse.vstack(constraints, format="csc")
        upper, lower = np.concatenate(hi), np.concatenate(lo)
        eq = upper == lower
        matrix = sparse.vstack([A[eq], A[~eq], -A[~eq]], format="csc")
        settings = cb.DefaultSettings()
        settings.verbose = False
        settings.max_threads = 1
        solver = cb.DefaultSolver(
            sparse.triu(Q, format="csc"),
            q,
            matrix,
            np.r_[upper[eq], upper[~eq], -lower[~eq]],
            [cb.ZeroConeT(int(eq.sum())), cb.NonnegativeConeT(int(2 * (~eq).sum()))],
            settings,
        )
        result = solver.solve()
        if str(result.status) not in ("Solved", "AlmostSolved"):
            raise ValueError(
                f"{self.name}: incompatible floor, cut/fill or grade constraints ({result.status})"
            )
        self.floor = round(result.x[anchor], 3)
        self.h = np.round(np.array(result.x).reshape(ids.shape) - self.floor, 3)
        self.validate()
        earth = self.h + self.floor - self.reference
        print(
            self.name,
            "datum",
            self.floor,
            "relative relief",
            self.h.min(),
            self.h.max(),
            "cut, fill m3",
            *(round(np.maximum(0, s * earth).sum() * PITCH**2) for s in (-1, 1)),
        )

    def height(self, x, z):
        # Piecewise linear vertical curves. Averaging four translated
        # profiles preserves slope bounds and gives two-metre transitions.
        return sum(self.linear(x + dx, z + dz) for dx, dz in SHIFTS) * 0.25

    def linear(self, x, z):
        u = np.clip((np.asarray(x) - self.x0) / PITCH, 0, self.h.shape[1] - 1)
        v = np.clip((np.asarray(z) - self.z0) / PITCH, 0, self.h.shape[0] - 1)
        i = np.minimum(u.astype(int), self.h.shape[1] - 2)
        j = np.minimum(v.astype(int), self.h.shape[0] - 2)
        u, v = u - i, v - j
        h = self.h
        return (
            (1 - np.maximum(u, v)) * h[j, i]
            + np.minimum(u, v) * h[j + 1, i + 1]
            + np.maximum(u - v, 0) * h[j, i + 1]
            + np.maximum(v - u, 0) * h[j + 1, i]
        )

    def validate(self):
        cells = sh.box(self.x[:-1, :-1], self.z[:-1, :-1], self.x[1:, 1:], self.z[1:, 1:])
        dx = np.diff(self.h, axis=1) / PITCH
        dz = np.diff(self.h, axis=0) / PITCH
        slope = np.maximum(np.hypot(dx[:-1], dz[:, 1:]), np.hypot(dx[1:], dz[:, :-1]))
        if not np.isfinite(slope).all() or slope.max() > 0.5:
            raise ValueError(
                f"{self.name}: unstable bank at {np.unravel_index(slope.argmax(), slope.shape)}"
            )
        for i, p in enumerate(self.pads):
            j, k = np.where(sh.intersects(p, cells))
            values = np.stack([self.h[j + u, k + v] for u in (0, 1) for v in (0, 1)])
            if np.ptp(values) > 1e-6 or (not i and values.max() != 0):
                raise ValueError(f"{self.name} pad {i}: floating or buried floor at {p.bounds}")
            for k, b in enumerate(self.pads[:i]):
                if p.intersection(b).area > 0.01:
                    raise ValueError(f"{self.name}: pads {i} and {k} overlap")
        for name, point in self.doors:
            if abs(self.height(*point)) > 1e-6:
                raise ValueError(f"{self.name} {name}: step at threshold")
        for i, (line, kind, width) in enumerate(self.roads):
            bad = cells[slope > LIMIT[kind]]
            if len(bad) and sh.intersects(line.buffer(width / 2), bad).any():
                raise ValueError(f"{self.name} {kind} {i} at {line.bounds}: grade exceeds {LIMIT[kind]}")

    def objects(self, lines):
        for line in lines:
            w = line.split()
            if w[0] in ("garage", "cottage", "house"):
                self.pads.append(footprint(line))
            if w[0] != "flat" or float(w[2]) > 1:
                self.lines.append(line)

    def access(self):
        """Route outward from the pavement on a metre lattice, with space for shoulders."""
        x, z = np.meshgrid(np.arange(self.x0, self.x.max() + 1), np.arange(self.z0, self.z.max() + 1))
        pavement = self.materials["road"]
        hard = sh.union_all(self.pads)
        paths = []
        drives = []
        for vehicle in (False, True):
            width = 4.2 if vehicle else 1.6
            obstacle = hard.buffer(width / 2 + 0.15)
            sh.prepare(obstacle)
            free = ~sh.intersects_xy(obstacle, x, z)
            starts = np.flatnonzero(free & sh.intersects_xy(pavement, x, z))
            if not len(starts):
                raise ValueError(f"{self.name}: no public pavement")
            ids = np.arange(x.size).reshape(x.shape)
            a, b = np.concatenate(
                [np.column_stack([g[:, :-1].ravel(), g[:, 1:].ravel()]) for g in (ids, ids.T)]
            ).T
            good = free.ravel()[a] & free.ravel()[b]
            graph = sparse.csr_matrix((np.ones(good.sum()), (a[good], b[good])), shape=(x.size, x.size))
            cost, parent, _ = sparse.csgraph.dijkstra(
                graph, directed=False, indices=starts, min_only=True, return_predecessors=True
            )

            def link(p, dx, dz):
                u, v = p
                i = round(u + dx * (width / 2 + 1) - self.x0)
                j = round(v + dz * (width / 2 + 1) - self.z0)
                if not (0 <= i < x.shape[1] and 0 <= j < x.shape[0]):
                    return None
                k = ids[j, i]
                if not np.isfinite(cost[k]):
                    return None
                points = [p]
                while k >= 0:
                    points.append((x.flat[k], z.flat[k]))
                    k = parent[k]
                line = LineString(points).simplify(0.4)
                if line.intersection(hard).length > 0.05:
                    return None
                return line

            if not vehicle:
                for name, (u, v) in self.doors:
                    if u == 0:
                        start, d = (-11, 8), (0, -1)
                    else:
                        start, d = (u + 1.5, 96), (0, 1)
                    line = link(start, *d)
                    if line is None:
                        raise ValueError(f"{self.name}: no route from {name}")
                    paths.append(line)
            if vehicle and self.name == "hospital":
                bay = link((-11, 8), 0, -1)
                if bay is None:
                    raise ValueError("hospital: no ambulance driveway")
                drives.append(bay)
            for i, line in enumerate(self.lines):
                w = line.split()
                if vehicle and w[0] == "garage":
                    d = fields(w)
                    turn = math.radians(d["turn"])
                    c, s = math.cos(turn), math.sin(turn)
                    u, v = xy(w[1])
                    options = []
                    for end in (-1, 1):
                        for aisle in (-10, 10):
                            p = (
                                u + end * d["long"] * 0.5 * c - aisle * s,
                                v + end * d["long"] * 0.5 * s + aisle * c,
                            )
                            route = link(p, c * end, s * end)
                            if route is not None:
                                options.append(route)
                    if not options:
                        raise ValueError(f"{self.name}: no driveway to garage {u},{v}")
                    drives.append(min(options, key=lambda segment: segment.length))
                if not vehicle and w[0] == "cottage":
                    d = fields(w)
                    if d["long"] <= 8:
                        continue
                    u, v = xy(w[1])
                    for angle in (d["turn"], d["turn"] + 180):
                        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                        shift = 1.35 if int((d["long"] - 0.8) / 2.7) % 2 == 0 else 0
                        p = (u + c * shift + s * d["wide"] / 2, v + s * shift - c * d["wide"] / 2)
                        route = link(p, s, -c)
                        if route is not None:
                            self.lines[i] = line.replace(w[2], f"turn={angle:.2f}")
                            paths.append(route)
                            break
                    else:
                        raise ValueError(f"cottage {u},{v}: no accessible approach")
                if vehicle or w[0] != "house":
                    continue
                # Choose a door on an exposed facade. Internal blocks of the
                # older wings have no outside entrance.
                corners = [xy(t) for t in w[4:]]
                options = []
                for k, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
                    length = math.dist(a, b)
                    if length <= 8:
                        continue
                    dx, dz = (b[0] - a[0]) / length, (b[1] - a[1]) / length
                    bays = int((length - 0.8) / 2.7)
                    shift = 1.35 if bays % 2 == 0 else 0
                    p = ((a[0] + b[0]) / 2 + shift * dx, (a[1] + b[1]) / 2 + shift * dz)
                    route = link(p, dz, -dx)
                    if route is not None:
                        options.append((route.length, k, route))
                if options:
                    _, k, route = min(options, key=lambda v: v[0])
                    paths.append(route)
                    self.lines[i] = " ".join(w[:4] + w[4 + k :] + w[4 : 4 + k])
                else:
                    self.lines[i] += " door=none"
        for lines, kind, width in [(paths, "path", 1.6), (drives, "garage", 4.2)]:
            for line in lines:
                self.road(line, kind, width)
            cover = (
                sh.union_all([line.buffer(width / 2) for line in lines])
                .difference(hard)
                .intersection(self.zone)
            )
            name = "road" if kind == "garage" else "sidewalk"
            if name == "sidewalk":
                cover = cover.difference(pavement)
            self.materials[name] = self.materials.get(name, Polygon()).union(cover)
        print(self.name, "footpaths", len(paths), "drives", len(drives))

    def approach(self, x, z, height, old):
        # Keep the original hill alignment up to the first campus junction.
        # Beyond it the old sketch ran through a house and a garage.
        end = np.array([56.317, -200.0])
        axis = np.array([221.46948, -100.7536])
        axis /= np.linalg.norm(axis)
        length = 96 / -axis[1]
        along = (x - end[0]) * axis[0] + (z - end[1]) * axis[1]
        side = (x - end[0]) * axis[1] - (z - end[1]) * axis[0]
        start = end + length * axis
        bottom = self.survey(*start[:, None])[0]
        top = self.height(*end) + self.floor
        # Hermite profile with the existing approach grade at its foot.
        u = np.clip(along / length, 0, 1)
        profile = (
            top
            + (bottom - top) * u
            + u * (1 - u) * ((1 - u) * (top - bottom - 0.05 * length) + u * (bottom - top + 0.088 * length))
        )
        mix = np.clip((30 - abs(side)) / 25, 0, 1) * np.clip((-200 - z) / 8, 0, 1)
        profile = old + (profile - old) * np.clip((z + 296) / 7, 0, 1)
        height += (profile - height) * mix
        stations = np.linspace(0, length, 600)
        points = end[:, None] + axis[:, None] * stations
        y = nd.map_coordinates(height, [points[1] + 296, points[0] + 368], order=1)
        grade = np.max(abs(np.diff(y) / np.diff(stations)))
        print("hill tie-in", grade)
        if grade > LIMIT["hill"]:
            raise ValueError(f"hospital hill road: grade {grade:.2%} exceeds 25%")
        return (abs(side) < 8) & (z <= -200)

    def patch(self):
        # Sample the continuous subdivision on a metre lattice. The apron
        # outside the engineered site meets the unmodified survey exactly.
        margin = 96 if self.name == "hospital" else 4
        x0, z0 = self.x0 - margin, self.z0 - margin
        x, z = np.meshgrid(
            np.arange(x0, self.x.max() + margin + 1), np.arange(z0, self.z.max() + margin + 1)
        )
        old = self.survey(x, z)
        dist = np.maximum.reduce(
            [self.x0 - x, self.z0 - z, x - self.x.max(), z - self.z.max(), np.zeros_like(x)]
        )
        inner = self.height(x, z) + self.floor
        f = dist / margin
        # Work outwards on soil banks. Where the residual cut is too
        # large, distribute the retained height among spaced lifts.
        delta = old - inner
        bank = np.clip(delta, -0.45 * margin, 0.60 * margin)
        residual = delta - bank
        lifts = np.ceil(abs(residual) / 2.6).astype(int)
        count = max(1, lifts.max())
        frac = np.floor(f * (count + 1)).clip(0, count) / count
        height = inner + bank * f + residual * frac
        approach = (
            self.approach(x, z, height, old) if self.name == "hospital" else np.zeros_like(x, dtype=bool)
        )
        for axis in (0, 1):
            jumps = abs(np.diff(height, axis=axis))
            if jumps.max() > 3.99:
                raise ValueError(
                    f"{self.name}: retaining face {jumps.max():.2f} m at {np.unravel_index(jumps.argmax(), jumps.shape)}"
                )
        if not np.allclose(height[dist == margin], old[dist == margin]):
            raise ValueError(f"{self.name}: seam at margin")
        # Euclidean setbacks on the site, conservative by a cell at corners.
        occupied = sh.union_all(
            [p.buffer(2.5) for p in self.pads] + [p.buffer(1.4) for p in self.materials.values()]
        )
        sh.prepare(occupied)
        blocked = sh.intersects_xy(occupied, x, z) | approach
        clearance = np.minimum(63, nd.distance_transform_edt(~blocked)).astype("B")
        clearance[dist > 0] |= 64
        # Soil strength applies to the complete slope including the transverse component.
        # Retain the faces that cannot daylight, each on its own drainage cell.
        dx, dz = np.abs(np.diff(height, axis=1)), np.abs(np.diff(height, axis=0))
        steep = np.maximum(np.hypot(dx[:-1], dz[:, 1:]), np.hypot(dx[1:], dz[:, :-1]))
        walls = steep > np.where(height[:-1, :-1] > old[:-1, :-1], 0.5, 1 / 1.5)
        clearance[:-1, :-1][walls] |= 128
        if self.name == "hospital":
            clearance[(abs(z - 47) < 22) & (x < 80)] &= 128
            clearance[(abs(x - 55) < 12) & (z > 78)] &= 128
        # Ditches and culverts follow the shortest falling invert to the low side.
        u, v = self.world(x, z)
        streams = np.memmap(ROOT / "land.bin", "B", "r", offset=12 + 2 * 2667**2, shape=(2667, 2667))
        stream = (streams[np.rint(v / 4.5 + 1333).astype(int), np.rint(u / 4.5 + 1333).astype(int)] & 4) > 0
        clearance[nd.binary_dilation(stream, iterations=4)] &= 128
        high = np.rint(height * 100).astype(int) + 6000
        if high.min() < 0 or high.max() > 65535:
            raise ValueError(f"{self.name}: patch height overflow")
        header = struct.pack(
            "<4sHHhhiiiiii",
            b"GRD1",
            x.shape[1],
            x.shape[0],
            x0,
            z0,
            *(round(v * 100) for v in (*self.origin, *self.anchor)),
            round(math.cos(self.turn) * 1e6),
            round(math.sin(self.turn) * 1e6),
        )
        flow = drains(height, blocked, stream)
        (ROOT / (self.name + ".grade")).write_bytes(
            header + high.astype("<u2").tobytes() + clearance.tobytes() + flow.tobytes()
        )
        print("wall lifts", lifts.max(), "streams", stream.sum())

    def surface(self):
        # Node the complete subdivision once so adjoining materials share edges.
        x, z = self.x, self.z
        grid = []
        for dx, dz in SHIFTS:
            a = np.stack((x - dx, z - dz), axis=-1)
            # Extend clamped rows and columns through the one-metre fringe.
            for t in sorted(set(a[0, :, 0])):
                if self.x0 < t < x.max():
                    grid.append(LineString([(t, self.z0), (t, z.max())]))
            for t in sorted(set(a[:, 0, 1])):
                if self.z0 < t < z.max():
                    grid.append(LineString([(self.x0, t), (x.max(), t)]))
            diag = sh.linestrings(np.stack((a[:-1, :-1], a[1:, 1:]), axis=2).reshape(-1, 2, 2))
            grid.extend(sh.intersection(diag, self.zone))
        grid.append(self.zone.boundary)
        boundaries = [p.simplify(0.06).boundary for p in self.materials.values() if not p.is_empty]
        boundaries.extend(p.boundary for p in self.pads)
        graph = sh.union_all([*grid, *boundaries], grid_size=0.001)
        parts = sh.get_parts(sh.polygonize(sh.get_parts(graph)))
        tris = sh.get_parts(sh.constrained_delaunay_triangles(parts))
        if abs(sh.area(tris).sum() - self.zone.area) > 0.01:
            raise ValueError(f"{self.name}: gaps or overlaps in subdivision")
        pts = sh.get_coordinates(tris).reshape(-1, 4, 2)[:, :3]
        centres = pts.mean(axis=1)
        kinds = np.full(len(pts), "grass", dtype=object)
        for name, p in self.materials.items():
            kinds[sh.intersects_xy(p, *centres.T)] = name
        kinds[sh.intersects_xy(sh.union_all(self.pads), *centres.T)] = "concrete"
        for kind, t in zip(kinds, pts):
            yield (
                "face "
                + kind
                + " "
                + " ".join(
                    f"{x:g},{z:g}" if x.is_integer() and z.is_integer() else f"{x:.3f},{z:.3f}"
                    for x, z in t
                )
            )

    def write(self, path):
        if self.name == "hospital":
            self.access()
        self.solve()
        rows = [
            "# © OpenStreetMap contributors, ODbL. Heights and notices in docs/game/LAND.md.",
            f"grade {self.x0} {self.z0} {PITCH} {self.h.shape[1]} {self.h.shape[0]} {self.floor}",
        ]
        rows += ["row " + " ".join(map(str, row)) for row in np.rint(self.h * 1000).astype(int)]
        rows += list(self.surface())
        self.patch()
        rows += self.lines
        path.write_text("\n".join(rows) + "\n")


def campus(lines, ways, roofs, tarmac, paths, gutter, apron, world):
    site = Site("hospital", (-272, -200, 392, 240), (2681, -2329), -75, 80, (57, 39))
    site.objects(lines)
    # Preserve a fraction of the measured campus relief where survey coverage exists.
    ground = np.load(roofs)["ground"]
    e, s = world(site.x, site.z)
    local = nd.map_coordinates(ground.astype(float), [(s + 300) * 2, (e + 230) * 2], order=1, cval=np.nan)
    valid = np.isfinite(local) & (local > 400) & (local < 1000)
    if valid.any():
        site.target[valid] = 0.85 * site.target[valid] + 0.15 * (
            80 + local[valid] - np.median(local[valid])
        )
    site.materials = {"road": tarmac, "concrete": gutter, "sidewalk": paths, "paving": apron}
    for name, p in site.materials.items():
        site.road(p, "path" if name in ("paving", "sidewalk") else "city", 0.1)
    for _, tags, points in ways:
        kind = tags.get("highway")
        if (
            kind not in ("primary", "secondary", "tertiary", "residential", "service", "footway", "path")
            or len(points) < 2
        ):
            continue
        line = LineString(points).intersection(site.zone)
        for part in sh.get_parts(line):
            if part.length > 2:
                site.road(
                    part,
                    "path" if kind in ("path", "footway") else "city",
                    {"primary": 14, "secondary": 14, "tertiary": 10, "footway": 2, "path": 2}.get(
                        kind, 6.4
                    ),
                )
    link = LineString([(56.317, -200), (-16, -167)])
    site.road(link, "city", 8)
    site.materials["road"] = tarmac.union(link.buffer(4).intersection(site.zone))
    site.road(box(-30, -4, 0, 36), "ambulance", 3)
    site.road(box(10, 78, 104, 104), "path", 2)
    for p in site.pads[1:4]:
        site.road(p, "garage", 12)
    site.write(ROOT / "grounds.txt")


HOTEL = (-9, -4, 39, 44), (12.16, -140.75), 11.1, 5      # the plot, where its corner is, its turn and the ground floor's height


def hotel():
    """Windsor Tower's plot only: the streets round it are the town's own (streets.py), and stop at the plot's edge."""
    site = Site("windsor", *HOTEL)
    house = box(0, 0, 38.6, 35.6)
    court = box(-9, 11, 0, 24)                             # where cars stop at the side doors
    site.road(court, "path", 2)
    walk = house.buffer(2.4, join_style="mitre").difference(house).intersection(site.zone)
    site.materials = {"sidewalk": walk.union(box(-9, 0, -2.4, 35.6)).difference(court), "paving": court}
    site.write(ROOT / "windsor_graded.txt")


if __name__ == "__main__":
    hotel()
