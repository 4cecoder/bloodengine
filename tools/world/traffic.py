"""Bake Rio ways and shared shortest-path suffixes. © OpenStreetMap contributors, ODbL 1.0."""
import collections
import heapq
import json
import math
import struct
import sys
from pathlib import Path


def project(point):
    x = (point['lon'] + 43.3219) * 111320 * math.cos(math.radians(23.0116))
    z = -(point['lat'] + 23.0116) * 110770
    return round(x * 4), round(z * 4)


def bake(ways):
    nodes = {}
    links = []
    incoming = collections.defaultdict(list)
    neighbours = collections.defaultdict(set)
    homes = set()
    jobs = set()
    for way in sorted(ways, key=lambda w: w['id']):
        tag = way['tags']
        if tag.get('access') in ('private', 'no') or tag.get('motor_vehicle') == 'no':
            continue
        kind = tag['highway']
        avenue = tag.get('name') == 'Avenida das Américas'
        one = tag.get('oneway', 'yes' if tag.get('junction') == 'roundabout'
                      or kind == 'motorway' else 'no') != 'no'
        limit = int(tag.get('maxspeed', dict(motorway=80, trunk=60, primary=60,
                                             secondary=40, tertiary=40).get(kind, 30)))
        lanes = int(tag.get('lanes', 1 if one else 2))
        coords = list(map(project, way['geometry']))
        if tag.get('oneway') == '-1':
            coords.reverse()
        for p, q in zip(coords, coords[1:]):
            if p == q or max(map(abs, p + q)) > 23994:
                continue
            a, b = (nodes.setdefault(k, len(nodes)) for k in (p, q))
            neighbours[a].add(b)
            neighbours[b].add(a)
            if kind == 'residential':
                homes.add(a)
            if avenue:
                jobs.add(b)
            for i, (u, v) in enumerate([(a, b)] if one else [(a, b), (b, a)]):
                count = lanes if one else max(1, (lanes + 1 - i) // 2)
                incoming[v].append(len(links))
                links.append((u, v, count, limit, one, avenue, math.dist(p, q) * 0.9 / limit))

    points = list(nodes)
    paths = []
    trips = []
    # Select distinct employment centres along the avenue, west to east.
    targets = sorted({min(jobs, key=lambda n: (abs(points[n][0] - x), n))
                      for x in range(-22000, 5000, 3000)})
    for job in targets:
        queue = [(0, job, -1)]
        done = {}
        while queue:
            cost, n, edge = heapq.heappop(queue)
            if n in done:
                continue
            route = 0
            if edge >= 0:
                paths.append((edge, done[links[edge][1]]))
                route = len(paths)
            done[n] = route
            for e in incoming[n]:
                u = links[e][0]
                if u not in done:
                    heapq.heappush(queue, (cost + links[e][-1], u, e))
        for home in sorted(homes):
            if home in done and math.dist(points[home], points[job]) > 6000:
                trips.append(done[home])
    # Spread consecutive departures across homes and jobs.
    trips.sort(key=lambda r: (r * 2654435761) % (2**32))
    print(len(points), len(links), len(paths), len(trips), len(targets))
    data = bytearray(struct.pack('<4s4I', b'RIO1', len(points), len(links), len(paths), len(trips)))
    for x, z in points:
        data.extend(struct.pack('<HH', x + 32768, z + 32768))
    for a, b, count, limit, one, avenue, _ in links:
        junction = len(neighbours[b]) >= 3
        flags = one + 2 * avenue + 4 * junction
        data.extend(struct.pack('<HHBBB', a, b, count, limit, flags))
    for edge, tail in paths:
        data.extend(struct.pack('<HI', edge, tail))
    for r in trips:
        data.extend(struct.pack('<I', r))
    return data


if __name__ == '__main__':
    Path(sys.argv[2]).write_bytes(bake(json.loads(Path(sys.argv[1]).read_text())['elements']))
