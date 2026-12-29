"""Evens out how the skin of the hands follows the fingers' joints.

GNM's weights change from one finger joint to the next within about 2 mm of skin, so that a closed fist tears the skin at the
knuckles: some edges of the mesh grow to four times their length. Real skin gives over a centimetre or so. Each vertex of the hand takes
half of its neighbours' mean, `ROUNDS` times: the longest edge of a fist goes from 4.3 to 2.6 times its length, those of more than twice
from 23 to 3 of 7,882, and the knuckles keep their shape. More rounds make the fingers bend like tubes.
"""

import numpy as np

ROUNDS = 8
INFLUENCES = 8


def ease_hands(data):
    """`data` with the hands' skinning weights evened out."""
    key = "deformation_rig/skinning_weights" if "deformation_rig/skinning_weights" in data else "skinning_weights"
    names = [str(n) for n in data["joint_names"]]
    follows = data["deformation_rig/control_joint_indices"] if "deformation_rig/control_joint_indices" in data else np.arange(len(names))
    hand = np.array(["_hand" in names[f] for f in follows])
    if not hand.any():
        return data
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
    eased = weights[rows]
    eased[eased < 0.004] = 0
    np.put_along_axis(eased, np.argsort(-eased, axis=1)[:, INFLUENCES:], 0, axis=1)
    out = dict(data)
    result = data[key].copy()
    result[:, rows] = (eased / eased.sum(axis=1, keepdims=True)).T
    out[key] = result
    return out
