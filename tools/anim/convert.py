"""Turns Quaternius animation clips (GLB) into the file engine/anim loads, retargeted onto GNM's body.

usage: convert.py gnm_body.npz out.beanim clips.glb [more.glb ...]
       convert.py --check gnm_body.npz out.beanim clips.glb [more.glb ...]   (also compares with the clips)

Little-endian, "BEANIM01":
  u32 joints, u32 clips, f32 leg length of the body (hip to knee to foot, metres)
  the joints' names, each u32 length and the text
  per clip: its name, u32 frames (1 or more), f32 seconds a frame, then
    f32 x 3 for each frame: how far the hips move from where they are at rest, in metres
    per joint: u8 kind, then 0 = at rest; 1 = 4 x i16; 2 = 4 x i16 for each frame.
  A rotation is a unit quaternion (x, y, z, w) in 1/32767ths, for the bone-aligned axes that engine/human's
  `pose` takes: the turn from the parent's, with the axes of the joint at rest. w is never negative.

How the clips are put on the body: for each joint that both skeletons have, the world direction of the bone
(towards its child) is compared in the two rest poses. The body's bone then points where the clip's bone does,
and turns about itself as the clip's does. The trunk's joints only turn from rest as the clip's do: skeletons put
those joints in different places, so matching directions would bend the body's own shape. Joints the clip doesn't have stay at rest. The hips' movement is
scaled by the ratio of leg lengths, so feet don't slide.
"""

import json
import struct
import sys

import numpy as np

MAGIC = b"BEANIM01"
FPS = 30.0
MIN_KEEP = 1e-4  # a track within this of constant (in a quaternion) is stored as constant

# The body's joint for each of Quaternius' (source) ones. Fingers and sides are added below.
BODY = {
    "hips": "pelvis", "spine_1": "spine_01", "spine_2": "spine_02", "spine_3": "spine_03",
    "neck": "neck_01", "head": "Head",
}
SIDED = {
    "shoulder": "clavicle", "arm": "upperarm", "elbow": "lowerarm", "hand": "hand",
    "leg": "thigh", "knee": "calf", "foot": "foot", "toe_base": "ball",
}
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]

# The bone that a joint's direction is taken to: its child that carries on the line. Joints that aren't
# here (the ends) turn as their parent's bone is turned to match.
CHILD = {
    "hips": "spine_1", "spine_1": "spine_2", "spine_2": "spine_3", "spine_3": "neck", "neck": "head",
    "shoulder": "arm", "arm": "elbow", "elbow": "hand", "hand": "hand_middle_1",
    "leg": "knee", "knee": "foot", "foot": "toe_base",
}


def mapping(joint_names):
    """{body joint: clip joint} for the joints that both have."""
    out = dict(BODY)
    for side, s in (("left", "l"), ("right", "r")):
        for body, clip in SIDED.items():
            out[f"{side}_{body}"] = f"{clip}_{s}"
        for finger in FINGERS:
            for n in range(1, 5):
                out[f"{side}_hand_{finger}_{n}"] = f"{finger}_0{n}{'_leaf' if n == 4 else ''}_{s}"
    missing = [j for j in out if j not in joint_names]
    if missing:
        raise ValueError(f"the body has no joints {missing}")
    return out


# Joints that turn as the clip's do, but keep the body's own shape at rest.
TRUNK = {"hips", "spine_1", "spine_2", "spine_3", "neck", "head", "left_shoulder", "right_shoulder"}


def child_of(name):
    """The joint whose direction `name` takes, or None."""
    for side in ("left_", "right_"):
        if name.startswith(side):
            base = name[len(side):]
            if base in CHILD:
                return side + CHILD[base]
            if base.startswith("hand_") and not base.endswith("_4"):
                head, n = base.rsplit("_", 1)
                return f"{side}{head}_{int(n) + 1}"
            return None
    return CHILD.get(name)


# Rotations, with quaternions as (x, y, z, w) along the last axis.

def quat_to_mat(q):
    x, y, z, w = (q[..., i] for i in range(4))
    return np.stack([
        1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
        2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
        2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y),
    ], axis=-1).reshape(q.shape[:-1] + (3, 3))


def mat_to_quat(m):
    """The quaternion with w >= 0 for rotation matrices, (..., 3, 3)."""
    m00, m11, m22 = m[..., 0, 0], m[..., 1, 1], m[..., 2, 2]
    candidates = np.stack([
        np.stack([1 + m00 - m11 - m22, m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 2, 1] - m[..., 1, 2]], -1),
        np.stack([m[..., 0, 1] + m[..., 1, 0], 1 - m00 + m11 - m22, m[..., 1, 2] + m[..., 2, 1], m[..., 0, 2] - m[..., 2, 0]], -1),
        np.stack([m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1], 1 - m00 - m11 + m22, m[..., 1, 0] - m[..., 0, 1]], -1),
        np.stack([m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1], 1 + m00 + m11 + m22], -1),
    ], axis=-2)
    best = np.argmax(np.stack([1 + m00 - m11 - m22, 1 - m00 + m11 - m22, 1 - m00 - m11 + m22, 1 + m00 + m11 + m22], -1), axis=-1)
    q = np.take_along_axis(candidates, best[..., None, None], axis=-2)[..., 0, :]
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    return np.where(q[..., 3:] < 0, -q, q)


def normalize(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def swing(a, b):
    """The smallest rotation matrix that takes unit vector a to unit vector b."""
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    c = float(a @ b)
    if s < 1e-9:
        if c > 0:
            return np.eye(3)
        raise ValueError("bones point opposite ways at rest")
    axis = axis / s
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + s * k + (1 - c) * (k @ k)


def slerp(a, b, t):
    """Quaternions a to b, (..., 4), by t (broadcast), the short way."""
    dot = (a * b).sum(-1, keepdims=True)
    b = np.where(dot < 0, -b, b)
    dot = np.abs(dot)
    angle = np.arctan2(np.sqrt(np.maximum(1 - dot * dot, 0)), dot)
    s = np.sin(angle)
    near = s < 1e-6
    wa = np.where(near, 1 - t, np.sin((1 - t) * angle) / np.where(near, 1, s))
    wb = np.where(near, t, np.sin(t * angle) / np.where(near, 1, s))
    return normalize(wa * a + wb * b)


# GLB

def read_glb(path):
    data = open(path, "rb").read()
    magic, version, size = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2 or size != len(data):
        raise ValueError(f"{path} isn't a GLB 2 file")
    at, doc, blob = 12, None, b""
    while at < len(data):
        n, kind = struct.unpack("<I4s", data[at:at + 8])
        chunk = data[at + 8:at + 8 + n]
        at += 8 + n
        if kind == b"JSON":
            doc = json.loads(chunk)
        elif kind == b"BIN\0":
            blob = chunk
    return doc, blob


def accessor(doc, blob, index):
    a = doc["accessors"][index]
    if a["componentType"] != 5126 or "sparse" in a:
        raise ValueError("an accessor isn't plain floats")
    view = doc["bufferViews"][a["bufferView"]]
    width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    if "byteStride" in view:
        raise ValueError("a buffer view is strided")
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.frombuffer(blob, "<f4", a["count"] * width, start).reshape(a["count"], width).astype(np.float64)


class Source:
    """A clip file's skeleton at rest, and its clips."""

    def __init__(self, path):
        doc, blob = read_glb(path)
        self.doc, self.blob = doc, blob
        nodes = doc["nodes"]
        self.names = [n.get("name", f"node{i}") for i, n in enumerate(nodes)]
        self.parent = [-1] * len(nodes)
        for i, n in enumerate(nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.order = []  # parents first
        seen = set()

        def visit(i):
            if i in seen:
                return
            if self.parent[i] >= 0:
                visit(self.parent[i])
            seen.add(i)
            self.order.append(i)
        for i in range(len(nodes)):
            visit(i)
        self.rest_t = np.array([n.get("translation", [0, 0, 0]) for n in nodes], dtype=np.float64)
        self.rest_q = np.array([n.get("rotation", [0, 0, 0, 1]) for n in nodes], dtype=np.float64)
        scale = np.array([n.get("scale", [1, 1, 1]) for n in nodes], dtype=np.float64)
        if np.abs(scale - 1).max() > 1e-3:
            raise ValueError("the clips' skeleton is scaled")
        self.rest_rot, self.rest_pos = self.world(self.rest_t[None], self.rest_q[None])
        self.rest_rot, self.rest_pos = self.rest_rot[0], self.rest_pos[0]

    def world(self, t, q):
        """World rotations (F, N, 3, 3) and positions (F, N, 3) from local ones, (F, N, 3) and (F, N, 4)."""
        local = quat_to_mat(q)
        rot = np.zeros_like(local)
        pos = np.zeros_like(t)
        for i in self.order:
            p = self.parent[i]
            if p < 0:
                rot[:, i], pos[:, i] = local[:, i], t[:, i]
            else:
                rot[:, i] = rot[:, p] @ local[:, i]
                pos[:, i] = pos[:, p] + (rot[:, p] @ t[:, i, :, None])[..., 0]
        return rot, pos

    def clips(self):
        for a in self.doc["animations"]:
            yield a["name"], a

    def sample(self, animation):
        """Local translations (F, N, 3) and rotations (F, N, 4) every 1/30 s, from time 0."""
        tracks = {}
        end = 0.0
        for c in animation["channels"]:
            s = animation["samplers"][c["sampler"]]
            if s.get("interpolation", "LINEAR") != "LINEAR":
                raise ValueError("a clip isn't linear")
            times = accessor(self.doc, self.blob, s["input"])[:, 0]
            values = accessor(self.doc, self.blob, s["output"])
            tracks[(c["target"]["node"], c["target"]["path"])] = (times, values)
            end = max(end, times[-1])
        frames = int(round(end * FPS)) + 1
        when = np.arange(frames) / FPS
        t = np.broadcast_to(self.rest_t, (frames,) + self.rest_t.shape).copy()
        q = np.broadcast_to(self.rest_q, (frames,) + self.rest_q.shape).copy()
        for (node, path), (times, values) in tracks.items():
            if path == "scale":
                if np.abs(values - 1).max() > 1e-3:
                    raise ValueError("a clip scales a bone")
                continue
            hi = np.clip(np.searchsorted(times, when, side="right"), 1, len(times) - 1) if len(times) > 1 else np.zeros(frames, int)
            lo = np.maximum(hi - 1, 0)
            span = np.where(hi > lo, times[hi] - times[lo], 1.0)
            f = np.clip((when - times[lo]) / span, 0, 1)[:, None]
            if path == "translation":
                t[:, node] = values[lo] + (values[hi] - values[lo]) * f
            elif path == "rotation":
                q[:, node] = slerp(normalize(values[lo]), normalize(values[hi]), f)
        return t, q


class Body:
    """GNM's skeleton at rest."""

    def __init__(self, path):
        d = np.load(path, allow_pickle=True)
        self.names = [str(n) for n in d["joint_names"]]
        self.parent = [int(p) for p in d["joint_parent_indices"]]
        self.pos = d["template_joint_positions"].astype(np.float64)
        self.axes = d["bone_aligned_template_joint_orientations"].astype(np.float64)
        if "deformation_rig/joint_names" in d.files and len(self.names) != 64:
            raise ValueError("this isn't the control skeleton")

    def index(self, name):
        return self.names.index(name)

    def leg_length(self):
        out = 0.0
        for side in ("left", "right"):
            a, b, c = (self.pos[self.index(f"{side}_{j}")] for j in ("leg", "knee", "foot"))
            out += np.linalg.norm(b - a) + np.linalg.norm(c - b)
        return out / 2

    def place(self, turns, root=np.zeros(3)):
        """Joint positions for each frame's world-axes rotations (F, J, 3, 3), as engine/human's `pose`."""
        frames = turns.shape[0]
        acc = np.zeros_like(turns)
        pos = np.zeros((frames, len(self.names), 3))
        for j, p in enumerate(self.parent):
            if p < 0:
                acc[:, j] = turns[:, j]
                pos[:, j] = self.pos[j] + root
            else:
                acc[:, j] = acc[:, p] @ turns[:, j]
                pos[:, j] = pos[:, p] + (acc[:, p] @ (self.pos[j] - self.pos[p]))
        return acc, pos


class Retarget:
    """Which clip joint moves which of the body's, and how the two rest poses differ."""

    def __init__(self, body, source):
        self.body, self.source = body, source
        pairs = mapping(body.names)
        by_name = {n: i for i, n in enumerate(source.names)}
        self.of = {}  # body joint index -> clip node index
        for b, s in pairs.items():
            if s not in by_name:
                raise ValueError(f"the clips have no joint {s}")
            self.of[body.index(b)] = by_name[s]
        self.align = {}  # body joint index -> matrix turning its bone to the clip's, at rest
        for j, name in enumerate(body.names):
            if j not in self.of:
                continue
            c = child_of(name)
            if name in TRUNK:
                self.align[j] = np.eye(3)
            elif c is not None:
                dg = normalize(body.pos[body.index(c)] - body.pos[j])
                ds = normalize(source.rest_pos[self.of[body.index(c)]] - source.rest_pos[self.of[j]])
                self.align[j] = swing(dg, ds)
        for j in range(len(body.names)):
            if j in self.of and j not in self.align:
                p = body.parent[j]
                while p >= 0 and p not in self.align:
                    p = body.parent[p]
                self.align[j] = self.align[p] if p >= 0 else np.eye(3)

    def leg_ratio(self):
        s = 0.0
        for side in "lr":
            n = {n: i for i, n in enumerate(self.source.names)}
            a, b, c = (self.source.rest_pos[n[f"{j}_{side}"]] for j in ("thigh", "calf", "foot"))
            s += np.linalg.norm(b - a) + np.linalg.norm(c - b)
        return self.body.leg_length() / (s / 2)

    def clip(self, t, q):
        """Per frame: the body's turns in world axes (F, J, 3, 3), and how far the hips move (F, 3)."""
        src = self.source
        rot, pos = src.world(t, q)
        frames = t.shape[0]
        accumulated = np.zeros((frames, len(self.body.names), 3, 3))
        for j, parent in enumerate(self.body.parent):
            if j in self.of:
                node = self.of[j]
                delta = rot[:, node] @ src.rest_rot[node].T
                accumulated[:, j] = delta @ self.align[j]
            else:
                accumulated[:, j] = accumulated[:, parent] if parent >= 0 else np.eye(3)
        turns = np.zeros_like(accumulated)
        for j, parent in enumerate(self.body.parent):
            turns[:, j] = accumulated[:, j] if parent < 0 else accumulated[:, parent].transpose(0, 2, 1) @ accumulated[:, j]
        hips = self.of[0]
        root = (pos[:, hips] - src.rest_pos[hips]) * self.leg_ratio()
        return turns, root

    def lift(self, turns, root):
        """`root` raised, if feet and toes would sink below where they are when standing: the same for the whole clip."""
        feet = [self.body.index(f"{s}_{j}") for s in ("left", "right") for j in ("foot", "toe_base")]
        _, pos = self.body.place(turns, root)
        sunk = (pos[:, feet, 1] - self.body.pos[feet, 1]).min()
        out = root.copy()
        out[:, 1] += max(0.0, -sunk)
        return out

    def bone_aligned(self, turns):
        """World-axes turns as quaternions about each joint's own axes, (F, J, 4)."""
        axes = self.body.axes
        return mat_to_quat(axes.transpose(0, 2, 1)[None] @ turns @ axes[None])


def kind_of(track):
    if np.abs(track - np.array([0, 0, 0, 1.0])).max() < MIN_KEEP:
        return 0
    if np.abs(track - track[0]).max() < MIN_KEEP:
        return 1
    return 2


def pack_quats(q):
    return np.rint(q * 32767).astype("<i2").tobytes()


def continuous(q):
    """Flips signs so that neighbours are on the same side, for interpolating."""
    q = q.copy()
    for i in range(1, len(q)):
        q[i] = np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -q[i], q[i])
    return q


def text(value):
    raw = value.encode()
    return struct.pack("<I", len(raw)) + raw


def write(path, names, leg_length, clips):
    """clips: [(name, step, root (F, 3), rotations (F, J, 4))]."""
    out = MAGIC + struct.pack("<IIf", len(names), len(clips), leg_length)
    out += b"".join(text(n) for n in names)
    for name, step, root, rotations in clips:
        out += text(name) + struct.pack("<If", len(root), step) + root.astype("<f4").tobytes()
        for j in range(len(names)):
            track = continuous(rotations[:, j])
            kind = kind_of(track)
            out += bytes([kind])
            if kind == 1:
                out += pack_quats(track[0])
            elif kind == 2:
                out += pack_quats(track)
    open(path, "wb").write(out)


def read(path):
    """What `write` took, as (names, leg_length, [(name, step, root, rotations)]): checks the file as it goes."""
    data = open(path, "rb").read()
    if data[:8] != MAGIC:
        raise ValueError("it isn't a Blood Engine animation")
    at = 8

    def take(fmt):
        nonlocal at
        values = struct.unpack_from(fmt, data, at)
        at += struct.calcsize(fmt)
        return values

    def string():
        nonlocal at
        (n,) = take("<I")
        at += n
        return data[at - n:at].decode()
    joints, clip_count, leg = take("<IIf")
    names = [string() for _ in range(joints)]
    clips = []
    for _ in range(clip_count):
        name = string()
        frames, step = take("<If")
        root = np.frombuffer(data, "<f4", frames * 3, at).reshape(frames, 3).astype(np.float64)
        at += frames * 12
        rotations = np.zeros((frames, joints, 4))
        rotations[..., 3] = 1
        for j in range(joints):
            (kind,) = take("<B")
            if kind:
                n = frames if kind == 2 else 1
                rotations[:, j] = np.frombuffer(data, "<i2", n * 4, at).reshape(n, 4) / 32767.0
                at += n * 8
        clips.append((name, step, root, normalize(rotations)))
    if at != len(data):
        raise ValueError("there's more after its end")
    return names, leg, clips


def evaluate(clip, time, looping):
    """Rotations (J, 4) and the hips' move (3) of one `read` clip at `time` seconds: the file's definition of sampling."""
    _, step, root, rotations = clip
    frames = len(root)
    last = frames - 1
    duration = last * step
    travel = root[-1] - root[0]
    cycles = 0.0
    time = max(time, 0.0)
    if looping and duration > 0:
        cycles = np.floor(time / duration)
        time = time - cycles * duration
    else:
        time = min(max(time, 0.0), duration)
    at = time / step
    i = min(int(np.floor(at)), max(last - 1, 0))
    f = at - i
    j = min(i + 1, last)
    return slerp(rotations[i], rotations[j], f), root[i] + (root[j] - root[i]) * f + travel * cycles


def check(retarget, clips, sources):
    """Rebuilds the body's pose from the file as the engine will, and compares it with the clips: the trunk's turns, and the
    other bones' directions."""
    body = retarget.body
    worst_dir, low = 0.0, 9.0
    for (name, step, root, rotations), (t, q) in zip(clips, sources):
        r_world = quat_to_mat(rotations)
        axes = body.axes
        turns = axes[None] @ r_world @ axes.transpose(0, 2, 1)[None]
        acc, pos = body.place(turns, root)
        rot, spos = retarget.source.world(t, q)
        for j, node in retarget.of.items():
            c = child_of(body.names[j])
            if body.names[j] in TRUNK:
                turned = rot[:, node] @ retarget.source.rest_rot[node].T
                cos = (np.einsum("fij,fij->f", turned, acc[:, j]) - 1) / 2
                worst_dir = max(worst_dir, float(np.degrees(np.arccos(np.clip(cos, -1, 1))).max()))
                continue
            if c is None:
                continue
            ds = normalize(spos[:, retarget.of[body.index(c)]] - spos[:, node])
            db = normalize(pos[:, body.index(c)] - pos[:, j])
            worst_dir = max(worst_dir, float(np.degrees(np.arccos(np.clip((ds * db).sum(-1), -1, 1))).max()))
        feet = [body.index(f"{s}_{j}") for s in ("left", "right") for j in ("foot", "toe_base")]
        low = min(low, float((pos[:, feet, 1] - body.pos[feet, 1]).min()))
    return worst_dir, low


def main(argv):
    verify = argv[:1] == ["--check"]
    if verify:
        argv = argv[1:]
    if len(argv) < 3:
        raise SystemExit(__doc__)
    npz, out, *glbs = argv
    body = Body(npz)
    clips, sources, retarget = [], [], None
    seen = {}
    for path in glbs:
        source = Source(path)
        retarget = Retarget(body, source)
        first = len(clips)
        for name, animation in source.clips():
            t, q = source.sample(animation)
            turns, root = retarget.clip(t, q)
            root = retarget.lift(turns, root)
            made = (name, 1.0 / FPS, root, retarget.bone_aligned(turns))
            if name in seen:
                # Both libraries have the same A_TPose, and only that.
                if not np.allclose(seen[name][3], made[3], atol=1e-3):
                    raise ValueError(f"two different clips are called {name}")
                continue
            seen[name] = made
            clips.append(made)
            sources.append((t, q))
        if verify:
            report = check(retarget, clips[first:], sources[first:])
            print(f"{path}: worst bone off by {report[0]:.4f} deg, feet never lower than {report[1]:.4f} m below standing")
    write(out, body.names, body.leg_length(), clips)
    if verify:
        names, leg, again = read(out)
        assert names == body.names and len(again) == len(clips)
        worst = max(np.sqrt(1 - np.minimum((a[3] * b[3]).sum(-1) ** 2, 1)).max() * 2 for a, b in zip(again, clips))
        print(f"{len(clips)} clips, {len(open(out, 'rb').read())} bytes, rotations off by {worst:.6f} after packing")
    print(f"wrote {out}: {len(clips)} clips")


if __name__ == "__main__":
    main(sys.argv[1:])
