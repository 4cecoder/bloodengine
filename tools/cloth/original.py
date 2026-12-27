"""NeDO's own code, run on this machine's CPU, for tools/cloth/reference.py and tools/cloth/sheet.py.

NeDO wants an NVIDIA card: its contact search is written in Triton and its fast network in Triton too. Everything
else (the energy gradients, the truncation, the network in PyTorch) is Warp and PyTorch and runs on the CPU, so
here Triton is a stand-in that is never called, and three things are replaced:

  * the contact search, by `BruteDetector`: every vertex and triangle, every pair of edges, nearer than the query
    radius and not neighbours in the mesh (what NeDO's search finds, found the slow way)
  * the body, by `CapsuleBody`: NeDO asks a closed mesh for the nearest point and normal; ours is capsules and a floor
  * the gradient, by summing the energy's terms (`Energy._evaluate`), because `Energy.gradient` uses CUDA bit tricks

Nothing is written into reference/nedo. Use `python -B`.
"""

import sys
from unittest import mock

sys.dont_write_bytecode = True

NEDO = None


def setup(nedo_dir):
    """Puts NeDO on the path, with Triton stubbed out."""
    global NEDO
    NEDO = nedo_dir
    for name in ["triton", "triton.language", "triton.language.extra", "triton.language.extra.cuda",
                 "triton.language.extra.cuda.libdevice"]:
        sys.modules[name] = mock.MagicMock()
    sys.path.insert(0, nedo_dir)
    import warp as wp
    from nedo import warp_utils

    def launch(self, kernel, count, inputs, *, device=None):
        """Warp's CPU device has no streams: launch straight away."""
        dev = warp_utils._arg_device(inputs[0]) if device is None else device
        wp.launch(kernel, count, inputs=[warp_utils._to_warp_arg(v) for v in inputs], device=dev)

    warp_utils.KernelLauncher.launch = launch


import numpy as np  # noqa: E402


def closest_on_triangle(p, a, b, c):
    """Ericson's closest point on a triangle, in float64: used only to decide which pairs are near."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return a
    bp = p - b
    d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return a + ab * (d1 / (d1 - d3))
    cp = p - c
    d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return a + ac * (d2 / (d2 - d6))
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))
    denom = 1.0 / (va + vb + vc)
    return a + ab * (vb * denom) + ac * (vc * denom)


def segment_distance(p1, q1, p2, q2):
    """The distance between two segments, in float64."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    if a <= 1e-30 and e <= 1e-30:
        return float(np.linalg.norm(r))
    if a <= 1e-30:
        s, t = 0.0, min(max(f / e, 0.0), 1.0)
    else:
        c = d1 @ r
        if e <= 1e-30:
            t, s = 0.0, min(max(-c / a, 0.0), 1.0)
        else:
            b = d1 @ d2
            denom = a * e - b * b
            s = min(max((b * f - c * e) / denom, 0.0), 1.0) if denom != 0 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, min(max(-c / a, 0.0), 1.0)
            elif t > 1:
                t, s = 1.0, min(max((b - c) / a, 0.0), 1.0)
    return float(np.linalg.norm((p1 + d1 * s) - (p2 + d2 * t)))


class BruteDetector:
    """Every pair nearer than the radius that the mesh does not exclude, found by looking at all of them."""

    def __init__(self, model):
        import torch
        self.torch = torch
        self.model = model
        self.config = None

    def pairs(self, positions, radius):
        torch = self.torch
        m = self.model
        x = positions.detach().double().cpu().numpy()
        faces = m.faces.cpu().numpy()
        edges = m.edges.cpu().numpy()
        nf, ne = len(faces), len(edges)
        vt_skip = set(m.vertex_triangle_filter.cpu().numpy().tolist())
        ee_skip = set(m.edge_edge_filter.cpu().numpy().tolist())
        vv, ff = [], []
        for v in range(len(x)):
            for f in range(nf):
                if v * nf + f in vt_skip:
                    continue
                a, b, c = x[faces[f]]
                if np.linalg.norm(x[v] - closest_on_triangle(x[v], a, b, c)) < radius:
                    vv.append(v)
                    ff.append(f)
        ea, eb = [], []
        for i in range(ne):
            for j in range(i + 1, ne):
                if i * ne + j in ee_skip:
                    continue
                if segment_distance(x[edges[i, 0]], x[edges[i, 1]], x[edges[j, 0]], x[edges[j, 1]]) < radius:
                    ea.append(i)
                    eb.append(j)
        return vv, ff, ea, eb

    def detect(self, positions, radius, *, edge_eps=None, capture=True):
        from nedo.state import ContactPairs
        vv, ff, ea, eb = self.pairs(positions, radius)
        t = lambda l: self.torch.tensor(l, dtype=self.torch.int32)
        return ContactPairs(t(vv), t(ff), t(ea), t(eb))


class CapsuleBody:
    """The body as capsules and a floor, asking for the planes the way NeDO's collider mesh does.

    Shapes are rows of 8 numbers: a (3), b (3), radius, floor (1 if it is the floor: the plane through a.y, up).
    `query(positions, body_next, body_current)` returns NeDO's ContactPlanes: for each vertex and shape the closest
    point on the next shape, how that point moved, and the outward normal.
    """

    def __init__(self):
        import torch
        self.torch = torch

    def planes_numpy(self, x, now, nxt):
        x = x.astype(np.float32)
        n, s = len(x), len(nxt)
        pts = np.zeros((n, s, 3), np.float32)
        mot = np.zeros((n, s, 3), np.float32)
        nor = np.zeros((n, s, 3), np.float32)
        for k in range(s):
            a, b, r, floor = nxt[k, 0:3], nxt[k, 3:6], nxt[k, 6], nxt[k, 7]
            a0, b0 = now[k, 0:3], now[k, 3:6]
            if floor:
                pts[:, k] = np.stack([x[:, 0], np.full(n, a[1], np.float32), x[:, 2]], 1)
                mot[:, k] = np.array([0, a[1] - a0[1], 0], np.float32)
                nor[:, k] = np.array([0, 1, 0], np.float32)
                continue
            axis = (b - a).astype(np.float32)
            l2 = np.float32(axis @ axis)
            for i in range(n):
                t = np.float32(0.0)
                if l2 > 0:
                    t = np.float32(np.clip(np.float32((x[i] - a) @ axis) / l2, 0.0, 1.0))
                on = (a + axis * t).astype(np.float32)
                rel = (x[i] - on).astype(np.float32)
                d = np.float32(np.sqrt(np.float32(rel @ rel)))
                nm = (rel / d).astype(np.float32) if d > 1e-7 else np.array([0, 1, 0], np.float32)
                pts[i, k] = (on + nm * r).astype(np.float32)
                nor[i, k] = nm
                mot[i, k] = ((a - a0) * (np.float32(1.0) - t) + (b - b0) * t).astype(np.float32)
        return pts, mot, nor

    def query(self, positions, body_next, body_current, **kwargs):
        from nedo.state import ContactPlanes
        torch = self.torch
        pts, mot, nor = self.planes_numpy(positions.detach().cpu().numpy(), body_current.cpu().numpy(), body_next.cpu().numpy())
        return ContactPlanes(torch.from_numpy(pts), torch.from_numpy(mot), torch.from_numpy(nor))


def make_solver_class():
    """A Solver that runs on the CPU: no fused Triton network, and the gradient as the sum of the energy's terms."""
    import torch
    from nedo.solver.solver import Solver

    class CpuSolver(Solver):
        def inference_network(self):
            return self.network

        def network_inputs(self, state, candidate, *, body_stiffness=None, cloth_stiffness=None):
            _, grads = self.energy._evaluate(
                candidate, state.inertial, state.positions, state.body_contact,
                cloth_pairs=state.collision_snapshot.contacts, cloth_stiffness=cloth_stiffness,
                body_stiffness=body_stiffness, compute_gradients=True)
            return {"gradient": grads.sum(0)[None], "history": state.history, "pinned": self.model.pinned, "graph": self.graph}

    return CpuSolver
