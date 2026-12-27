"""Runs Google's own GNM code and saves what it gives, for engine/human's tests.

usage: golden.py model gnm.npz out_name [--full]   (add --full to keep every vertex)
       golden.py net out_name [decoder.npz]        (without a decoder, makes up a small one)

A model writes out_name.behuman and out_name.cases: inputs, and the vertices, normals and landmarks Google's
code gives. A net writes out_name.benet and out_name.cases: inputs and outputs.
"""

import sys
import tempfile

import numpy as np

import convert
import nets
from gnm.shape import gnm_landmarks, gnm_numpy, semantic_sampler


def save(name, *arrays):
    with open(name, "wb") as file:
        for values in arrays:
            file.write(values if isinstance(values, bytes) else np.ascontiguousarray(values).astype("<f4").tobytes())


def model(path, out, full):
    whole, gnm = gnm_numpy.GNM.from_custom_file(path), gnm_numpy.GNM.from_custom_file(path)
    points = np.zeros((0, 6))
    sparse = gnm_landmarks.GNMLandmarksType.HEAD_SPARSE_68
    if gnm.num_joints == 4:
        config = gnm_landmarks.load_landmarks(sparse)
        points = np.stack([config.indices, config.weights], axis=2).reshape(-1, 6).astype(np.float64)
    keep = np.arange(gnm.num_vertices)
    if not full:
        # A few triangles of every material, vertices from all over the mesh, and the landmarks
        tiles = gnm.triangle_udim_tiles
        some = np.concatenate([np.flatnonzero(tiles == tile)[:12] for tile in np.unique(tiles)])
        keep = np.unique(np.concatenate([gnm.triangles[some].ravel(), keep[:: len(keep) // 60], points[:, ::2].ravel()]))
        keep = keep.astype(np.int64)
        points[:, ::2] = np.searchsorted(keep, points[:, ::2])
        gnm.prune_vertices(keep)
    data = {key: value for key, value in gnm.to_numpy_data_dict().items() if value is not None}
    if "deformation_rig" in data:
        data.update(data.pop("deformation_rig").to_flat_dict())
    corners, indices, sizes, _ = convert.surface(data)
    # The corners must give back Google's triangles, texture coordinates and materials.
    order = np.argsort(gnm.triangle_udim_tiles, kind="stable")
    assert (corners["vertex"][indices].reshape(-1, 3) == gnm.triangles[order]).all()
    uvs = np.stack([corners["u"], corners["v"]], axis=1)[indices].reshape(-1, 3, 2)
    assert (uvs == gnm.triangle_uvs[order]).all()
    assert (sizes == np.bincount(gnm.triangle_udim_tiles - 1001, minlength=7)).all()
    save(out + ".behuman", convert.convert(data, points))
    random = np.random.default_rng(4)
    cases = []
    for amount, turn in [(0, 0), (1, 0), (0, 0.6), (1, 0.3), (1, 1.5)]:
        identity = (amount * random.standard_normal(gnm.identity_dim)).astype(np.float32)
        skeletal = getattr(gnm, "skeletal_pca_mapping", None)
        if skeletal is not None:
            identity[: len(skeletal)] = identity[: len(skeletal)] @ skeletal
        expression = (amount * random.standard_normal(gnm.expression_dim)).astype(np.float32)
        rotations = (turn * random.standard_normal((gnm.num_joints, 3))).astype(np.float32)
        translation = (amount * random.standard_normal(3)).astype(np.float32)
        posed = dict(identity=identity, expression=expression, rotations=rotations, translation=translation)
        if len(points):
            vertices, landmarks = whole.vertices_and_landmarks(sparse, **posed)
        else:
            vertices, landmarks = whole(**posed), np.zeros((0, 3))
        normals = np.nan_to_num(gnm.compute_vertex_normals(vertices[keep]))
        cases += [identity, expression, rotations, translation, vertices[keep], normals, landmarks]
    save(out + ".cases", *cases)


def net(out, path):
    random = np.random.default_rng(4)
    inputs = {20: nets.FACES, 6: nets.PEOPLE}
    if path is None:
        sizes = [9, 16, 12, 5]
        made = {"latent_dim": 6, "condition_dim": 3, "activations": np.array(["relu", "relu", "linear"])}
        for i in range(3):
            made[f"kernel_{i}"] = random.standard_normal((sizes[i], sizes[i + 1])).astype(np.float32)
            made[f"bias_{i}"] = random.standard_normal(sizes[i + 1]).astype(np.float32)
        path = tempfile.mkdtemp() + "/made.npz"
        np.savez(path, **made)
        inputs[3] = ["one", "two", "three"]
    theirs = semantic_sampler._MlpDecoder(path)
    outputs = theirs.output_shape[1]
    save(out + ".benet", nets.decoder(np.load(path), inputs[theirs.condition_dim], [f"out_{i}" for i in range(outputs)]))
    cases = []
    for _ in range(8):
        given = random.standard_normal((1, theirs.latent_dim + theirs.condition_dim)).astype(np.float32)
        cases += [given, theirs.predict([given])]
    save(out + ".cases", *cases)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) in (3, 4) and args[0] == "model":
        model(args[1], args[2], args[3:] == ["--full"])
    elif len(args) in (2, 3) and args[0] == "net":
        net(args[1], args[2] if len(args) == 3 else None)
    else:
        raise SystemExit(__doc__)
