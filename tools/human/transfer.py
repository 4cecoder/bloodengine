"""Map GNM's head decoder into the different PCA basis used by its body."""
from pathlib import Path
import sys

import numpy as np


def transfer(folder):
    head, body = (np.load(folder / f"gnm_{kind}.npz") for kind in ("head", "body"))
    # Identical template points, apart from the two mesh origins. Recover
    # the translation from shared UVs, then use the whole face, including seams.
    def uv(f):
        return {tuple(t): i for t, i in zip(f["triangle_uvs"].reshape(-1, 2), f["triangles"].ravel())}

    a, b = uv(head), uv(body)
    p, q = head["template_vertex_positions"], body["template_vertex_positions"]
    shift = np.median([q[b[t]] - p[a[t]] for t in sorted(a.keys() & b.keys())], axis=0)
    grid = {tuple(np.rint(v * 10000)): i for i, v in enumerate(q)}
    skin = head["vertex_groups"][list(head["vertex_group_names"]).index("skin_exterior")]
    pairs = [(i, grid[k]) for i, v in enumerate(p + shift)
             if skin[i] and v[1] > 1.46 and (k := tuple(np.rint(v * 10000))) in grid]
    if len(pairs) < 2000:
        raise ValueError("GNM templates do not correspond")
    i, j = zip(*pairs)
    basis = [k for k, name in enumerate(body["identity_names"]) if name.startswith("face_")]
    # Fit shape changes, excluding rigid translation of the head.
    def centred(x):
        x = x.astype(np.float64)
        return (x - x.mean(axis=1, keepdims=True)).reshape(len(x), -1).T
    x = centred(body["vertex_identity_basis"][basis][:, j])
    y = centred(head["vertex_identity_basis"][:, i])
    gram = x.T @ x
    fit = np.linalg.solve(gram + np.eye(len(basis)) * np.trace(gram) * 1e-5, x.T @ y)
    print(len(pairs), "points, relative residual", np.linalg.norm(x @ fit - y) / np.linalg.norm(y))
    print("row norms", np.percentile(np.linalg.norm(fit, axis=1), [0, 50, 100]))
    fit.astype("<f4").tofile(folder / "face_map.bin")


if __name__ == "__main__":
    transfer(Path(sys.argv[1]))
