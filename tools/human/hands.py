"""Evens out how the skin of the hands follows the fingers' joints.

GNM's weights change from one finger joint to the next within about 2 mm of skin, so that a closed fist tears the skin at the
knuckles: some edges of the mesh grow to four times their length. Real skin gives over a centimetre or so. Each vertex of the hand takes
half of its neighbours' mean, `ROUNDS` times: the longest edge of a fist goes from 4.3 to 2.6 times its length, those of more than twice
from 23 to 3 of 7,882, and the knuckles keep their shape. More rounds make the fingers bend like tubes.

That leaves the skin between thumb and palm, which a grip still pulled to four times its length. So the hand is then closed on a can, a glass and a
coconut (`GRIPS`) and half closed, and wherever skin is pulled or squeezed by more than a quarter, its weights are evened out further, and only there.
"""

import numpy as np

ROUNDS = 8
INFLUENCES = 8
# The fifteen finger joints' turns (thumb to little finger, from the root; axis times angle, across the knuckles, along the fingers, out of the palm)
# round a 22 mm and a 38 mm cylinder and a 70 mm coconut, from tools/human/grips.py.
GRIPS = np.array([
    [-0.377, -0.955, -0.098, 0.000, 0.000, 0.000, 0.041, -0.374, 0.409, 0.485, -0.041, 0.313, 1.123, -0.222, 0.000, 0.365, -0.072, 0.000, 0.497, -0.061, 0.168, 1.143, -0.222, 0.000, 0.745, -0.145, 0.000, 0.264, -0.049, -0.098, 1.067, -0.170, 0.000, 0.775, -0.123, 0.000, -0.109, 0.042, -0.218, 0.896, -0.096, 0.000, 0.546, -0.058, 0.000],
    [-0.084, -1.045, -0.276, 0.000, 0.000, 0.000, 0.026, -0.243, 0.266, 0.326, -0.035, 0.314, 0.624, -0.123, 0.000, 0.264, -0.052, 0.000, 0.385, -0.045, 0.194, 0.610, -0.118, 0.000, 0.648, -0.126, 0.000, 0.252, -0.040, 0.006, 0.589, -0.094, 0.000, 0.560, -0.089, 0.000, -0.047, 0.019, -0.132, 0.522, -0.056, 0.000, 0.447, -0.048, 0.000],
    [0.182, -0.608, -0.721, 0.000, 0.000, 0.000, 0.026, -0.237, 0.259, 0.386, -0.108, -0.242, 0.210, -0.041, 0.000, 0.133, -0.026, 0.000, 0.320, -0.096, -0.271, 0.242, -0.047, 0.000, 0.345, -0.067, 0.000, 0.198, -0.044, -0.314, 0.247, -0.039, 0.000, 0.294, -0.047, 0.000, 0.033, 0.017, -0.314, 0.192, -0.021, 0.000, 0.276, -0.030, 0.000],
])


def ease_hands(data):
    """`data` with the hands' skinning weights evened out."""
    key = "deformation_rig/skinning_weights" if "deformation_rig/skinning_weights" in data else "skinning_weights"
    names = [str(n) for n in data["joint_names"]]
    follows = data["deformation_rig/control_joint_indices"] if "deformation_rig/control_joint_indices" in data else np.arange(len(names))
    hand = np.array(["_hand" in names[f] for f in follows])
    if not hand.any():
        return data
    data = shape_knuckles(data)
    weights = data[key].T.astype(np.float64)
    share = weights[:, hand].sum(axis=1)
    give = 0.5 * np.clip((share - 0.2) / 0.6, 0, 1)
    tris = data["triangles"]
    edges = np.unique(np.sort(np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1), axis=0)
    edges = np.vstack([edges, edges[:, ::-1]])
    edges = edges[(give[edges[:, 0]] > 0) & (edges[:, 0] != edges[:, 1])]
    rows, at = np.unique(edges[:, 0], return_inverse=True)
    count = np.bincount(at)[:, None]
    for _ in range(ROUNDS):
        mean = np.zeros((len(rows), weights.shape[1]))
        np.add.at(mean, at, weights[edges[:, 1]])
        weights[rows] += give[rows, None] * (mean / count - weights[rows])
    for side in ("right", "left"):
        ease_stretch(weights, data, names, side)
    eased = weights[rows]
    eased[eased < 0.004] = 0
    np.put_along_axis(eased, np.argsort(-eased, axis=1)[:, INFLUENCES:], 0, axis=1)
    out = dict(data)
    result = data[key].copy()
    result[:, rows] = (eased / eased.sum(axis=1, keepdims=True)).T
    out[key] = result
    return out


def shape_knuckles(data):
    """`data` with joints in its fingers: GNM's are smooth tubes, which look too long. A finger is widest at its middle joint, a little less so at the
    end one and slim between, and the knuckles stand up from the back of the hand. How much was chosen by eye."""
    names = [str(n) for n in data["joint_names"]]
    if "right_hand_index_1" not in names:
        return data
    joints = data["template_joint_positions"].astype(np.float64)
    points = data["template_vertex_positions"].astype(np.float64)
    weights = data["skinning_weights"]
    hill = lambda x, wide: np.exp(-((x / wide) ** 2))
    for side in ("right", "left"):
        at = lambda n: joints[names.index(f"{side}_hand{n}")]
        back = np.cross(at("_index_1") - at(""), at("_pinky_1") - at("")) * (1 if side == "left" else -1)
        back /= np.linalg.norm(back)
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            own = weights[[names.index(f"{side}_hand_{finger}_{k}") for k in (1, 2, 3, 4)]].sum(axis=0).astype(np.float64)
            ids = np.flatnonzero(own > 0.02)
            a, b, c, d = (at(f"_{finger}_{k}") for k in (1, 2, 3, 4))
            move = np.zeros((len(ids), 3))
            bends = [(c, d - b, 0.09, 0.0065)] if finger == "thumb" else [(b, c - a, 0.115, 0.0065), (c, d - b, 0.07, 0.005), ((a + b) / 2 + (b - a) * 0.12, b - a, -0.02, 0.008), ((b + c) / 2, c - b, -0.035, 0.006)]
            for joint, way, more, wide in bends:
                way = way / np.linalg.norm(way)
                off = points[ids] - joint
                along = off @ way
                off -= along[:, None] * way
                near = np.linalg.norm(off, axis=1) < 0.015
                if finger != "thumb":  # Wide at the sides and the back; on the palm's side a joint is a crease between two pads.
                    off -= 0.95 * np.minimum(off @ back, 0)[:, None] * back
                move += off * (more * hill(along, wide) * near * np.clip(own[ids] / 0.6, 0, 1))[:, None]
            points[ids] += move
            if finger != "thumb":
                way = (b - a) / np.linalg.norm(b - a)
                across = np.cross(way, back)
                off = points - a
                up = np.clip((off @ back) / 0.008, 0, 1) * (np.linalg.norm(off, axis=1) < 0.03)
                size = 0.0022 if finger != "pinky" else 0.0018
                points += (size * up * hill(off @ across, 0.0065) * hill(off @ way, 0.009))[:, None] * back
                # The hollow between this knuckle and the next.
                points -= (0.0009 * up * hill(np.abs(off @ across) - 0.0105, 0.004) * hill(off @ way, 0.009))[:, None] * back
    out = dict(data)
    out["template_vertex_positions"] = points.astype(data["template_vertex_positions"].dtype)
    return out


def turn(w):
    angle = np.linalg.norm(w)
    if angle < 1e-9:
        return np.eye(3)
    x, y, z = w / angle
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def ease_stretch(weights, data, names, side, rounds=60):
    """Evens out the weights of one hand, in place, where closing it stretches the skin."""
    flip = np.array([1.0 if side == "right" else -1.0, 1, 1])  # The left hand is worked out in a mirror.
    joints = data["template_joint_positions"] * flip
    fingers = [[names.index(f"{side}_hand_{f}_{k}") for k in (1, 2, 3, 4)] for f in ("thumb", "index", "middle", "ring", "pinky")]
    wrist = names.index(f"{side}_hand")
    columns = [wrist] + sum(fingers, [])
    unit = lambda v: v / np.linalg.norm(v)
    across = unit(joints[fingers[1][0]] - joints[fingers[4][0]])
    along = joints[fingers[2][0]] - joints[wrist]
    front = unit(along - across * (along @ across))
    face = unit(np.cross(across, front))
    if (joints[fingers[0][0]] - joints[wrist]) @ face < 0 and (joints[fingers[0][2]] - joints[wrist]) @ face < 0:
        face = -face
    frame = np.stack([across, front, face])
    at = (joints[columns] - joints[wrist]) @ frame.T
    share = weights[:, columns].sum(axis=1)
    ids = np.flatnonzero(share > 0.5)
    skin = (data["template_vertex_positions"][ids] * flip - joints[wrist]) @ frame.T
    w = weights[np.ix_(ids, columns)] / share[ids, None]
    place = np.full(len(weights), -1)
    place[ids] = np.arange(len(ids))
    tris = place[data["triangles"]]
    tris = tris[(tris >= 0).all(axis=1)]
    edges = np.unique(np.sort(np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1), axis=0)
    rest = np.maximum(np.linalg.norm(skin[edges[:, 0]] - skin[edges[:, 1]], axis=1), 1e-6)
    both = np.vstack([edges, edges[:, ::-1]])
    near = np.tile(1 / np.maximum(rest, 4e-4), 2)
    total = np.maximum(np.bincount(both[:, 0], near, len(ids)), 1e-9)

    poses = []
    for turns in [*GRIPS.reshape(-1, 5, 3, 3), 0.5 * GRIPS[0].reshape(5, 3, 3)]:
        r, p = [np.eye(3)] * 21, at.copy()
        for f in range(5):
            for k in range(4):
                i = 1 + f * 4 + k
                up = 0 if k == 0 else i - 1
                p[i] = p[up] + r[up] @ (at[i] - at[up])
                r[i] = r[up] @ turn(turns[f, k]) if k < 3 else r[up]
        poses.append((np.stack(r), p))
    free = np.clip((skin[:, 1] - 0.005) / 0.02, 0, 1)  # The wrist stays as it is, to meet the arm.
    for _ in range(rounds):
        pull = np.zeros(len(edges))
        for r, p in poses:
            now = np.einsum("vj,jab,vjb->va", w, r, skin[:, None] - at[None]) + w @ p
            pull = np.maximum(pull, np.abs(np.log(np.clip(np.linalg.norm(now[edges[:, 0]] - now[edges[:, 1]], axis=1) / rest, 0.05, 20))))
        hot = np.zeros(len(ids))
        np.maximum.at(hot, both[:, 0], np.tile(pull, 2))
        for _ in range(3):
            hot = np.maximum(hot, 0.8 * np.bincount(both[:, 0], near * hot[both[:, 1]], len(ids)) / total)
        give = 0.7 * free * np.clip((hot - 0.22) / 0.5, 0, 1)
        mean = np.stack([np.bincount(both[:, 0], near * w[both[:, 1], j], len(ids)) for j in range(w.shape[1])], axis=1) / total[:, None]
        w += give[:, None] * (mean - w)
    weights[np.ix_(ids, columns)] = w * share[ids, None]
