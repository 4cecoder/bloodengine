"""Makes engine/life/fixtures from assets/: small copies for tests that can't use the big files.

usage: fixtures.py assets_dir out_dir

gait.beanim     the loops of ual.beanim that ClipNames.style names, copied bit for bit
headset.benet   assets/human/headset.benet as it is: OpenXR face tracking to expressions
faces.benet     a small network with faces.benet's names that gives expressions of about the same size, seeded
"""

import shutil
import struct
import sys

import numpy as np

CLIPS = ["Idle_Loop", "Sprint_Loop"] + [f"{who}_{how}_{n}" for who, walks, runs in (("A", 4, 3), ("B", 3, 3), ("C", 3, 2))
                                       for how, count in (("Walk", walks), ("Run", runs)) for n in range(1, count + 1)]


def read_anim(path):
    b = open(path, "rb").read()
    assert b[:8] == b"BEANIM01"
    at = 8
    def word():
        nonlocal at
        at += 4
        return struct.unpack_from("<I", b, at - 4)[0]
    def text():
        nonlocal at
        n = word()
        at += n
        return b[at - n:at]
    joints, clips, leg = word(), word(), struct.unpack_from("<f", b, 20)[0]
    at += 4
    names = [text() for _ in range(joints)]
    out = {}
    for _ in range(clips):
        name = text()
        frames = word()
        step = b[at:at + 4]
        at += 4
        root = b[at:at + frames * 12]
        at += frames * 12
        tracks = b""
        for _ in range(joints):
            kind = b[at]
            size = 1 + {0: 0, 1: 8, 2: 8 * frames}[kind]
            tracks += b[at:at + size]
            at += size
        out[name.decode()] = text_block(name) + struct.pack("<I", frames) + step + root + tracks
    assert at == len(b)
    return joints, b[16:20], names, out


def text_block(t):
    return struct.pack("<I", len(t)) + t


def write_gait(src, dst):
    joints, leg, names, clips = read_anim(src)
    body = struct.pack("<II", joints, len(CLIPS)) + leg
    for n in names:
        body += text_block(n)
    for c in CLIPS:
        body += clips[c]
    open(dst, "wb").write(b"BEANIM01" + body)


def read_net(path):
    b = open(path, "rb").read()
    at = 8
    def word():
        nonlocal at
        at += 4
        return struct.unpack_from("<I", b, at - 4)[0]
    noise, ni, no, nl = word(), word(), word(), word()
    def names(n):
        nonlocal at
        out = []
        for _ in range(n):
            k = word()
            out.append(b[at:at + k])
            at += k
        return out
    return noise, names(ni), names(no)


def write_faces(src, dst):
    noise, inputs, outputs = read_net(src)
    rng = np.random.default_rng(20261227)
    hidden = 24
    width = noise + len(inputs)
    w1 = rng.normal(0, 0.5, (width, hidden)).astype("<f4")
    w2 = rng.normal(0, 0.35, (hidden, len(outputs))).astype("<f4")
    b = b"BENET001" + struct.pack("<IIII", noise, len(inputs), len(outputs), 2)
    for n in inputs + outputs:
        b += text_block(n)
    b += struct.pack("<II", hidden, 1) + w1.tobytes() + np.zeros(hidden, "<f4").tobytes()
    b += struct.pack("<II", len(outputs), 0) + w2.tobytes() + np.zeros(len(outputs), "<f4").tobytes()
    open(dst, "wb").write(b)


if __name__ == "__main__":
    assets, out = sys.argv[1:3]
    write_gait(f"{assets}/anim/ual.beanim", f"{out}/gait.beanim")
    shutil.copy(f"{assets}/human/headset.benet", f"{out}/headset.benet")
    write_faces(f"{assets}/human/faces.benet", f"{out}/faces.benet")
