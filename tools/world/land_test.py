"""Check the shipped bytes independently of the baker. Run from the repo root."""
from pathlib import Path
import struct
import unittest

import numpy as np
from scipy import ndimage as nd


class PermanentMap(unittest.TestCase):
    def test_receiving_water(self):
        data = Path("assets/world/land.bin").read_bytes()
        magic, reaches, spans = struct.unpack_from("<4sII", data)
        self.assertEqual(magic, b"BAR2")
        side = 2667
        cells = side**2
        self.assertEqual(len(data), 12 + cells * 3 + (reaches + spans) * 16)
        self.assertLess(sum(p.stat().st_size for p in Path("assets/world").glob("land.*")), 25_000_000)
        heights = np.frombuffer(data, "<u2", cells, 12)
        edges = np.frombuffer(data, "<u4", 4 * reaches, 12 + cells * 3).reshape(-1, 4)
        start, end, area, outlet = edges.T
        self.assertTrue(np.all(heights[start] > heights[end]))
        self.assertTrue(np.all(area > 0))
        # Flood from offshore. An isolated pond at sea level cannot accept an outlet.
        wet = (heights <= 3000).reshape(side, side)
        seed = np.zeros_like(wet)
        seed[-1, side // 2] = True
        connected = nd.binary_propagation(seed, np.ones((3, 3)), mask=wet).ravel()
        self.assertTrue(connected[outlet].all())
        sinks = dict(zip(start, outlet))
        for downstream, mouth in zip(end, outlet):
            self.assertEqual(sinks.get(downstream, downstream), mouth)


if __name__ == "__main__":
    unittest.main()
