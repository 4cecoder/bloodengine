import unittest
import numpy as np
from kit import models, bounds
from lanes import dress

class Kit(unittest.TestCase):
    def test_profiles(self):
        levels = [models(i) for i in range(3)]
        self.assertGreaterEqual(len(levels[0]), 80)
        for name in levels[0]:
            meshes = [m[name] for m in levels]
            a,b,c = map(len, meshes)
            self.assertTrue(a>b>c>3, (name,a,b,c))
            for mesh in meshes:
                p = np.array([t[:3] for t in mesh])
                self.assertTrue(np.all(np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)>1e-9),name)
                self.assertGreater(np.ptp(p.reshape(-1,3),axis=0).max(),.08,name)

    def test_access(self):
        for use in ('hospital','shop','flat','kitchen'):
            def row(seed):
                return dress(use,32,3.8,[(5,7),(16,18)],seed)
            self.assertEqual(row(3),row(3))
            self.assertNotEqual(row(3),row(9))
            self.assertFalse(dress(use,20,1.19,[],1))
            for seed in range(15):
                boxes=[]
                for name,x,y,z in row(seed):
                    lo,hi=bounds[name]+[x,y,z]
                    self.assertLessEqual(hi[2],1.3)
                    self.assertGreaterEqual(lo[2],-1e-6)
                    for a,b in [(5,7),(16,18)]:
                        self.assertTrue(hi[0]<=a or lo[0]>=b)
                    for u,v in boxes:
                        self.assertFalse(np.all((lo<v)&(hi>u)), name)
                    boxes.append((lo,hi))
