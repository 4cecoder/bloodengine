"""Check the shipped city, including edges and interiors, against the game maps."""
import struct
import sys
from collections import Counter

import numpy as np
import shapely as sh

import city


def records():
    data = (city.WORLD/"city.bin").read_bytes()
    assert data[:4] == b"RIO3"
    i = 4
    while i<len(data):
        seed,kind,floors,n,k = struct.unpack_from("<IBBBH",data,i)
        i+=9
        pts = np.frombuffer(data,"<i4",2*n,i).reshape(-1,2)*.01
        i+=8*n
        cap = np.frombuffer(data,[("x","<i4"),("z","<i4"),("h","<u2")],k,i)
        i+=10*k
        yield seed,kind,floors,pts,cap
    assert i==len(data)


def check(source=None):
    rows=list(records())
    polys=np.array([sh.Polygon(pts) for _,_,_,pts,_ in rows])
    assert len(rows)>10000 and len(set(r[0] for r in rows))==len(rows)
    assert sh.is_valid(polys).all() and sh.is_ccw(sh.get_exterior_ring(polys)).all()
    assert sh.contains(city.MAP,polys).all()
    assert not sh.intersects(city.sites(),polys).any()
    assert set(r[1] for r in rows)==set(range(6))
    h,wet,roads=city.terrain()
    reject=wet|roads
    for poly,(key,_,_,pts,cap) in zip(polys,rows):
        assert not sh.intersects(city.raster(poly,reject),poly).any(), key
        tri=np.stack([cap["x"],cap["z"]],axis=1).reshape(-1,3,2)*.01
        a,b,c=tri.transpose(1,0,2)
        u,v=b-a,c-a
        area=abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()*.5
        assert abs(area-poly.area)<.012*poly.length,key
    if source:
        _,ways,_,_=city.ways(source)
        buffers=sh.STRtree([r.buffer(width,quad_segs=3) for r,width,_ in ways])
        assert not buffers.query(polys,predicate="intersects").size
    # Test the separate quarter-metre routing network too.
    traffic=(city.WORLD/"traffic.bin").read_bytes()
    n,m=struct.unpack_from("<II",traffic,4)
    xy=(np.frombuffer(traffic,"<u2",2*n,20).reshape(-1,2).astype(float)-32768)*.25
    edges=np.ndarray((m,2),dtype="<u2",buffer=traffic,offset=20+n*4,strides=(7,2))
    hit=sh.STRtree(sh.linestrings(xy[edges])).query(polys,predicate="intersects")
    assert not hit.size,[rows[i][0] for i in hit[0][:20]]
    print(len(rows),Counter(r[1] for r in rows),"clear")


if __name__=="__main__":
    check(*sys.argv[1:])
