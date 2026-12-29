"""Takes the towers out of the ground round Windsor Tower.

The height survey is of what a satellite saw, roofs and all, in 30 m cells: between the lagoon and the beach it has mounds of up to
thirteen metres exactly where the tower blocks stand. The land there is a flat bar of sand about four metres up. Nothing here is raised, and
water keeps its place. Run before windsor.py's plot is graded; running it again changes nothing.

    python3 tools/world/level.py
"""
from pathlib import Path
import numpy as np

LAND, SIDE, STEP = Path("assets/world/land.bin"), 2667, 4.5
MIDDLE, WHOLE, FADE, TOP = (27, -118), 330, 480, 4.6      # full effect to 330 m from the hotel, none beyond 480


def level(h):
    x = (np.arange(SIDE) - SIDE // 2) * STEP
    away = np.hypot(x[None, :] - MIDDLE[0], x[:, None] - MIDDLE[1])
    share = np.clip((FADE - away) / (FADE - WHOLE), 0, 1)
    share = share * share * (3 - 2 * share)
    # The ceiling rises out of sight towards the edge, so a second run finds nothing above it.
    ceiling = np.where(share > 0, TOP + 30 * (1 - share), np.inf)
    return np.minimum(h, ceiling)


if __name__ == "__main__":
    b = bytearray(LAND.read_bytes())
    raw = np.frombuffer(b, "<u2", SIDE * SIDE, 12).reshape(SIDE, SIDE)
    new = np.minimum(raw, np.minimum(np.rint((level(raw * .02 - 60) + 60) / .02), 65535)).astype("<u2")
    print((new < raw).sum(), "cells lowered, most", round(float((raw.astype(int) - new).max() * .02), 1), "m")
    b[12:12 + 2 * SIDE * SIDE] = new.tobytes()
    LAND.write_bytes(b)
