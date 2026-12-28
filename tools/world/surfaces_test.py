import shapely as sh
from sections import section
from surfaces import markings,recognise


def check():
    line=sh.LineString([(0,0),(60,0),(100,5)])
    for one in ("yes","no"):
        t=dict(highway="residential",lanes="2",oneway=one)
        yellow,white=markings(line,section(t))
        assert bool(yellow)==(one=="no")
        assert bool(white)==(one=="yes")
    assert markings(line,section(dict(highway="track")))==([],[])
    assert recognise(dict(highway="trunk_link"),False,4)=="ramp"
    assert recognise(dict(highway="residential",junction="roundabout"),False,3)=="roundabout"


if __name__=="__main__":
    check()


def paint_test():
    from surfaces import crossing
    parts=crossing([0,0],[1,0],3,True,True)
    assert len(parts)>=6
    assert all(sh.box(-6,-3,6,3).covers(p) for p in parts)
    assert not any(p.intersection(q).area for i,p in enumerate(parts) for q in parts[:i])


if __name__=="__main__":
    paint_test()
