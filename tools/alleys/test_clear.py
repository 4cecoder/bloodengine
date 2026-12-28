import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from clear import WORLD,clear,covers,load,world
import clear as c

class Clear(unittest.TestCase):
    def test_a_door_slides_off_a_window_and_a_sign_there_goes(self):
        old=c.openings
        c.openings=lambda name:[(10.0,20.0,1.0,0.0,.9,2.7)] if name=='hospital' else []
        try:
            sizes={'door':(-.5,.5,0,2.1,0),'sign':(-.3,.3,-.2,.2,0),'pot':(-.2,.2,0,.5,0)}
            rows=[(n,*world(x,20.1,0,'hospital'),y,0,0,1,0) for n,x,y in [('door',10,0),('sign',10,1.5),('sign',14,1.5),('pot',10,0)]]
            out,gone,moved=clear(rows,sizes)
        finally: c.openings=old
        self.assertEqual([r[0] for r in out],['door','sign','pot'])
        self.assertEqual((gone,moved),(1,1))
        x,_,_=c.local(*out[0][1:4],'hospital')
        self.assertGreater(abs(x-10),1.4)
    def test_the_made_town_has_nothing_left_over_an_opening(self):
        _,_,sizes,rows=load(WORLD/'alleys.bin')
        self.assertEqual(clear(rows,sizes)[1:],(0,0))

if __name__=='__main__': unittest.main()
