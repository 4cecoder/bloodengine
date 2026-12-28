"""Independent checks of the distribution files. Run from the repository root."""

import struct
import unittest

import numpy as np
import shapely as sh
import grade


class Sites(unittest.TestCase):
    def test_patches(self):
        for name, text in [("hospital", "grounds.txt"), ("windsor", "windsor_grounds.txt")]:
            with self.subTest(site=name):
                data = (grade.ROOT / (name + ".grade")).read_bytes()
                magic, w, h, x, z, ox, oz, ax, az, c, s = struct.unpack_from("<4sHHhhiiiiii", data)
                self.assertEqual(magic, b"GRD1")
                n = w * h
                self.assertEqual(len(data), 36 + n * 5)
                surface = np.frombuffer(data, "<u2", n, 36).reshape(h, w).astype(int)
                code = np.frombuffer(data, "<u2", n, 36 + 3 * n).reshape(h, w)
                invert = surface - (code >> 3)
                self.assertTrue(np.all(invert < surface))
                direction = code & 7
                self.assertTrue(np.all((direction[1:-1, 1:-1] > 0) & (direction[1:-1, 1:-1] <= 4)))
                for i, off in enumerate((-1, 1, -w, w), 1):
                    a = np.flatnonzero(direction == i)
                    self.assertTrue(np.all(invert.flat[a] > invert.flat[a + off]))
                for axis in (0, 1):
                    self.assertLessEqual(abs(np.diff(surface, axis=axis)).max(), 400)
                lines = (grade.ROOT / text).read_text().splitlines()
                _, x0, z0, p, nx, nz, datum = lines[1].split()
                x0, z0, p, nx, nz = map(int, (x0, z0, p, nx, nz))
                bounds = (x0, z0, x0 + p * (nx - 1), z0 + p * (nz - 1))
                site = grade.Site(
                    name,
                    bounds,
                    (ox / 100, oz / 100),
                    np.degrees(np.arctan2(s, c)),
                    float(datum),
                    (ax / 100, az / 100),
                )
                site.h = np.array([segment.split()[1:] for segment in lines[2 : nz + 2]], float) * 0.001
                site.objects(
                    [segment for segment in lines if segment.startswith(("house ", "garage ", "cottage "))]
                )
                site.validate()
                u, v = np.meshgrid(np.arange(w) + x, np.arange(h) + z)
                valid = (u >= x0) & (v >= z0) & (u <= bounds[2]) & (v <= bounds[3])
                heights = surface * 0.01 - 60
                self.assertLess(abs((heights - site.floor - site.height(u, v))[valid]).max(), 0.0051)
                seam = np.zeros_like(valid)
                seam[[0, -1], :] = True
                seam[:, [0, -1]] = True
                self.assertLess(abs((heights - site.survey(u, v))[seam]).max(), 0.007)
                # Every internal edge has exactly one opposite half edge.
                edges = {}
                for line in lines:
                    if not line.startswith("face "):
                        continue
                    a, b, d = map(grade.xy, line.split()[2:])
                    for start, end in ((a, b), (b, d), (d, a)):
                        if (end, start) in edges:
                            del edges[end, start]
                        else:
                            self.assertNotIn((start, end), edges)
                            edges[start, end] = 1
                for a, b in edges:
                    self.assertTrue(
                        (a[0] == b[0] and a[0] in bounds[::2]) or (a[1] == b[1] and a[1] in bounds[1::2]),
                        (a, b),
                    )

    def test_rejects_buried_floor_and_illegal_grade(self):
        s = grade.Site("windsor", (-32, -16, 56, 80), (2.75, -48.58), 12.7, 5)
        s.h = np.zeros_like(s.x, dtype=float)
        s.h[4, 5] = 0.4
        with self.assertRaisesRegex(ValueError, "windsor pad 0"):
            s.validate()
        s.h[:] = 0
        s.road(sh.LineString([(-32, -16), (-24, -16)]), "path", 2)
        s.h[0, 0] = 0.6
        with self.assertRaisesRegex(ValueError, "windsor path"):
            s.validate()


if __name__ == "__main__":
    unittest.main()
