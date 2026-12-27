"""Makes engine/anim/fixtures: small made-up clips, and what convert.py's own evaluation gives for them.

usage: golden.py gnm_body.npz engine/anim/fixtures

  small.beanim  5 joints, 2 clips: "spin_loop" (closes on itself, with a joint that turns all the way round, so its
                last rotation is minus its first) and "wave" (doesn't loop)
  small.cases   per case: u32 clip, f32 time, u32 looping, then 5 x 4 f32 rotations and 3 f32 for the hips
  mix.cases     per case: u32 clip a, f32 time a, u32 clip b, f32 time b, f32 amount, u32 looping, 5 f32 weights,
                then 5 x 4 f32 rotations of a crossfade, 5 x 4 f32 of a layer, 3 f32 hips of each
  body.beanim   the body's 64 joint names, 2 clips of 3 frames, for fitting a model
"""

import struct
import sys

import numpy as np

import convert


def turn(axis, angle):
    axis = np.asarray(axis, dtype=float)
    axis = axis / np.linalg.norm(axis)
    return np.append(axis * np.sin(angle / 2), np.cos(angle / 2))


def small():
    names = ["hips", "spine_1", "left_arm", "left_elbow", "head"]
    frames = 9
    spin = np.zeros((frames, 5, 4))
    spin[..., 3] = 1
    k = np.arange(frames)
    for f in k:
        spin[f, 0] = turn([0, 1, 0], 0.3 * np.sin(2 * np.pi * f / 8))
        spin[f, 1] = turn([1, 2, 3], 2 * np.pi * f / 8)  # all the way round: the last is minus the first
        spin[f, 2] = turn([0, 0, 1], 0.4)  # the same throughout
        # joint 3 is at rest
        spin[f, 4] = turn([1, 0, 0], 0.5 * np.sin(2 * np.pi * f / 8) ** 2)
    root = np.stack([np.zeros(frames), 0.02 * np.sin(2 * np.pi * k / 8), 0.2 * k], axis=1)
    wave = np.zeros((5, 5, 4))
    wave[..., 3] = 1
    for f in range(5):
        wave[f, 2] = turn([0, 0, 1], -0.2 - 0.5 * f)
        wave[f, 3] = turn([1, 0, 0], 2.8 * f / 4)  # a long way, past a half turn
        wave[f, 4] = turn([0, 1, 0], 0.1 * f)
    wave_root = np.stack([np.zeros(5), 0.05 * np.arange(5), np.zeros(5)], axis=1)
    return names, [("spin_loop", 0.1, root, spin), ("wave", 0.05, wave_root, wave)]


def pack(clips):
    """The clips as the file has them, so that evaluating them gives what the engine reads."""
    return [(n, s, r.astype("<f4").astype(float), convert.normalize(np.rint(q * 32767) / 32767)) for n, s, r, q in clips]


def main(npz, out):
    names, clips = small()
    path = f"{out}/small.beanim"
    convert.write(path, names, 0.8, clips)
    _, _, read = convert.read(path)
    cases = b""
    for index, clip in enumerate(read):
        length = (len(clip[2]) - 1) * clip[1]
        for looping in (0, 1):
            for time in [0.0, 0.03, 0.1, length * 0.37, length * 0.5, length - 0.001, length, length + 0.03, 2.4 * length, 3.0 * length + 0.05, -1.0]:
                rotations, root = convert.evaluate(clip, time, bool(looping))
                cases += struct.pack("<IfI", index, time, looping) + rotations.astype("<f4").tobytes() + root.astype("<f4").tobytes()
    open(f"{out}/small.cases", "wb").write(cases)

    mixes = b""
    weights = np.array([0.0, 1.0, 0.5, 0.0, 1.0])
    for a, ta, b, tb, amount in [(0, 0.23, 1, 0.11, 0.0), (0, 0.23, 1, 0.11, 1.0), (0, 0.23, 1, 0.11, 0.3), (1, 0.17, 0, 0.55, 0.75), (0, 0.8, 0, 0.1, 0.5)]:
        ra, hips_a = convert.evaluate(read[a], ta, True)
        rb, hips_b = convert.evaluate(read[b], tb, True)
        fade = convert.slerp(ra, rb, amount)
        layer = convert.slerp(ra, rb, (weights * amount)[:, None])
        mixes += struct.pack("<IfIffI", a, ta, b, tb, amount, 1) + weights.astype("<f4").tobytes()
        mixes += fade.astype("<f4").tobytes() + layer.astype("<f4").tobytes()
        mixes += (hips_a + (hips_b - hips_a) * amount).astype("<f4").tobytes() + (hips_a + (hips_b - hips_a) * weights[0] * amount).astype("<f4").tobytes()
    open(f"{out}/mix.cases", "wb").write(mixes)

    body = [str(n) for n in np.load(npz, allow_pickle=True)["joint_names"]]
    rest = np.zeros((3, 64, 4))
    rest[..., 3] = 1
    bent = rest.copy()
    bent[:, body.index("left_elbow")] = [turn([1, 0, 0], 0.4 * f) for f in range(3)]
    root = np.zeros((3, 3))
    convert.write(f"{out}/body.beanim", body, 0.8, [("rest", 0.1, root, rest), ("bend", 0.1, root + [0, 0.1, 0], bent)])


if __name__ == "__main__":
    main(*sys.argv[1:])
