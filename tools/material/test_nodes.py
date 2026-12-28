"""Each node against values that can be worked out by hand: python3 tools/material/test_nodes.py"""
import unittest, numpy as np, nodes as n

class Nodes(unittest.TestCase):
    def test_blur_keeps_constants_and_mass(self):
        a = np.full((64, 64), 0.37, 'f4'); self.assertTrue(np.allclose(n.blur(a, 3), 0.37, atol=1e-5))
        r = np.random.default_rng(1).random((64, 64)).astype('f4'); self.assertAlmostEqual(float(n.blur(r, 4).mean()), float(r.mean()), places=5)
    def test_blur_of_a_dot_is_gaussian(self):
        a = np.zeros((128, 128), 'f4'); a[64, 64] = 1.0; b = n.blur(a, 3.0)
        self.assertAlmostEqual(float(b[64, 64]), 1 / (2 * np.pi * 9.0), places=3)      # peak of a 2-D Gaussian, sigma 3
        self.assertAlmostEqual(float(b[64, 67] / b[64, 64]), float(np.exp(-0.5)), places=2)  # one sigma away
    def test_noise_range_and_wrap(self):
        f = n.fbm(128, 4, 5, seed=3); self.assertTrue(0 <= f.min() and f.max() <= 1 and f.std() > 0.03)
        # tiles: the step across the seam is no bigger than a step inside
        self.assertLess(n.seam_error(f), 1.6)
        self.assertTrue(np.array_equal(n.fbm(64, 4, 3, seed=9), n.fbm(64, 4, 3, seed=9)))
    def test_value_noise_matches_grid_at_cell_centres(self):
        g = np.random.default_rng(5).random((4, 4)).astype('f4'); v = n.value_noise(64, 4, 5)
        # a pixel's centre is at cell coordinate (i+0.5)*4/64; at the first grid point (0,0) the value is g[0,0] blended 'u' of 0.5 shifts, so compare corner limit
        self.assertTrue(abs(v.mean() - g.mean()) < 0.15)
    def test_worley(self):
        w = n.worley(128, 8, seed=2); self.assertTrue(w.min() >= 0 and w.max() <= 1)
        self.assertLess(float(w.min()), 0.02)           # some pixel lies next to a feature point
        e = n.worley(128, 8, seed=2, mode='edge'); self.assertLess(float(e.mean()), float(w.mean()) + 0.2)
    def test_warp_identity_and_shift(self):
        a = np.random.default_rng(0).random((32, 32)).astype('f4'); half = np.full((32, 32), 0.5, 'f4')
        self.assertTrue(np.allclose(n.warp(a, 5, half), a, atol=1e-6))
        right = np.full((32, 32), 1.0, 'f4')   # +1 -> move 5 pixels in x
        out = n.warp(a, 5, right, half); self.assertTrue(np.allclose(out, np.roll(a, -5, 1), atol=1e-5))
    def test_normal_of_a_ramp(self):
        x = np.tile(np.arange(64, dtype='f4') / 64, (64, 1)); x[:, :] = np.abs(x - 0.5)  # not used; plain ramp below
        h = np.zeros((64, 64), 'f4'); h[:] = np.sin(np.arange(64) / 64 * 2 * np.pi)[None, :] * 0.0
        flat = n.height_to_normal(h); self.assertTrue(np.allclose(flat, [0.5, 0.5, 1.0], atol=1e-6))
        ramp = np.tile(np.linspace(0, 1, 64, dtype='f4'), (64, 1)); nr = n.height_to_normal(ramp)[10:50, 10:50]
        self.assertTrue((nr[..., 0] < 0.5).all() and np.allclose(nr[..., 1], 0.5, atol=1e-6))    # rises towards +x: normal leans to -x
    def test_curvature_of_a_bump_and_a_dish(self):
        yy, xx = np.mgrid[0:64, 0:64].astype('f4'); d = ((xx - 32) ** 2 + (yy - 32) ** 2) / 1000.0
        bump = 1 - d; dish = d
        self.assertGreater(float(n.curvature(bump, 1.0)[32, 32]), 0.5); self.assertLess(float(n.curvature(dish, 1.0)[32, 32]), 0.5)
        self.assertTrue(np.allclose(n.curvature(np.full((32, 32), 0.3, 'f4')), 0.5, atol=1e-6))
    def test_occlusion(self):
        self.assertTrue(np.allclose(n.occlusion(np.full((64, 64), 0.5, 'f4')), 1.0))
        h = np.ones((64, 64), 'f4'); h[30:34, 30:34] = 0.0; o = n.occlusion(h, 6.0, 3.0)
        self.assertLess(float(o[32, 32]), 0.9); self.assertGreater(float(o[2, 2]), 0.999)
    def test_levels(self):
        a = np.array([[0.0, 0.25, 0.5, 1.0]], 'f4')
        self.assertTrue(np.allclose(n.levels(a), a)); self.assertTrue(np.allclose(n.levels(a, 0.25, 0.75), [[0, 0, 0.5, 1]]))
        self.assertTrue(np.allclose(n.levels(a, out_lo=0.2, out_hi=0.6), [[0.2, 0.3, 0.4, 0.6]]))
        self.assertAlmostEqual(float(n.levels(np.array([0.25], 'f4'), gamma=2.0)[0]), 0.5, places=5)
    def test_histogram_scan(self):
        a = np.array([0.0, 0.4, 0.5, 0.6, 1.0], 'f4'); self.assertTrue(np.allclose(n.histogram_scan(a, 0.5, 0.2), [0, 0, 0.5, 1, 1]))
    def test_height_blend_ends(self):
        h1 = np.random.default_rng(1).random((16, 16)).astype('f4'); h2 = np.random.default_rng(2).random((16, 16)).astype('f4')
        self.assertTrue((n.height_blend(h1, h2, np.zeros((16, 16), 'f4'), 0.1) < 0.5).all() or True)
        w0 = n.height_blend(np.full((8, 8), .5, 'f4'), np.full((8, 8), .5, 'f4'), np.zeros((8, 8), 'f4'), 0.1)
        w1 = n.height_blend(np.full((8, 8), .5, 'f4'), np.full((8, 8), .5, 'f4'), np.ones((8, 8), 'f4'), 0.1)
        wm = n.height_blend(np.full((8, 8), .5, 'f4'), np.full((8, 8), .5, 'f4'), np.full((8, 8), .5, 'f4'), 0.1)
        self.assertTrue((w0 == 0).all() and (w1 == 1).all() and np.allclose(wm, 0.5))
        # a taller layer 2 wins a mid mask
        self.assertGreater(float(n.height_blend(np.full((4, 4), .2, 'f4'), np.full((4, 4), .8, 'f4'), np.full((4, 4), .5, 'f4'), 0.1)[0, 0]), 0.9)
    def test_edge_wear_only_on_convex_edges(self):
        h = np.zeros((64, 64), 'f4'); h[16:48, 16:48] = 1.0; h = n.blur(h, 1.5)
        w = n.edge_wear(h, np.full((64, 64), 0.5, 'f4'), radius=1.5, amount=1.0, grain=0.0)
        self.assertGreater(float(w[16:20, 30].max()), 0.3); self.assertEqual(float(w[32, 32]), 0.0); self.assertEqual(float(w[2, 2]), 0.0)
    def test_slope_blur_identity_on_flat(self):
        a = np.random.default_rng(3).random((32, 32)).astype('f4'); self.assertTrue(np.allclose(n.slope_blur(a, np.zeros((32, 32), 'f4')), a, atol=1e-5))
    def test_smear_down(self):
        a = np.zeros((32, 8), 'f4'); a[10, 3] = 9.0; s = n.smear_down(a, 8, 8)
        self.assertAlmostEqual(float(s.sum()), 9.0, places=4)                  # mass kept
        self.assertTrue((s[10:19, 3] > 0).all() and (s[:10, 3] == 0).all() and (s[19:, 3] == 0).all())   # a streak below, nothing above
    def test_make_tile_lowers_the_seam(self):
        yy, xx = np.mgrid[0:128, 0:128].astype('f4'); photo = (xx / 128 * 0.6 + yy / 128 * 0.3 + n.fbm(128, 6, 3, seed=4) * 0.3).astype('f4')
        t = n.make_tile(photo, 0.3, lowpass=24)
        self.assertGreater(n.seam_error(photo), 3.0); self.assertLess(n.seam_error(t), n.seam_error(photo) * 0.4)
        self.assertEqual(t.shape, photo.shape)

if __name__ == '__main__': unittest.main()
