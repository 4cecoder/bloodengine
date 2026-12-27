"""Makes engine/cloth/fixtures: what NeDO's own code gives, for small meshes, for the Blood port to match.

usage: python -B reference.py reference/nedo engine/cloth/fixtures

Needs torch, numpy, scipy, trimesh and warp-lang (CPU is enough). NeDO runs as it is, but with the contact search,
the body and the fused network replaced as tools/cloth/original.py says. Writes `.becloth` files (tools/cloth/becloth.py):

  mesh.becloth     a 5x5 sheet: what ModelBuilder makes of it (edges, hinges, shape matrices, masses, filters, graph)
  terms.becloth    a stack of two sheets and a body, three samples: the gradient of each energy term
  net.becloth      one network step on that mesh, three cases, and the activation functions
  truncate.becloth the divide-and-truncate of a move, and the planes of the body
  frames.becloth   a sheet falling on a sphere over a floor: every vertex at every step, and the first step in pieces
"""

import math
import sys

import numpy as np

import becloth
import original

FIX = sys.argv[2] if len(sys.argv) > 2 else "engine/cloth/fixtures"
original.setup(sys.argv[1] if len(sys.argv) > 1 else "reference/nedo")

import torch  # noqa: E402

torch.set_num_threads(1)
torch.manual_seed(0)

from nedo.config import Material, PhysicsConfig, SolverConfig, load_checkpoint  # noqa: E402
from nedo.energy.physical import Energy  # noqa: E402
from nedo.model import ModelBuilder  # noqa: E402
from nedo.nn.network import LearnedOptimizer, MeshGraph  # noqa: E402
from nedo.collision.dat import DAT  # noqa: E402
from nedo.state import ContactPairs, ContactSnapshot, Control, History, State  # noqa: E402

F32 = lambda v: float(np.float32(v))

# NeDO's config.yaml, with the numbers that Blood holds as f32 rounded to f32, so both sides compute from the same values.
MATERIAL = Material()
PHYSICS = PhysicsConfig(dt=F32(1 / 300))
SOLVER = SolverConfig(iterations=30, cuda_graph=False, reuse_contacts=True, dat=True, query_radius=F32(0.02),
                      dat_gamma=F32(0.85), edge_eps=F32(1e-5), collision_backend="counting", initialization="adaptive")


def grid(n, side, y=0.0, jitter=0.0, rng=None, flip=True):
    """An n x n grid of vertices in the xz plane, two triangles a square, the diagonal alternating if `flip`."""
    u = np.linspace(-side / 2, side / 2, n)
    x, z = np.meshgrid(u, u, indexing="ij")
    p = np.stack((x, np.full_like(x, y), z), -1).reshape(-1, 3)
    if jitter:
        p = p + rng.uniform(-jitter, jitter, p.shape)
    faces = []
    for i in range(n - 1):
        for j in range(n - 1):
            a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j, (i + 1) * n + j + 1
            if flip and (i + j) % 2:
                faces += [[a, b, c], [b, d, c]]
            else:
                faces += [[a, d, c], [a, b, d]]
    return p.astype(np.float32), np.array(faces, dtype=np.int64)


def build(rest, faces, pinned=None):
    pin = None if pinned is None else torch.zeros(len(rest), dtype=torch.bool)
    if pinned is not None:
        pin[list(pinned)] = True
    return ModelBuilder(torch.from_numpy(rest), torch.from_numpy(faces), pinned=pin).build(MATERIAL, PHYSICS, filter_rings=2)


def tt(a):
    return a.detach().cpu().numpy().astype(np.float32)


def model_arrays(prefix, m):
    """What the Blood side builds for itself from the rest shape and the faces."""
    graph = MeshGraph.build(torch.cat((m.edges.T, m.edges.T.flip(0), torch.arange(len(m.rest)).expand(2, -1)), 1), len(m.rest))
    return [
        (prefix + "edges", tt(m.edges)), (prefix + "hinges", tt(m.bending_indices)),
        (prefix + "dm", tt(m.dm_inverse.reshape(-1, 4)[:, [0, 2, 1, 3]])),
        (prefix + "area", tt(m.face_area)), (prefix + "mass", tt(m.vertex_mass)), (prefix + "bend", tt(m.bending_weight)),
        (prefix + "vt_filter", tt(m.vertex_triangle_filter)), (prefix + "ee_filter", tt(m.edge_edge_filter)),
        (prefix + "ring_start", tt(graph.row_ptr)), (prefix + "ring", tt(graph.neighbors)),
    ]


def pairs_arrays(prefix, p):
    return [(prefix + "pair_v", tt(p.vertex_ids)), (prefix + "pair_f", tt(p.face_ids)),
            (prefix + "pair_ea", tt(p.edge_a)), (prefix + "pair_eb", tt(p.edge_b))]


def brute(model, x, radius):
    d = original.BruteDetector(model)
    return d.detect(x, radius)


# ---- mesh ----------------------------------------------------------------------------------------------------

def mesh_fixture():
    rng = np.random.default_rng(1)
    rest, faces = grid(5, 0.4, jitter=0.004, rng=rng)
    rest[:, 1] += rng.uniform(-0.01, 0.01, len(rest)).astype(np.float32)
    pins = [0, 1, 2]
    m = build(rest, faces, pins)
    out = [("rest", rest), ("faces", faces.astype(np.float32)), ("pinned", np.array(pins, np.float32))]
    out += model_arrays("", m)
    becloth.write(f"{FIX}/mesh.becloth", out)
    print("mesh:", len(rest), "vertices", len(faces), "faces", len(m.edges), "edges", len(m.bending_indices), "hinges")


# ---- terms ---------------------------------------------------------------------------------------------------

BODY = np.array([  # a, b, radius, floor
    [0.12, -0.0495, 0.12, 0.12, -0.0495, 0.12, 0.0510, 0],
    [-0.1, -0.0105, -0.10, 0.05, -0.0105, -0.10, 0.0125, 0],
    [0, 0, 0, 0, 0, 0, 0, 1],
], np.float32)
BODY_NEXT = BODY + np.array([0.001, 0.0005, -0.0004, 0.0012, 0, 0.0003, 0, 0], np.float32)
BODY_NEXT[2] = BODY[2]


def terms_fixture():
    rng = np.random.default_rng(2)
    n = 6
    a, fa = grid(n, 0.3, y=0.0, jitter=0.0004, rng=rng)
    b, fb = grid(n, 0.3, y=0.0016, jitter=0.0004, rng=rng)
    rest = np.concatenate([a, b]).astype(np.float32)
    faces = np.concatenate([fa, fb + n * n])
    m = build(rest, faces, [0])
    body = CapsuleBodyQuery()
    out = [("rest", rest), ("faces", faces.astype(np.float32)), ("pinned", np.array([0], np.float32)),
           ("body_now", BODY), ("body_next", BODY_NEXT)]
    out += model_arrays("", m)
    energy = Energy(m, SOLVER)
    for k in range(3):
        scale = [0.0, 0.0003, 0.012][k]
        x = rest + rng.normal(0, 1, rest.shape).astype(np.float32) * scale
        inertial = x + rng.normal(0, 1, rest.shape).astype(np.float32) * 0.0002
        current = x + rng.normal(0, 1, rest.shape).astype(np.float32) * 0.0003
        cand = torch.from_numpy(x)
        pairs = brute(m, cand, 0.02 if k < 2 else 0.01)
        planes = body.query(torch.from_numpy(current), torch.from_numpy(BODY_NEXT), torch.from_numpy(BODY))
        _, g = energy._evaluate(cand, torch.from_numpy(inertial), torch.from_numpy(current), planes,
                                cloth_pairs=pairs, compute_gradients=True)
        out += [(f"x{k}", x), (f"inertial{k}", inertial), (f"current{k}", current), (f"grad{k}", tt(g)),
                (f"plane_points{k}", tt(planes.collision_points)), (f"plane_motion{k}", tt(planes.collision_displacement)),
                (f"plane_normals{k}", tt(planes.collision_normals))]
        out += pairs_arrays(f"s{k}_", pairs)
        print(f"terms {k}: {len(pairs.vertex_ids)} vt pairs, {len(pairs.edge_a)} ee pairs, grad terms",
              [f"{float(g[t].abs().max()):.3g}" for t in range(8)])
    becloth.write(f"{FIX}/terms.becloth", out)


class CapsuleBodyQuery(original.CapsuleBody):
    pass


# ---- network -------------------------------------------------------------------------------------------------

def load_network(checkpoint):
    ck = load_checkpoint(checkpoint)
    net = LearnedOptimizer(**{k: ck["config"]["network"][k] for k in ("width", "depth", "initial_scale")})
    net.load_state_dict(ck["network"])
    return net.eval()


def net_fixture(checkpoint):
    net = load_network(checkpoint)
    rng = np.random.default_rng(3)
    rest, faces = grid(7, 0.5, jitter=0.003, rng=rng)
    pins = [0, 1, 2, 3]
    m = build(rest, faces, pins)
    graph = MeshGraph.build(torch.cat((m.edges.T, m.edges.T.flip(0), torch.arange(len(m.rest)).expand(2, -1)), 1), len(rest))
    out = [("rest", rest), ("faces", faces.astype(np.float32)), ("pinned", np.array(pins, np.float32))]
    for k in range(3):
        gscale = [1.0, 30.0, 0.01][k]
        gradient = torch.from_numpy(rng.normal(0, 1, rest.shape).astype(np.float32) * gscale)
        hist = History(torch.from_numpy(rng.normal(0, 1, rest.shape).astype(np.float32) * gscale * (k > 0)),
                       torch.from_numpy(rng.normal(0, 1, rest.shape).astype(np.float32) * 1e-3 * (k > 0)),
                       torch.tensor([[[-9.2, -8.0, -9.9]]]) if k else torch.full((1, 1, 3), math.log(1e-4)))
        pinned = m.pinned if k != 1 else torch.zeros_like(m.pinned)
        with torch.no_grad():
            upd, h2 = net(gradient=gradient[None], history=History(hist.last_gradient[None], hist.last_update[None], hist.log_scale.float()),
                          pinned=pinned, graph=graph)
        out += [(f"gradient{k}", tt(gradient)), (f"last_gradient{k}", tt(hist.last_gradient)), (f"last_update{k}", tt(hist.last_update)),
                (f"log_scale{k}", tt(hist.log_scale).reshape(3)), (f"pinned{k}", tt(pinned.float())),
                (f"update{k}", tt(upd[0])), (f"new_last_gradient{k}", tt(h2.last_gradient[0])), (f"new_log_scale{k}", tt(h2.log_scale).reshape(3))]
    xs = np.concatenate([np.linspace(-12, 12, 193), np.linspace(-0.01, 0.01, 21), [3.5, -3.5, 7.9]]).astype(np.float32)
    t = torch.from_numpy(xs)
    out += [("act_x", xs), ("act_silu", tt(torch.nn.functional.silu(t))), ("act_gelu", tt(torch.nn.functional.gelu(t))),
            ("act_tanh", tt(torch.tanh(t))), ("act_erf", tt(torch.erf(t)))]
    becloth.write(f"{FIX}/net.becloth", out)
    print("net: 3 cases,", len(xs), "activation points")


# ---- truncation ----------------------------------------------------------------------------------------------

def truncate_fixture():
    rng = np.random.default_rng(4)
    n = 6
    a, fa = grid(n, 0.3, y=0.0, jitter=0.0003, rng=rng)
    b, fb = grid(n, 0.3, y=0.012, jitter=0.0003, rng=rng)
    rest = np.concatenate([a, b]).astype(np.float32)
    faces = np.concatenate([fa, fb + n * n])
    m = build(rest, faces)
    dat = DAT(m, query_radius=SOLVER.query_radius, gamma=SOLVER.dat_gamma)
    out = [("rest", rest), ("faces", faces.astype(np.float32))]
    out += model_arrays("", m)
    for k in range(3):
        current = rest + rng.normal(0, 1, rest.shape).astype(np.float32) * 0.0005
        reference = current + rng.normal(0, 1, rest.shape).astype(np.float32) * [0.0, 0.002, 0.012][k]
        # The top sheet is pushed down hard through the bottom one, and some of everything moves a little.
        move = rng.normal(0, 1, rest.shape).astype(np.float32) * [0.001, 0.004, 0.02][k]
        move[n * n:, 1] -= [0.02, 0.03, 0.05][k]
        proposed = current + move
        pairs = brute(m, torch.from_numpy(reference), 0.02)
        snap = ContactSnapshot(torch.from_numpy(reference), pairs)
        proj = dat.project(snap, torch.from_numpy(proposed), torch.from_numpy(current))
        out += [(f"reference{k}", reference), (f"current{k}", current), (f"proposed{k}", proposed),
                (f"result{k}", tt(proj.positions)), (f"refresh{k}", np.array([float(proj.needs_refresh[0])], np.float32))]
        out += pairs_arrays(f"t{k}_", pairs)
        held = int((np.abs(tt(proj.positions) - proposed).max(1) > 1e-7).sum())
        print(f"truncate {k}: {len(pairs.vertex_ids)} vt, {len(pairs.edge_a)} ee pairs, {held} vertices held, refresh {bool(proj.needs_refresh[0])}")
    becloth.write(f"{FIX}/truncate.becloth", out)


# ---- frames --------------------------------------------------------------------------------------------------

def sheet_scene(n=9, side=0.5, height=0.06, radius=0.15):
    rest, faces = grid(n, side, y=2 * radius + height, flip=True)
    return rest, faces


SPHERE = np.array([0, 0.15, 0, 0, 0.15, 0, 0.15, 0], np.float32)
FLOOR = np.array([0, 0, 0, 0, 0, 0, 0, 1], np.float32)
SHAPES = np.stack([SPHERE, FLOOR])


def run_frames(checkpoint, steps, n=9, record=None):
    """Drops the sheet on the sphere with NeDO's solver. Returns the solver, the state and a list of positions."""
    import nedo.solver.solver as S
    net = load_network(checkpoint)
    rest, faces = sheet_scene(n)
    m = build(rest, faces)
    cls = original.make_solver_class()
    det = original.BruteDetector(m)
    solver = cls(m, net, torch.empty((0, 3), dtype=torch.long), config=SOLVER, body_query=CapsuleBodyQuery(), detector=det)
    state = State(torch.from_numpy(rest.copy()), torch.zeros(len(rest), 3))
    control = Control(torch.from_numpy(SHAPES), torch.from_numpy(SHAPES))
    frames = []
    for step in range(steps):
        solver.step(state, control, compute_energy=False)
        frames.append(tt(state.positions))
        if record:
            record(step, solver, state)
    return solver, state, np.stack(frames), rest, faces


def frames_fixture(checkpoint, steps=40):
    first = {}

    def record(step, solver, state):
        pass

    # The first step in pieces: the guess, the planes, the first gradient and the first network step.
    net = load_network(checkpoint)
    rest, faces = sheet_scene()
    m = build(rest, faces)
    cls = original.make_solver_class()
    det = original.BruteDetector(m)
    solver = cls(m, net, torch.empty((0, 3), dtype=torch.long), config=SOLVER, body_query=CapsuleBodyQuery(), detector=det)
    state = State(torch.from_numpy(rest.copy()), torch.zeros(len(rest), 3))
    control = Control(torch.from_numpy(SHAPES), torch.from_numpy(SHAPES))
    out = [("rest", rest), ("faces", faces.astype(np.float32)), ("shapes", SHAPES)]
    out += model_arrays("", m)
    with torch.no_grad():
        solver.prepare(state, control)
        out += [("p_inertial", tt(state.inertial)), ("p_candidate", tt(state.candidate)),
                ("p_plane_points", tt(state.body_contact.collision_points)), ("p_plane_normals", tt(state.body_contact.collision_normals))]
        inputs = solver.network_inputs(state, state.candidate)
        out += [("g_gradient", tt(inputs["gradient"][0]))]
        result = solver.iterate(state, control, compute_energy=False)
        out += [("i_proposal", tt(result.positions)), ("i_log_scale", tt(result.history.log_scale).reshape(3)),
                ("i_last_update", tt(result.history.last_update[0]))]
        solver.accept(state, result)
    # And the whole thing, from the start.
    solver, state, frames, rest, faces = run_frames(checkpoint, steps)
    out += [("frames", frames.reshape(steps, -1))]
    becloth.write(f"{FIX}/frames.becloth", out)
    low = frames[:, :, 1].min()
    print(f"frames: {steps} steps, {len(rest)} vertices, lowest y {low:.4f}, last-step speed {float(state.velocity.abs().max()):.3f} m/s")


if __name__ == "__main__":
    import os
    os.makedirs(FIX, exist_ok=True)
    ckpt = sys.argv[3] if len(sys.argv) > 3 else "reference/nedo/checkpoints/2026-12-08.pt"
    what = sys.argv[4:] or ["mesh", "terms", "net", "truncate", "frames"]
    if "mesh" in what:
        mesh_fixture()
    if "terms" in what:
        terms_fixture()
    if "net" in what:
        net_fixture(ckpt)
    if "truncate" in what:
        truncate_fixture()
    if "frames" in what:
        frames_fixture(ckpt)
