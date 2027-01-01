#!/usr/bin/env python3
"""The game as players get it must play to the same bits as a plain build: optimising across units may change what is fast, never what happens.

    tools/ci/same_bits.py [PLAIN LTO]      builds both unless given; needs a graphics card and the human models

Both play the same long scripts (walking, driving into things, a ward's day, loose things, a crowd in changing weather). What they say,
with the `bits` lines' numbers of the exact state, and every picture they take must be the same. The times a script prints are left out.
A picture may be out by two levels in 255, as the rain's is from one run of one build to the next.
"""
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
LEVELS = 2
TIMES = re.compile(r"\d+ ns/tick worst \d+ ns over 2 ms \d+")
WINDSOR = ["--place", "assets/world/windsor.txt", "--grounds", "assets/world/windsor_graded.txt"]
# (script, place flags). Scripts of the repository's own are given `bits` at their end.
RUNS = [
    ("assets/scripts/first_visit.txt", []),
    ("tools/ci/same_bits/drive.txt", []),
    ("assets/scripts/clinical_day.txt", []),
    ("tools/ci/same_bits/knock.txt", WINDSOR),
    ("tools/ci/same_bits/crowd.txt", WINDSOR),
]


def play(game, script, flags):
    """(what was said, exit code, {file written: bytes}) of one script, played in an empty folder that sees the game's files."""
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        for name in ["apps", "assets", "engine", "game"]:
            (folder / name).symlink_to(ROOT / name)
        text = (ROOT / script).read_text(encoding="utf-8").rstrip("\n") + "\nbits\n"
        (folder / "script.txt").write_text(text, encoding="utf-8")
        done = subprocess.run([str(game), *flags, "--script", "script.txt"], cwd=folder, capture_output=True, text=True, timeout=900)
        said = [TIMES.sub("(times)", line) for line in (done.stdout + done.stderr).splitlines() if "MEASURE " not in line]
        files = {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file() and not p.is_symlink() and p.name != "script.txt"}
        return said, done.returncode, files


def pixels(png):
    """The bytes of an 8-bit PNG's picture, its rows unfiltered; None if it is not one that can be read here."""
    at, data, head = 8, b"", None
    while at + 8 <= len(png):
        length, kind = struct.unpack(">I4s", png[at:at + 8])
        body = png[at + 8:at + 8 + length]
        head = struct.unpack(">IIBBBBB", body) if kind == b"IHDR" else head
        data += body if kind == b"IDAT" else b""
        at += 12 + length
    if not head or head[2] != 8 or head[3] not in (2, 6) or head[6]:
        return None
    step = 3 if head[3] == 2 else 4
    wide, raw = head[0] * step, zlib.decompress(data)
    out, above = bytearray(), bytearray(wide)
    for y in range(head[1]):
        kind, row = raw[y * (wide + 1)], bytearray(raw[y * (wide + 1) + 1:(y + 1) * (wide + 1)])
        for x in range(wide):
            left, up, corner = row[x - step] if x >= step else 0, above[x], above[x - step] if x >= step else 0
            if kind == 4:
                guess = left + up - corner
                near = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - corner), 2, corner))[2]
            else:
                near = (0, left, up, (left + up) // 2)[kind]
            row[x] = (row[x] + near) & 255
        out += row
        above = row
    return bytes(out)


def same_file(one, other):
    """Whether two files a script wrote are the same, or two pictures within LEVELS of each other everywhere."""
    if one == other:
        return True
    if not (one and other and one.startswith(b"\x89PNG") and other.startswith(b"\x89PNG")):
        return False
    a, b = pixels(one), pixels(other)
    return a is not None and b is not None and len(a) == len(b) and all(abs(x - y) <= LEVELS for x, y in zip(a, b))


def differences(one, other):
    """What differs between two plays, in words."""
    out = []
    if one[1] != other[1]:
        out.append(f"exit {one[1]} and {other[1]}")
    if len(one[0]) != len(other[0]):
        out.append(f"{len(one[0])} lines and {len(other[0])}")
    out += [f"line: {a!r}\n  and: {b!r}" for a, b in zip(one[0], other[0]) if a != b][:3]
    out += [f"picture {name}" for name in sorted(set(one[2]) | set(other[2])) if not same_file(one[2].get(name), other[2].get(name))]
    return out


def main(argv):
    with tempfile.TemporaryDirectory() as folder:
        if argv:
            plain, optimised = (pathlib.Path(a).resolve() for a in argv)
        else:
            plain, optimised = pathlib.Path(folder) / "plain", pathlib.Path(folder) / "lto"
            subprocess.run(["blood", "build", "--release", "town.main", "-o", str(plain)], cwd=ROOT, check=True)
            subprocess.run([sys.executable, str(ROOT / "tools/build"), str(optimised)], cwd=ROOT, check=True)
        differ = 0
        for script, flags in RUNS:
            one, other = play(plain, script, flags), play(optimised, script, flags)
            found = differences(one, other)
            bits = sum(" bits: " in line for line in one[0])
            print(f"{script}: exit {one[1]}, {len(one[0])} lines, {bits} of bits, {len(one[2])} files: {'DIFFER' if found else 'the same'}")
            for what in found:
                print("  " + what)
            if found:
                # Told apart from what one build does differently from one run to the next, which is a fault of its own.
                again = differences(one, play(plain, script, flags))
                print(f"  the plain build against itself: {'differs too (' + str(len(again)) + ' ways)' if again else 'the same'}")
                differ += 1
            if not bits:
                print(f"  {script} never got as far as its bits")
                differ += 1
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
