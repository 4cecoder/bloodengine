"""Bake Barra. Usage and provenance in docs/game/LAND.md."""

import heapq
import hashlib
import json
import math
from pathlib import Path
import sys
from urllib.request import urlretrieve

import numpy as np
from numba import njit
from PIL import Image, ImageDraw
import rasterio
from scipy import ndimage as nd
from shapely import LineString, line_merge, MultiLineString, get_parts

C, S = 1333, 4.5
N = 2 * C + 1
X = np.arange(-C, C + 1, dtype=np.float32)[None, :] * S
Z = X.T
K = 111320 * math.cos(math.radians(23.0116))


def fetch(cache, name, url):
    path = cache / name
    if not path.exists():
        urlretrieve(url, path)
    return path


def survey(cache):
    tiles = []
    for s in (23, 24):
        key = f"Copernicus_DSM_COG_10_S{s}_00_W044_00_DEM"
        path = fetch(cache, f"{s}.tif", f"https://copernicus-dem-30m.s3.amazonaws.com/{key}/{key}.tif")
        expected = {
            23: "20cdd7d7a074d592e66f4ba43e729a1ccf511b7e99bd8916b44c3fadacdc6679",
            24: "58a3b3f56f18479d8ee6bd2e3c0dce8d06669618e33b806369d67e3cb7fb4817",
        }
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[s]:
            raise ValueError(f"Copernicus source changed: {path}")
        with rasterio.open(path) as src:
            tiles.append(src.read(1))
    # Pixel centres are on whole arc seconds.
    return nd.map_coordinates(
        np.vstack(tiles),
        np.broadcast_arrays(
            (1.0116 + Z.astype(float) / 110770) * 3600, (0.6781 + X.astype(float) / K) * 3600
        ),
        order=3,
    )


def point(p):
    return (p["lon"] + 43.3219) * K / S + C, (-23.0116 - p["lat"]) * 110770 / S + C


def mask():
    return Image.new("L", (N, N))


def rings(lines):
    for part in get_parts(line_merge(MultiLineString(lines))):
        yield list(part.coords)


def relation(cache, key):
    data = json.loads(
        fetch(
            cache, key + ".json", f"https://api.openstreetmap.org/api/0.6/relation/{key}/full.json"
        ).read_text()
    )["elements"]
    pts = {p["id"]: [p["lon"], p["lat"]] for p in data if p["type"] == "node"}
    ways = {w["id"]: [pts[i] for i in w["nodes"]] for w in data if w["type"] == "way"}
    members = next(r["members"] for r in data if r["type"] == "relation" and str(r["id"]) == key)
    return [
        [ways[m["ref"]] for m in members if m["type"] == "way" and (m["role"] == "inner") == inner]
        for inner in (False, True)
    ]


def waters(elements, cache):
    path = Path("assets/world/land.lakes.json")
    if not path.exists():
        data = {
            str(e["id"]): relation(cache, str(e["id"]))
            for e in elements
            if e["type"] == "relation" and e["tags"].get("natural") == "water"
        }
        path.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    relations = json.loads(path.read_text())
    coast, islands = [], []
    lakes, rivers, sand = mask(), mask(), mask()
    for e in elements:
        tags = e["tags"]
        kind = tags.get("natural")
        if e["type"] == "relation":
            if kind != "water":
                continue
            # The local extract only includes the bounding boxes.
            key = str(e["id"])
            paths = relations[key]
            lake = mask()
            for inner in (False, True):
                for ring in rings([[point(dict(lon=x, lat=y)) for x, y in line] for line in paths[inner]]):
                    assert ring[0] == ring[-1]
                    ImageDraw.Draw(lake).polygon(ring, int(not inner))
            lakes.paste(1, mask=lake.point(lambda x: x * 255))
            continue
        p = list(map(point, e["geometry"]))
        if kind == "coastline":
            (islands if p[0] == p[-1] else coast).append(p)
        elif kind in ("sand", "beach"):
            ImageDraw.Draw(sand).polygon(p, 1)
        elif kind == "water" and p[0] == p[-1]:
            ImageDraw.Draw(lakes).polygon(p, 1)
        elif tags.get("waterway"):
            ImageDraw.Draw(rivers).line(p, 1, 3 if tags.get("waterway") == "river" else 5)
    ocean = mask()
    (shore,) = rings(coast)
    if shore[0][0] > shore[-1][0]:
        shore.reverse()
    ImageDraw.Draw(ocean).polygon(shore + [(2 * N, 2 * N), (-N, 2 * N)], 1)
    for p in islands:
        ImageDraw.Draw(ocean).polygon(p, 0)
    return [np.asarray(a) > 0 for a in (ocean, lakes, rivers, sand)]


@njit
def drainage(grid):
    # Barnes et al., Priority-Flood. Index breaks ties on flats. Every root is open water.
    h = grid.ravel()
    parent = np.full(h.size, -1, np.int32)
    order = np.empty(h.size, np.int32)
    queue = [(0, 0)]
    queue.pop()
    for i in range(h.size):
        if h[i] <= 0:
            parent[i] = i
            if i >= N and i < h.size - N and max(h[i - N], h[i + N], h[i - 1], h[i + 1]) > 0:
                heapq.heappush(queue, (0, i))
    rank = np.zeros(h.size, np.int32)
    n = 0
    while queue:
        level, i = heapq.heappop(queue)
        for d in (-N, N, -1, 1, -N - 1, -N + 1, N - 1, N + 1):
            j = i + d
            if j < 0 or j >= h.size or abs(j % N - i % N) > 1 or parent[j] >= 0:
                continue
            parent[j] = i
            rank[j] = n + 1
            order[n] = j
            n += 1
            heapq.heappush(queue, (max(level + 1, int(h[j])), j))
    # Prefer steepest downhill (D8) where it preserves the flood ordering.
    for i in order[:n]:
        best = 0.0
        for d in (-N, N, -1, 1, -N - 1, -N + 1, N - 1, N + 1):
            j = i + d
            if j < 0 or j >= h.size or abs(j % N - i % N) > 1 or rank[j] >= rank[i]:
                continue
            slope = (h[i] - h[j]) * (1.0 if abs(d) == 1 or abs(d) == N else 0.70710678)
            if slope > best:
                best = slope
                parent[i] = j
    area = np.ones(h.size, np.int32)
    for i in order[:n][::-1]:
        area[parent[i]] += area[i]
    return parent, order[:n], area


def grade(h, roads):
    # A level central pad, flanked by stepped benches following the contour.
    z, x = np.s_[730:900], np.s_[1840:2020]
    dx, dz = X[:, x] - 2681, Z[z] - (-2329)
    u, v = 0.965926 * dx + 0.258819 * dz, -0.258819 * dx + 0.965926 * dz
    box = np.maximum(abs(u) - 175, abs(v) - 275)
    old = h[z, x].copy()
    bench = np.round(nd.gaussian_filter(old, 4) / 6) * 6
    pad = np.maximum(abs(u) - 72, abs(v) - 66)
    target = np.where(pad < 0, 80, bench)
    h[z, x] += (target - old) * np.clip(1 - box / 42, 0, 1)
    delta = h[z, x] - old
    print("shelf cut/fill", delta.min(), delta.max())
    # From a mapped junction to the south-west entrance.
    route = [
        (2323, -2764),
        (2410, -2630),
        (2450, -2390),
        (2470, -2250),
        (2520, -2190),
        (2570, -2205),
        (2620, -2280),
    ]
    lengths = np.hypot(*np.diff(route, axis=0).T)
    start = h[round(C - 2764 / S), round(C + 2323 / S)]
    slope = (80 - start) / lengths.sum()
    print("access grade", slope)
    assert abs(slope) < 0.1
    nearest = np.full_like(h, np.inf)
    profile = np.zeros_like(h)
    for ((a, b), (c, d)), length in zip(zip(route, route[1:]), lengths):
        t = np.clip(((X - a) * (c - a) + (Z - b) * (d - b)) / length**2, 0, 1)
        dist = np.hypot(X - a - t * (c - a), Z - b - t * (d - b))
        profile = np.where(dist < nearest, start + slope * t * length, profile)
        nearest = np.minimum(nearest, dist)
        roads[dist < 8] = 1
        start += length * slope
    h += (nd.gaussian_filter(profile, 1) - h) * np.clip((24 - nearest) / 13, 0, 1)
    h += (5 - h) * np.clip((55 - np.maximum(abs(X), abs(Z))) / 20, 0, 1)


def main(source, cache):
    cache.mkdir(exist_ok=True, parents=True)
    raw = survey(cache)
    print("summit", raw.max())
    sea, lake, river, sand = waters(json.loads((source / "rio_shore.json").read_text())["elements"], cache)
    ways = json.loads((source / "rio_roads.json").read_text())["elements"]
    lines = mask()
    for way in ways:
        if way["tags"].get("tunnel", "no") == "no":
            ImageDraw.Draw(lines).line(list(map(point, way["geometry"])), 1, 2)
    roads = np.array(lines)
    # Flatten rooftops in the coastal plain. Preserve the rock at the eastern headlands.
    low = nd.minimum_filter(raw, 31)
    h = np.maximum(0.7, raw - (raw - 4) * np.clip((12 - low) / 10, 0, 1) * np.clip((53 - raw) / 25, 0, 1))
    wet = sea | (lake & (raw < 22))
    # Isolated ponds can spill. Only the ocean and its connected lagoons are sinks.
    labels, _ = nd.label(wet, np.ones((3, 3)))
    wet = labels == labels[-1, C]
    del labels
    shore = nd.distance_transform_edt(~wet) * S
    h = np.minimum(h, 0.2 + shore * np.where(raw > 30, 1.6, 0.095)).astype("f")
    depth = nd.distance_transform_edt(wet) * S
    h[wet] = -np.where(
        sea, 0.008 * depth + 1.2 * (1 - np.exp(-depth / 35)), np.minimum(2.4, 0.065 * depth)
    )[wet]
    h[river & ~wet] = np.maximum(0.2, h[river & ~wet] - 2)
    # Restore the Gávea cap lost to DSM smoothing (park summit elevation 842 m).
    cap = np.maximum(abs(X - 3847) / 103, abs(Z + 1431) / 128)
    h += np.clip((1.12 - cap) * 3, 0, 1) * np.clip((h - 720) / 66, 0, 1) * (842 - h) * 0.994
    reservoir = lake & (abs(X - 3360) < 120) & (abs(Z + 5490) < 110)
    h[reservoir] = 401 - np.minimum(3, nd.distance_transform_edt(reservoir)[reservoir] * 0.8)
    campus = (abs(X - 2681) < 180) & (abs(Z + 2329) < 275)
    roads[campus] = 0
    grade(h, roads)
    print("wet", wet.sum(), "origin", h[C, C])
    # Stream power E = K A^m S^n (Whipple & Tucker 1999). Deposit a share at slope breaks.
    parent, order, area = drainage(np.rint(h * 50).astype("i"))
    drop = np.maximum(0, h.ravel() - h.ravel()[parent])
    erosion = np.minimum(2.4, 0.085 * np.sqrt(area) * drop / S).astype("f")
    deposit = np.zeros_like(erosion)
    np.add.at(deposit, parent, erosion * 0.38)
    change = (np.minimum(1, deposit / (1 + drop)) - erosion).reshape(h.shape)
    fixed = reservoir | (roads > 0) | ((abs(X - 2681) < 260) & (abs(Z + 2329) < 330))
    change[fixed | (h < 10)] = 0
    print("erosion rms, extremes", np.sqrt(np.mean(change**2)), change.min(), change.max())
    h += change
    grid = np.rint(h * 50).astype("i")
    parent, order, area = drainage(grid)
    flat = grid.ravel()
    # Keep mapped reaches outside the pad and trace every source to open water.
    active = ((area > 2400) & (flat > 500)) | (river.ravel() & (flat > 0))
    active[(wet | ((abs(X - 2681) < 95) & (abs(Z + 2329) < 95))).ravel()] = False
    edges = connect(flat, parent, order, active, roads.ravel())
    print("stream cells", len(edges))
    assert np.all(flat[edges] > flat[parent[edges]])
    flags = roads | (sand.astype("B") << 1) | (active.reshape(h.shape).astype("B") << 2)
    flags |= (nd.gaussian_filter(np.log1p(area.reshape(h.shape).astype("f")), 1) > 3).astype("B") << 3
    flags |= (lake & ~wet).astype("B") << 4
    # Compare the final relief at the supplied grid's own centres.
    ref = np.load(source / "rio_h.npy")
    coord = (np.arange(1364) - 682) * 8.79 / S + C
    sampled = nd.map_coordinates(grid.astype(float) / 50, np.meshgrid(coord, coord, indexing="ij"), order=1)
    diff = sampled - ref
    for valid in [(ref > 0) & (sampled > 0), (ref > 50) & (sampled > 50)]:
        print(
            "comparison n, rms, median abs, p95 abs",
            valid.sum(),
            np.mean(diff[valid] ** 2) ** 0.5,
            np.percentile(abs(diff[valid]), [50, 95]),
        )
    flags |= campus.astype("B") << 5
    flags |= reservoir.astype("B") << 6
    structures = crossings(ways, grid, active.reshape(h.shape), campus)
    sinks = np.arange(flat.size, dtype="i")
    for i in edges[np.argsort(flat[edges])]:
        sinks[i] = sinks[parent[i]]
    ocean, _ = nd.label(grid <= 0, np.ones((3, 3)))
    assert ocean[-1, C] != 0 and np.all(ocean.ravel()[sinks[edges]] == ocean[-1, C])
    records = np.column_stack([edges, parent[edges], area[edges], sinks[edges]]).astype("<u4")
    assert flat.min() > -3000 and flat.max() < 62535
    data = (
        b"BAR2"
        + np.array([len(records), len(structures)], "<u4").tobytes()
        + (grid + 3000).astype("<u2").tobytes()
        + flags.tobytes()
        + records.tobytes()
        + np.array(structures, "<u4").tobytes()
    )
    print("bytes", len(data), "spans", len(structures))
    assert len(data) < 25_000_000
    Path("assets/world/land.bin").write_bytes(data)


@njit
def connect(h, parent, order, active, roads):
    for i in order[::-1]:
        if active[i] and h[parent[i]] > 0:
            active[parent[i]] = True
    for i in order:
        if active[i]:
            h[i] = max(h[parent[i]] + 1, h[i] - (0 if roads[i] else 12), 1)
    return np.where(active)[0]


def crossings(ways, grid, active, campus):
    spans = []
    clear = nd.maximum_filter(grid, 5)
    for way in ways:
        tags = way["tags"]
        line = LineString(list(map(point, way["geometry"])))
        tunnel = tags.get("tunnel", "no") != "no"
        bridge = tags.get("bridge", "no") != "no"
        samples = [
            line.interpolate(t).coords[0] for t in np.linspace(0, line.length, math.ceil(line.length) + 2)
        ]
        ids = [round(z) * N + round(x) for x, z in samples if 0 <= x < N - 1 and 0 <= z < N - 1]
        if len(ids) < 2:
            continue
        water = [grid.flat[i] <= 0 or active.flat[i] for i in ids]
        if tunnel or bridge:
            runs = [(0, len(ids) - 1)]
        else:
            runs = [(max(0, a - 1), min(len(ids) - 1, b)) for a, b in zip(*nd_runs(water))]
        for a, b in runs:
            if ids[a] == ids[b] or campus.flat[ids[a]] or campus.flat[ids[b]]:
                continue
            level = max(max(grid.flat[i], 0) for i in ids[a : b + 1])
            # The runtime draws straight chords. Check the full deck footprint.
            if not tunnel:
                p, q = ids[a], ids[b]
                count = max(abs(p % N - q % N), abs(p // N - q // N)) + 1
                xx = np.rint(np.linspace(p % N, q % N, count)).astype(int)
                zz = np.rint(np.linspace(p // N, q // N, count)).astype(int)
                level = max(level, clear[zz, xx].max())
            spans.append((ids[a], ids[b], int(level) + 3200, int(tunnel)))
    return spans


def nd_runs(bits):
    d = np.diff([0, *bits, 0])
    return np.where(d == 1)[0], np.where(d == -1)[0]


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
