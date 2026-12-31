"""Check the shipped assets/world/landuse.bin against the land it lies on: every row whole, every cell of lowland given a kind,
the two kept blocks left alone, and the playing fields sane."""
import struct
import sys

import numpy as np

import landuse


def read():
    data = (landuse.WORLD/"landuse.bin").read_bytes()
    assert data[:4] == b"USE1" and struct.unpack_from("<H", data, 4)[0] == landuse.SIDE
    grid = np.zeros((landuse.SIDE, landuse.SIDE), np.uint8)
    at = 8
    for j in range(landuse.SIDE):
        n = struct.unpack_from("<H", data, at)[0]
        at += 2
        i = 0
        for _ in range(n):
            kind, long = struct.unpack_from("<BH", data, at)
            at += 3
            assert kind <= 15 and long > 0
            grid[j, i:i + long] = kind
            i += long
        assert i == landuse.SIDE, f"row {j} is {i} cells"
    n = struct.unpack_from("<I", data, at)[0]
    at += 4
    assert len(data) == at + 17 * n
    pitches = [struct.unpack_from("<3i2HB", data, at + 17 * i) for i in range(n)]
    return len(data), grid, pitches


def check():
    size, grid, pitches = read()
    assert size < 700_000, size
    low = landuse.lowland()[0]
    keep = landuse.kept()
    cells = (np.arange(landuse.SIDE) - landuse.MID) * landuse.STEP
    x, z = np.meshgrid(cells, cells)
    inside = landuse.sh.contains_xy(keep, x, z)
    assert inside.sum() > 1000 and not grid[inside].any(), "a kept block was painted"
    bare = low & ~inside & (grid == landuse.NONE)
    assert not bare.any(), f"{bare.sum()} cells of lowland with no kind"
    for kind in (landuse.WETLAND, landuse.SCRUB, landuse.PARK, landuse.PITCH, landuse.COURT, landuse.PARKING, landuse.SITE,
                 landuse.PLOT, landuse.PATH):
        assert (grid == kind).sum() > 100, kind
    assert len(pitches) > 300
    for px, pz, turn, long, short, sort in pitches:
        assert abs(px) < 599_000 and abs(pz) < 599_000
        assert 300 <= short <= long <= 6500 and sort <= 2, (long, short, sort)
        assert not landuse.sh.contains_xy(keep, px / 100, pz / 100)
    print(f"{size} bytes, {len(pitches)} pitches, {int((grid != 0).sum())} cells with a kind")


if __name__ == "__main__":
    sys.exit(check())
