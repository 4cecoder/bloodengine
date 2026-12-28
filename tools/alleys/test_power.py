import unittest
from power import height

class Power(unittest.TestCase):
    def test_tension(self):
        self.assertAlmostEqual(height(0,36,3),0)
        self.assertAlmostEqual(height(36,36,3),3)
        self.assertLess(height(18,36,0,45),height(18,36,0,10))
        self.assertLess(height(18,36,0,20,2),height(18,36,0))
        self.assertGreater(7+height(20,40,0,45),5.5)
