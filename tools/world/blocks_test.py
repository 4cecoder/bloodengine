from blocks import *


def check():
    for name,parts in catalogue():
        assert all(s.width>0 for s in parts)
        assert sum(s.width for s in parts)<110
    # osm2lanes/src/tests.rs, way with sidewalk=both and two travel lanes, s|dd|s.
    two=profile(dict(highway="residential",oneway="no",sidewalk="both"))
    assert [s.role for s in two if s.role not in ("kerb","gutter")]==["walk","lane","lane","walk"]
    bus=profile({"highway":"busway","lanes":"2"})
    assert sum(s.role=="bus" for s in bus)==2
    cycle=profile({"highway":"residential","cycleway:right":"track","parking:left":"parallel"})
    assert {"cycle","parking"}<={s.role for s in cycle}
    for count in range(2,6):
        road=profile({"highway":"motorway","lanes":str(count)})
        assert sum(s.role=="lane" for s in road)==count
        assert road[0].role==road[-1].role=="shoulder"


if __name__=="__main__":
    check()
