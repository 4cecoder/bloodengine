"""Makes walks and runs that loop from motion capture (BVH), on GNM's body, and adds them to a file of clips.

usage: mocap.py gnm_body.npz clips.beanim FOLDER [sheet.png]

FOLDER holds the BVH files that LOOPS names, from Carnegie Mellon's motion capture library (see tools/anim/build.sh).
Clips of the same names already in the file are replaced. With sheet.png, also draws each loop (needs Pillow).

For each recording: the one stride whose end is most like its start is cut out, turned to go towards +z, and what is left
between end and start is spread over it. The trunk turns as the recording's does, limbs point where the recording's do,
and a foot is level where the recording's is in the middle of its time on the ground, whatever the shape of either
foot. Toes, which the recordings hardly have, lie on the ground as the heel comes up.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convert as c

RATE = 60.0
# Clip: recording. Three people's walks from a stroll to a stride, and runs, in order of speed.
LOOPS = {
    "A_Walk_1": "07_03", "A_Walk_2": "07_02", "A_Walk_3": "07_10", "A_Walk_4": "07_12",
    "A_Run_1": "16_35", "A_Run_2": "35_23", "A_Run_3": "16_46",
    "B_Walk_1": "35_30", "B_Walk_2": "08_03", "B_Walk_3": "08_09",
    "B_Run_1": "35_18", "B_Run_2": "09_01", "B_Run_3": "16_45",
    "C_Walk_1": "16_15", "C_Walk_2": "16_58", "C_Walk_3": "16_21",
    "C_Run_1": "16_36", "C_Run_2": "09_08",
}
JOINTS = {
    "hips": "Hips", "spine_1": "LowerBack", "spine_2": "Spine", "spine_3": "Spine1", "neck": "Neck", "head": "Head",
}
for side, s in (("left", "Left"), ("right", "Right")):
    JOINTS.update({f"{side}_shoulder": f"{s}Shoulder", f"{side}_arm": f"{s}Arm", f"{side}_elbow": f"{s}ForeArm",
                   f"{side}_hand": f"{s}Hand", f"{side}_leg": f"{s}UpLeg", f"{side}_knee": f"{s}Leg",
                   f"{side}_foot": f"{s}Foot", f"{side}_toe_base": f"{s}ToeBase"})
UP = np.array([0.0, 1.0, 0.0])


def axis_turn(axis, angle):
    k, z, o = np.cos(angle), np.zeros_like(angle), np.ones_like(angle)
    s = np.sin(angle)
    rows = {"X": [o, z, z, z, k, -s, z, s, k], "Y": [k, z, s, z, o, z, -s, z, k], "Z": [k, -s, z, s, k, z, z, z, o]}[axis]
    return np.stack(rows, -1).reshape(np.shape(angle) + (3, 3))


class Bvh:
    def __init__(self, path):
        self.names, self.parent, offsets, channels, stack, end = [], [], [], [], [], False
        with open(path) as f:
            for line in f:
                w = line.split()
                if not w:
                    continue
                if w[0] in ("ROOT", "JOINT"):
                    self.names.append(w[1])
                    self.parent.append(stack[-1] if stack else -1)
                    offsets.append([0.0, 0.0, 0.0])
                    channels.append([])
                elif w[0] == "End":
                    end = True
                elif w[0] == "{":
                    stack.append(-2 if end else len(self.names) - 1)
                elif w[0] == "}":
                    if stack.pop() == -2:
                        end = False
                elif w[0] == "OFFSET" and not end:
                    offsets[stack[-1]] = [float(v) for v in w[1:4]]
                elif w[0] == "CHANNELS":
                    channels[stack[-1]] = w[2:]
                elif w[0] == "Frame":
                    self.step = float(w[2])
                    break
            data = np.array([[float(v) for v in line.split()] for line in f if line.strip()])
        # The first frame is the T-pose it was made with, not a moment of the recording.
        data = data[1:]
        self.offsets = np.array(offsets)
        self.rot = np.zeros((len(data), len(self.names), 3, 3))
        self.pos = np.zeros((len(data), len(self.names), 3))
        at = 0
        for j, (p, names) in enumerate(zip(self.parent, channels)):
            t, r = np.repeat(self.offsets[j][None], len(data), 0), np.repeat(np.eye(3)[None], len(data), 0)
            for name in names:
                if name.endswith("position"):
                    t[:, "XYZ".index(name[0])] = data[:, at]
                else:
                    r = r @ axis_turn(name[0], np.radians(data[:, at]))
                at += 1
            self.rot[:, j] = r if p < 0 else self.rot[:, p] @ r
            self.pos[:, j] = t if p < 0 else self.pos[:, p] + (self.rot[:, p] @ t[..., None])[..., 0]

    def index(self, name):
        return self.names.index(name)


def smoothed(values, sigma):
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    padded = np.concatenate([np.repeat(values[:1], r, 0), values, np.repeat(values[-1:], r, 0)])
    flat = padded.reshape(len(padded), -1)
    out = np.stack([np.convolve(flat[:, i], k / k.sum(), "valid") for i in range(flat.shape[1])], 1)
    return out.reshape(values.shape)


def mean_turn(m):
    u, _, v = np.linalg.svd(m.mean(0))
    return u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v


def power(q, t):
    """Quaternions to a power, frame by frame."""
    return c.slerp(np.broadcast_to(np.array([0, 0, 0, 1.0]), q.shape), q, t)


def multiply(a, b):
    ax, ay, az, aw = (a[..., i] for i in range(4))
    bx, by, bz, bw = (b[..., i] for i in range(4))
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def loop(body, path):
    """(root (F, 3), turns in world axes (F, J, 3, 3), what was measured) for one stride at RATE; the last frame is the first again."""
    b = Bvh(path)
    of = {body.index(k): b.index(v) for k, v in JOINTS.items()}
    ids = {k: b.index(v) for k, v in JOINTS.items()}
    leg = np.mean([np.linalg.norm(b.offsets[ids[f"{s}_{j}"]]) for s in ("left", "right") for j in ("knee", "foot")]) * 2
    scale = body.leg_length() / leg
    pos = smoothed(b.pos * scale, 1.5)
    rot = b.rot
    hips = pos[:, 0]
    n = len(pos)
    going = hips[int(n * 0.85)] - hips[int(n * 0.15)]
    turn = axis_turn("Y", np.array(-np.arctan2(going[0], going[2])))
    pos = pos @ turn.T
    rot = turn @ rot
    hips = pos[:, 0]
    # Where the left foot is furthest ahead of the hips, and one stride later.
    ahead = pos[:, ids["left_foot"], 2] - hips[:, 2]
    best = None
    lows, highs = int(0.55 / b.step), int(1.6 / b.step)
    if len(pos) < 220:
        lows, highs = int(0.5 / b.step), int(0.95 / b.step)
    keys = [ids[k] for k in ("left_foot", "right_foot", "left_knee", "right_knee", "left_hand", "right_hand", "left_elbow", "right_elbow", "head")]
    local = pos[:, keys] - hips[:, None] * np.array([1, 0, 1])
    speed = np.gradient(local, axis=0) / b.step
    middle = np.median(np.gradient(hips[n // 4:-n // 4, 2]) / b.step)
    pace = smoothed(np.gradient(hips[:, 2:3], axis=0) / b.step, 6)[:, 0]
    for i in range(4, n - lows - 4):
        for j in range(i + lows, min(i + highs, n - 4)):
            miss = np.linalg.norm(local[i] - local[j], axis=1).mean() + 0.06 * np.linalg.norm(speed[i] - speed[j], axis=1).mean()
            miss += 0.10 * abs(pace[i] - pace[j]) + 0.15 * abs((hips[j, 2] - hips[i, 2]) / ((j - i) * b.step) - middle)
            if best is None or miss < best[0]:
                best = (miss, i, j)
    miss, i, j = best
    # Whole strides only: the left foot passes the hips going forward once in each.
    crossings = np.sum((ahead[i:j] <= 0) & (ahead[i + 1:j + 1] > 0))
    if crossings != 1:
        raise ValueError(f"{path}: {crossings} strides between frames {i} and {j}")
    seconds = (j - i) * b.step
    frames = int(round(seconds * RATE)) + 1
    when = i + np.linspace(0, j - i, frames)
    lo = np.minimum(when.astype(int), n - 2)
    f = (when - lo)[:, None]
    quats = c.mat_to_quat(rot)
    quats = smoothed(c.continuous(quats.transpose(0, 1, 2)), 1.2)
    quats = c.normalize(quats)
    q = c.slerp(quats[lo], quats[lo + 1], f[..., None])
    p = pos[lo] + (pos[lo + 1] - pos[lo]) * f[..., None]
    # What is left between the end and the start is spread evenly, half to each end.
    u = np.linspace(-0.5, 0.5, frames)[:, None, None]
    left = multiply(q[:1], q[-1:] * np.array([-1, -1, -1, 1]))
    left = np.where(left[..., 3:] < 0, -left, left)
    q = multiply(power(np.repeat(left, frames, 0), u), q)
    rot = c.quat_to_mat(c.normalize(q))
    root = p[:, 0].copy()
    gap = root[-1] - root[0]
    gap[2] = 0
    root -= gap * u[:, 0]
    travel = root[-1, 2] - root[0, 2]

    # The body.
    align = {}
    for k, node in of.items():
        name = body.names[k]
        if name in c.TRUNK:
            align[k] = np.eye(3)
            continue
        side, part = name.split("_", 1)
        if part in ("foot", "toe_base"):
            continue
        if part == "hand":
            # The recordings' hands have no length of their own: a straight wrist is one in line with the arm.
            align[k] = align[body.index(f"{side}_elbow")]
            continue
        to_body = body.index(c.child_of(name))
        d = b.offsets[of[to_body]]
        align[k] = c.swing(c.normalize(body.pos[to_body] - body.pos[k]), c.normalize(d))
    acc = np.zeros((frames, len(body.names), 3, 3))
    for k, parent in enumerate(body.parent):
        if k in align:
            acc[:, k] = rot[:, of[k]] @ align[k]
        else:
            acc[:, k] = acc[:, parent] if parent >= 0 else np.eye(3)
    # Whoever looks ahead looks level, on average: how the head was marked up says nothing about where it looked.
    for name, share in (("head", 1.0), ("neck", 0.5)):
        k = body.index(name)
        level = c.mat_to_quat(mean_turn(acc[:, k]).T[None])
        acc[:, k] = c.quat_to_mat(power(level, np.array([[share]])))[0] @ acc[:, k]
    # The feet: level where the recording's are in the middle of their time on the ground.
    report = {}
    down = {}
    for side in ("left", "right"):
        k, t = body.index(f"{side}_foot"), body.index(f"{side}_toe_base")
        r = rot[:, of[k]]
        ankle = p[:, of[k]] - p[:, 0] + root
        ball = p[:, of[t]] - p[:, 0] + root
        v = np.linalg.norm(np.gradient(ankle, axis=0) * RATE, axis=1)
        still = np.argsort(v[:-1])[:max(3, int(0.06 * frames))]
        flat = mean_turn(r[still])
        ahead_foot = flat @ c.normalize(b.offsets[of[t]])
        out = np.arctan2(ahead_foot[0], ahead_foot[2])
        own = body.pos[t] - body.pos[k]
        out = np.clip(out, -0.35, 0.35) - np.arctan2(own[0], own[2])
        acc[:, k] = r @ flat.T @ axis_turn("Y", np.array(out))
        # How far the heel is up: the turn of the foot about its own side to side axis.
        heading = axis_turn("Y", np.array(out + np.arctan2(own[0], own[2])))
        fwd = (r @ flat.T @ heading)[:, :, 2]
        pitch = np.arctan2(-fwd[:, 1], np.hypot(fwd[:, 0], fwd[:, 2]))
        side_axis = np.cross(UP, fwd)
        side_axis = c.normalize(side_axis)
        low = ball[:, 1] - np.percentile(ball[:, 1], 5)
        on = 1 - np.clip((low - 0.015) / 0.05, 0, 1)
        bend = np.clip(pitch, 0, np.radians(50)) * on
        bend = smoothed(np.concatenate([bend[:-1]] * 3)[:, None], 1.0)[frames - 1:2 * frames - 1, 0]
        kx = np.zeros((frames, 3, 3))
        for a, (m1, m2, sg) in enumerate([(1, 2, 1), (0, 2, -1), (0, 1, 1)]):
            kx[:, m1, m2] = -sg * side_axis[:, a]
            kx[:, m2, m1] = sg * side_axis[:, a]
        back = np.eye(3) + np.sin(-bend)[:, None, None] * kx + (1 - np.cos(bend))[:, None, None] * (kx @ kx)
        acc[:, t] = back @ acc[:, k]
        report[side] = (np.degrees(pitch.min()), np.degrees(pitch.max()), np.degrees(bend.max()))
        down[side] = still
    turns = np.zeros_like(acc)
    for k, parent in enumerate(body.parent):
        turns[:, k] = acc[:, k] if parent < 0 else acc[:, parent].transpose(0, 2, 1) @ acc[:, k]
    # The hips' height puts the ankles where they are when standing, in the middle of each foot's time down.
    base = np.stack([root[:, 0] - root[:-1, 0].mean(), root[:, 1] - body.pos[0, 1], root[:, 2]], 1)
    line = np.linspace(0, travel, frames)
    base[:, 2] -= (base[:-1, 2] - line[:-1]).mean()
    _, at = body.place(turns, base)
    lifts = [np.median(body.pos[body.index(f"{s}_foot"), 1] - at[down[s], body.index(f"{s}_foot"), 1]) for s in down]
    base[:, 1] += np.mean(lifts)
    return base, turns, {"miss": miss, "seconds": seconds, "speed": travel / seconds, "stride": travel, "feet": report,
                         "sway": np.ptp(base[:, 0]), "bob": np.ptp(base[:, 1]), "hips": base[:, 1].mean(),
                         "lean": np.degrees(np.arctan2(mean_turn(acc[:, body.index("spine_3")])[2, 1], 1))}


def draw(path, body, made):
    from PIL import Image, ImageDraw
    cols, w, h = 12, 130, 190
    img = Image.new("RGB", (cols * w + 150, len(made) * h), "white")
    d = ImageDraw.Draw(img)
    for row, (name, base, turns, info) in enumerate(made):
        d.text((4, row * h + 8), f"{name}\n{info['speed']:.2f} m/s\nstride {info['stride']:.2f}\nbob {info['bob'] * 100:.1f} cm", fill="black")
        line = np.linspace(0, info["stride"], len(base))
        flat = base.copy()
        flat[:, 2] -= line
        _, pos = body.place(turns, flat)
        for k in range(cols):
            f = int(k / cols * (len(base) - 1))
            ox, oy = 150 + k * w + w // 2, row * h + h - 14
            d.line([(ox - 60, oy), (ox + 60, oy)], fill="#bbb")
            for j, parent in enumerate(body.parent):
                n = body.names[j]
                if parent < 0 or "hand_" in n or "eye" in n:
                    continue
                a, b = pos[f, parent], pos[f, j]
                col = "#149b9c" if n.startswith("left") else "#d25b31" if n.startswith("right") else "#20334a"
                d.line([(ox + a[2] * 95 + a[0] * 25, oy - a[1] * 95 - a[0] * 8), (ox + b[2] * 95 + b[0] * 25, oy - b[1] * 95 - b[0] * 8)], fill=col, width=4)
    img.save(path)


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    npz, out, folder = argv[:3]
    body = c.Body(npz)
    names, leg, clips = c.read(out)
    if names != body.names:
        raise ValueError("the clips are for another body")
    # Loose hands, as the drawn walk and jog have them: the recordings have no fingers.
    hands = {how: next(x for x in clips if x[0] == drawn)[3] for how, drawn in (("Walk", "Walk_Loop"), ("Run", "Jog_Fwd_Loop"))}
    clips = [x for x in clips if x[0] not in LOOPS]
    made = []
    shim = type("", (), {"body": body})
    for name, recording in LOOPS.items():
        base, turns, info = loop(body, os.path.join(folder, recording + ".bvh"))
        rotations = c.Retarget.bone_aligned(shim, turns)
        for j, joint in enumerate(names):
            if "_hand_" in joint:
                rotations[:, j] = hands[name.split("_")[1]][0, j]
        clips.append((name, 1.0 / RATE * (info["seconds"] * RATE) / (len(base) - 1), base, rotations))
        made.append((name, base, turns, info))
        print(name, recording, " ".join(f"{k} {v:.3f}" for k, v in info.items() if k != "feet"),
              " ".join(f"{s} foot {a:.0f}..{b:.0f} toes {t:.0f}" for s, (a, b, t) in info["feet"].items()))
    c.write(out, names, leg, clips)
    print(f"wrote {out}: {len(clips)} clips, {os.path.getsize(out)} bytes")
    if len(argv) > 3:
        draw(argv[3], body, made)


if __name__ == "__main__":
    main(sys.argv[1:])
