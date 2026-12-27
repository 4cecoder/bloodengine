"""Gives GNM's body the toes of MakeHuman's (CC0): GNM's own feet have none. Each foot is cut just behind where toes begin, and
MakeHuman's toes are fitted to the cut and sewn on. The rest of GNM's body stays exactly as it was. What GNM knows of each place on the foot (how it follows joints, how people differ) is carried
over to the new skin there."""

import numpy as np

CUT = 0.052  # Where along the foot, from the heel forwards, in metres in GNM's space.
PER_VERTEX = {"template_vertex_positions": 0, "vertex_identity_basis": 1, "expression_basis": 1, "skinning_weights": 1,
              "deformation_rig/skinning_weights": 1, "vertex_groups": 1}


def read_body(path):
    """The vertices and four-sided faces of the body in MakeHuman's base.obj, 1.7 m tall and standing on the ground."""
    points, faces, group = [], [], ""
    with open(path) as file:
        for line in file:
            word = line.split()
            if not word:
                continue
            if word[0] == "v":
                points.append([float(x) for x in word[1:4]])
            elif word[0] == "g":
                group = word[1]
            elif word[0] == "f" and group == "body":
                faces.append([int(x.split("/")[0]) - 1 for x in word[1:5]])
    points, faces = np.array(points), np.array(faces)
    y = points[np.unique(faces), 1]
    return (points - [0, y.min(), 0]) * 1.7 / (y.max() - y.min()), faces


def compact(points, faces):
    used, index = np.unique(faces, return_inverse=True)
    return points[used], index.reshape(faces.shape)


def catmull_clark(points, quads):
    """One step of smooth subdivision. Edges with one face stay where they are, as a line."""
    edges = np.sort(np.stack([quads, np.roll(quads, -1, 1)], 2).reshape(-1, 2), 1)
    unique, which, count = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
    which, n = which.reshape(-1, 4), len(points)
    face = points[quads].mean(1)
    around = np.zeros((len(unique), 3))
    np.add.at(around, which.ravel(), np.repeat(face, 4, 0))
    middle = points[unique].mean(1)
    rim = count == 1
    edge = np.where(rim[:, None], middle, (points[unique].sum(1) + around) / 4)
    faces_sum, edge_sum, valence = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n)
    np.add.at(faces_sum, quads.ravel(), np.repeat(face, 4, 0))
    np.add.at(valence, quads.ravel(), 1)
    ends = np.zeros(n)
    for i in range(2):
        np.add.at(edge_sum, unique[:, i], middle)
        np.add.at(ends, unique[:, i], 1)
    v = np.maximum(valence, 1)[:, None]
    moved = (faces_sum / v + 2 * edge_sum / np.maximum(ends, 1)[:, None] + (v - 3) * points) / v
    on_rim = np.zeros(n, bool)
    on_rim[unique[rim]] = True
    moved[on_rim] = points[on_rim]
    e, f = n + which, (n + len(unique) + np.arange(len(quads)))[:, None]
    back = np.roll(e, 1, 1)
    new = np.stack([quads, e, np.broadcast_to(f, quads.shape), back], 2).reshape(-1, 4)
    return np.concatenate([moved, edge, face]), new


def rim_of(triangles):
    """The one loop of edges that have a triangle on one side only, in the order those triangles go round it."""
    edges = np.stack([triangles, np.roll(triangles, -1, 1)], 2).reshape(-1, 2)
    have = set(map(tuple, edges))
    after = {a: b for a, b in map(tuple, edges) if (b, a) not in have}
    first = next(iter(after))
    loop = [first]
    while after[loop[-1]] != first:
        loop.append(after[loop[-1]])
    if len(loop) != len(after):
        raise ValueError(f"the cut has more than one edge: {len(loop)} of {len(after)}")
    return np.array(loop)


def split(quads):
    return np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])


def along(points, start):
    """How far round a closed loop each of its points is, 0 to 1, from the angle `start` (0 is the top)."""
    length = np.linalg.norm(np.roll(points, -1, 0) - points, axis=1)
    far = np.concatenate([[0], np.cumsum(length)[:-1]]) / length.sum()
    return (far - far[start]) % 1.0


def sample(points, places, wanted):
    order = np.argsort(places)
    x = np.concatenate([places[order], [1.0]])
    y = np.concatenate([points[order], points[order[:1]]])
    return np.stack([np.interp(wanted, x, y[:, i]) for i in range(3)], 1)


def sew(a, b, at_a, at_b):
    """Triangles between two loops that go the same way round, given how far round each vertex is."""
    a, at_a = a[np.argsort(at_a)], np.sort(at_a)
    b, at_b = b[np.argsort(at_b)], np.sort(at_b)
    i = j = 0
    out = []
    while i < len(a) or j < len(b):
        next_a = at_a[i + 1] if i + 1 < len(a) else 1.0 if i < len(a) else 2.0
        next_b = at_b[j + 1] if j + 1 < len(b) else 1.0 if j < len(b) else 2.0
        if next_a <= next_b:
            out.append([a[i % len(a)], b[j % len(b)], a[(i + 1) % len(a)]])
            i += 1
        else:
            out.append([a[i % len(a)], b[j % len(b)], b[(j + 1) % len(b)]])
            j += 1
    return np.array(out)[:, ::-1]  # Facing out


def fit(gnm, triangles, foot, quads):
    """One left foot: GNM's triangles without the front of theirs, MakeHuman's front fitted to the cut, and the seam."""
    is_foot = (gnm[:, 0] > 0) & (gnm[:, 1] < 0.12)
    gone = (is_foot & (gnm[:, 2] > CUT))[triangles].any(1)
    kept, cut_off = triangles[~gone], triangles[gone]
    rim = rim_of(cut_off)
    low, high = (np.stack([p.min(0), p.max(0)]) for p in (gnm[is_foot & (gnm[:, 1] < 0.03)], foot[foot[:, 1] < 0.03]))
    size = (low[1] - low[0]) / (high[1] - high[0])
    size[1] = 1.0
    foot = (foot - high[0]) * size + low[0]
    front = (foot[:, 2] > CUT + 0.006)[quads].all(1)
    points, quads = compact(foot, quads[front])
    for _ in range(2):
        points, quads = catmull_clark(points, quads)
    new = split(quads)
    new_rim = rim_of(new)
    # Both loops from their highest point, the same way round.
    g, m = gnm[rim], points[new_rim]
    at_g, at_m = along(g, g[:, 1].argmax()), along(m, m[:, 1].argmax())
    pull = sample(g, at_g, at_m) - m
    pull[:, 2] += 0.004  # Leave room for the seam
    # The fit fades out towards the toes.
    near = ((points[:, None] - m[None]) ** 2).sum(2)
    weight = 1 / (near + 1e-7) ** 2
    weight /= weight.sum(1, keepdims=True)
    fade = np.clip(1 - (points[:, 2] - CUT) / 0.03, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    points = points + (weight @ pull) * fade[:, None]
    seam = sew(rim, new_rim + len(gnm), at_g, at_m)
    new = np.concatenate([new + len(gnm), seam])
    # Even out the join: only new vertices move, and less further from it.
    whole = np.concatenate([gnm, points])
    edges = np.unique(np.sort(np.stack([new, np.roll(new, -1, 1)], 2).reshape(-1, 2), 1), axis=0)
    both = np.concatenate([edges, edges[:, ::-1]])
    count = np.maximum(np.bincount(both[:, 0], minlength=len(whole)), 1)[:, None]
    move = np.zeros(len(whole))
    move[len(gnm):] = np.clip(1 - np.sqrt(near.min(1)) / 0.012, 0, 1)
    for _ in range(8):
        total = np.zeros_like(whole)
        np.add.at(total, both[:, 0], whole[both[:, 1]])
        whole += move[:, None] * 0.5 * (total / count - whole)
    return kept, cut_off, whole[len(gnm):], new


def spread(source, wanted):
    """For each wanted point, its nearest eight source points and how much each counts."""
    who, much = [], []
    for part in np.array_split(wanted, max(1, len(wanted) // 2000)):
        far = ((part[:, None] - source[None]) ** 2).sum(2)
        near = np.argpartition(far, 8, 1)[:, :8]
        w = 1 / (np.take_along_axis(far, near, 1) + 4e-6)
        who.append(near)
        much.append(w / w.sum(1, keepdims=True))
    return np.concatenate(who), np.concatenate(much)


def give_feet(data, base_obj):
    data = dict(data)
    foot, quads = read_body(base_obj)
    quads = quads[((foot[:, 0] > 0) & (foot[:, 1] < 0.12))[quads].all(1)]
    foot, quads = compact(foot, quads)
    triangles, uvs = data["triangles"], data["triangle_uvs"]
    for side in (1, -1):
        gnm = data["template_vertex_positions"].astype(np.float64) * [side, 1, 1]
        # A mirrored foot has its triangles inside out: turn them round, and back at the end.
        faces = triangles if side == 1 else triangles[:, ::-1]
        _, cut_off, points, new = fit(gnm, faces, foot, quads)
        gone = ((gnm[:, 0] > 0) & (gnm[:, 1] < 0.12) & (gnm[:, 2] > CUT))[triangles].any(1)
        skin = np.unique(cut_off)
        who, much = spread(gnm[skin], points)
        who = skin[who]
        for name, axis in PER_VERTEX.items():
            if name not in data:
                continue
            if name == "template_vertex_positions":
                added = points * [side, 1, 1]
            else:
                added = np.moveaxis(np.einsum("nk...,nk->n...", np.moveaxis(data[name], axis, 0)[who], much), 0, axis)
            data[name] = np.concatenate([data[name], added.astype(data[name].dtype)], axis)
        place = np.zeros((len(gnm) + len(points), 2), uvs.dtype)
        place[triangles.ravel()] = uvs.reshape(-1, 2)
        place[len(gnm):] = np.einsum("nkd,nk->nd", place[who], much)
        new = new if side == 1 else new[:, ::-1]
        triangles = np.concatenate([triangles[~gone], new])
        uvs = np.concatenate([uvs[~gone], place[new]])
    used, index = np.unique(triangles, return_inverse=True)
    for name, axis in PER_VERTEX.items():
        if name in data:
            data[name] = np.take(data[name], used, axis)
    data["triangles"], data["triangle_uvs"] = index.reshape(-1, 3), uvs
    return data
