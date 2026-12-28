"""Audit the shipped street tiles, including the ramp across the grade seam."""
import struct

import numpy as np
import shapely as sh

from streets import approach, city


def tiles():
    data=(city.WORLD/"streets.bin").read_bytes()
    assert data[:4]==b"STR1"
    pos=4
    while pos<len(data):
        i,j,r,w=struct.unpack_from("<BBII",data,pos)
        pos+=10
        x,z=(i-24)*256,(j-24)*256
        q=np.frombuffer(data,"<u2",(r+w)*6,pos).reshape(-1,3,2)
        assert q.max()<=12800
        pos+=12*(r+w)
        yield x,z,r,q.astype(float)*.02+[x,z]
    assert pos==len(data)


def check():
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
        if sh.intersects(link,sh.box(x,z,x+256,z+256)):
            road.extend(sh.polygons(pts[:r]))
        count+=len(pts)
    assert len(seen)>750 and count>600000
    gap=link.difference(sh.union_all(road).buffer(.02))
    assert gap.is_empty,gap.length
    print(len(seen),count,"continuous campus approach")


if __name__=="__main__":
    check()
