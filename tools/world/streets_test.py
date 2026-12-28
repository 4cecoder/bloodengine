"""Audit the shipped street tiles, including the ramp across the grade seam."""
import struct

import numpy as np
import shapely as sh

from streets import approach, city


def tiles(materials=False):
    data=(city.WORLD/"streets.bin").read_bytes()
    assert data[:4]==b"STR2"
    pos=4
    while pos<len(data):
        i,j,r,w=struct.unpack_from("<BBII",data,pos)
        pos+=10
        x,z=(i-24)*256,(j-24)*256
        q=np.frombuffer(data,"<u2",(r+w)*6,pos).reshape(-1,3,2).copy()
        kind=(q[:,0,0]>>14)+4*(q[:,0,1]>>14)
        assert np.all(kind<8)
        q[:,0]&=16383
        assert q.max()<=12800
        pos+=12*(r+w)
        record=x,z,r,q.astype(float)*.02+[x,z]
        yield (*record,kind) if materials else record
    assert pos==len(data)


def check():
    from city_test import records
    lots=sh.STRtree([sh.Polygon(p) for _,_,_,p,_ in records()])
    seen=set()
    link=approach()
    road=[]
    count=0
    for x,z,r,pts in tiles():
        assert (x,z) not in seen
        seen.add((x,z))
        a,b=(pts[:,1]-pts[:,0]).T
        c,d=(pts[:,2]-pts[:,0]).T
        assert np.all(a*d-b*c<0)
        assert not lots.query(sh.polygons(pts),predicate="intersects").size,(x,z)
        if sh.intersects(link,sh.box(x,z,x+256,z+256)):
            road.extend(sh.polygons(pts[:r]))
        count+=len(pts)
    assert len(seen)>750 and count>600000
    gap=link.difference(sh.union_all(road).buffer(.02))
    assert gap.is_empty,gap.length
    print(len(seen),count,"continuous campus approach")


if __name__=="__main__":
    check()
