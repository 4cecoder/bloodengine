"""Turns Google's GNM weights (.npz) into the file engine/human loads.

usage: convert.py gnm_body.npz out.behuman [head_sparse_68.txt | base.obj]

With MakeHuman's base.obj the body gets its feet, which have toes (see feet.py).

Little-endian. Blendshapes are nearly all of the model, and most move only part of the mesh: each keeps
the runs of vertices it moves, as 16-bit fractions of its largest move (off by under 4 micrometres).
"""

import sys

import numpy as np

from feet import give_feet
from hands import ease_hands

MAGIC = b"BEHUMAN2"


# What each part of the mesh is made of, in engine/human's `Material` order. From GNM's gnm_udim.py: a face is
# in a material if all its corners are in all of the groups, or for teeth, in either.
MATERIALS = [
    (np.logical_and, ["skin"]),
    (np.logical_and, ["left_eye", "eye_interiors"]), (np.logical_and, ["left_eye", "eye_exteriors"]),
    (np.logical_and, ["right_eye", "eye_interiors"]), (np.logical_and, ["right_eye", "eye_exteriors"]),
    (np.logical_or, ["upper_teeth_and_gums", "lower_teeth_and_gums"]),
    (np.logical_and, ["tongue"]),
]


def names(values):
    out = b""
    for value in values:
        text = str(value).encode()
        out += np.uint32(len(text)).tobytes() + text
    return out


def shape(delta):
    """One blendshape, (V, 3): its scale, its runs of vertices, and their moves."""
    moved = np.concatenate([[False], (delta != 0).any(axis=1), [False]]).astype(np.int8)
    edges = np.flatnonzero(np.diff(moved))
    starts, ends = edges[::2], edges[1::2]
    scale = np.abs(delta).max() / 32767.0
    kept = delta[moved[1:-1].astype(bool)]
    packed = np.rint(kept / scale) if len(kept) else kept
    runs = np.stack([starts, ends - starts], axis=1)
    return (np.float32(scale).tobytes() + np.uint32(len(runs)).tobytes()
            + runs.astype("<u4").tobytes() + packed.astype("<i2").tobytes())


def joint_shape(delta):
    """How one identity component moves the joints, (J, 3): only those it moves."""
    joints = np.flatnonzero((delta != 0).any(axis=1))
    out = np.uint32(len(joints)).tobytes()
    for joint in joints:
        out += np.uint32(joint).tobytes() + delta[joint].astype("<f4").tobytes()
    return out


def surface(data):
    """The mesh for a GPU: a corner for each texture coordinate a vertex has, and triangles by material."""
    groups = dict(zip(map(str, data["vertex_group_names"]), data["vertex_groups"] > 1e-4))
    triangles = data["triangles"]
    material = np.full(len(triangles), -1)
    for i, (both, wanted) in enumerate(MATERIALS):
        inside = both.reduce([groups[name] for name in wanted])[triangles].all(axis=1)
        if (material[inside] != -1).any():
            raise ValueError("a triangle is in two materials")
        material[inside] = i
    if (material == -1).any():
        raise ValueError("a triangle is in no material")
    order = np.argsort(material, kind="stable")
    corner = np.zeros(triangles.size, [("vertex", "<u4"), ("u", "<f4"), ("v", "<f4")])
    corner["vertex"] = triangles[order].ravel()
    corner["u"], corner["v"] = data["triangle_uvs"][order].reshape(-1, 2).T
    corners, indices = np.unique(corner, return_inverse=True)
    masks = sum(group.astype("<u8") << np.uint64(i) for i, group in enumerate(groups.values()))
    return corners, indices, np.bincount(material, minlength=len(MATERIALS)), masks


def convert(data, landmarks=np.zeros((0, 6))):
    if "deformation_rig" in data:
        raise ValueError("flatten deformation_rig first, or its twist joints would be lost")
    joints = len(data["joint_names"])
    vertices = len(data["template_vertex_positions"])
    if "deformation_rig/skinning_weights" in data:
        weights = data["deformation_rig/skinning_weights"]
        follows = data["deformation_rig/control_joint_indices"]
        drivers = data["deformation_rig/twist_driver_indices"]
        fractions = data["deformation_rig/twist_fractions"]
    else:
        weights = data["skinning_weights"]
        follows, drivers, fractions = np.arange(joints), np.full(joints, -1), np.zeros(joints)
    if "pose_correctives_regressor" in data and np.any(data["pose_correctives_regressor"]):
        raise SystemExit("this model has pose correctives, which engine/human doesn't apply")
    bone_aligned = str(data["rotation_frame"]) == "bone_aligned" if "rotation_frame" in data else False
    skeletal = data["skeletal_pca_mapping"] if "skeletal_pca_mapping" in data else np.zeros((0, 0))
    identity, expression = data["vertex_identity_basis"], data["expression_basis"]
    vertex, joint = np.nonzero(weights.T)  # Vertex by vertex
    starts = np.concatenate([[0], np.cumsum(np.bincount(vertex, minlength=vertices))])
    corners, indices, parts_sizes, masks = surface(data)
    header = [vertices, joints, len(follows), len(identity), len(expression), len(data["triangles"]),
              len(vertex), len(skeletal), int(bone_aligned), len(corners),
              len(data["vertex_group_names"]), len(landmarks)]
    parts = [MAGIC, np.array(header, "<u4").tobytes()]
    for values, kind in [
        (data["template_vertex_positions"], "<f4"), (data["template_joint_positions"], "<f4"),
        (data["joint_parent_indices"], "<i4"), (data["bone_aligned_template_joint_orientations"], "<f4"),
        (follows, "<i4"), (drivers, "<i4"), (fractions, "<f4"),
        (starts, "<u4"), (joint, "<u4"), (weights.T[vertex, joint], "<f4"),
        (corners["vertex"], "<u4"), (corners["u"], "<f4"), (corners["v"], "<f4"),
        (indices, "<u4"), (parts_sizes, "<u4"), (masks, "<u8"),
        (landmarks[:, ::2], "<u4"), (landmarks[:, 1::2], "<f4"), (skeletal, "<f4"),
    ]:
        parts.append(np.ascontiguousarray(values).astype(kind).tobytes())
    parts += [names(data["joint_names"]), names(data["identity_names"]), names(data["expression_names"]),
              names(data["vertex_group_names"])]
    parts += [joint_shape(delta) for delta in data["joint_identity_basis"]]
    parts += [shape(delta) for delta in identity]
    parts += [shape(delta) for delta in expression]
    return b"".join(parts)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    with np.load(sys.argv[1], allow_pickle=False) as npz:
        extra = sys.argv[3] if len(sys.argv) == 4 else ""
        points = np.loadtxt(extra) if extra.endswith(".txt") else np.zeros((0, 6))
        data = {key: npz[key] for key in npz.files}
        result = convert(ease_hands(give_feet(data, extra)) if extra.endswith(".obj") else data, points)
    with open(sys.argv[2], "wb") as out:
        out.write(result)
    print(f"{sys.argv[2]}: {len(result) / 1e6:.1f} MB")
