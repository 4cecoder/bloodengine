"""Bake street and pavement junctions. © OpenStreetMap contributors, ODbL 1.0."""
import struct
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import LineString, box

import city
from city_test import records


def approach():
    # grade.py Site.approach ends at the road cut by land.py grade.
    _,_,_,_,x,z,u,v,c,s=struct.unpack_from("<HHhh6i",(city.WORLD/"hospital.grade").read_bytes(),4)
    def world(i,j):
        a,b=i-u/100,j-v/100
        return (x/100+(a*c-b*s)/1e6,z/100+(a*s+b*c)/1e6)
    return LineString([world(56.317,-199.6),world(56.317+96*221.46948/100.7536,-296),
                       (2323,-2764)])


def encode(poly,x,z):
    # Clip the interior as well as the edges. Otherwise triangulating an
    # intersection can span several hills with a single long diagonal.
    if poly.is_empty:
        return b''
    poly=sh.set_precision(poly,0.02)
    grid=np.arange(0,256,8)
    a,b=np.meshgrid(grid+x,grid+z)
    cells=sh.box(a.ravel(),b.ravel(),a.ravel()+8,b.ravel()+8)
    sh.prepare(poly)
    pieces=sh.intersection(poly,cells[sh.intersects(poly,cells)])
    tris=sh.get_parts(sh.constrained_delaunay_triangles(pieces))
    pts=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3]
    q=np.rint((pts-[x,z])*50).astype(np.int32)
    a,b=(q[:,1]-q[:,0]).T
    c,d=(q[:,2]-q[:,0]).T
    det=a*d-b*c
    q[det>0]=q[det>0,::-1]
    q=q[det!=0]
    assert np.all((q>=0)&(q<=12800))
    return q.astype('<u2').tobytes()


def bake(source):
    _,ways,_,_=city.ways(source)
    lines=[]
    paths=[]
    reserve=city.sites().buffer(-3)
    for r,width,kind in ways:
        if not r.intersects(city.MAP):
            continue
        road=r.simplify(.24).buffer(width,quad_segs=3)
        if width<2:
            paths.append(road)
        else:
            lines.append(road)
            if kind not in ('motorway','trunk','service'):
                paths.append(road.buffer(1.55,quad_segs=3))
    streets,walks=sh.STRtree(lines),sh.STRtree(paths)
    lots=sh.STRtree([sh.Polygon(r[3]) for r in records()])
    h,wet,_=city.terrain()
    out=bytearray(b'STR1')
    link=approach()
    print(link,flush=True)
    for i in range(-24,24):
        for j in range(-24,24):
            x,z=i*256,j*256
            tile=box(x,z,x+256,z+256).intersection(box(-5990,-5990,5990,5990))
            if tile.is_empty:
                continue
            def cover(tree):
                geom=tree.geometries[tree.query(tile)]
                return sh.union_all(sh.intersection(geom,tile),grid_size=.02)
            road=cover(streets).difference(reserve)
            walk=cover(walks).difference(reserve)
            if link.intersects(tile):
                road=road.union(link.buffer(4).intersection(tile))
                walk=walk.union(link.buffer(5.5).intersection(tile))
            if road.is_empty and walk.is_empty:
                continue
            water=sh.union_all(city.raster(tile,wet))
            # The old drainage raster predates the engineered hospital ramp.
            if link.intersects(tile):
                water=water.difference(link.buffer(5.6))
            blocked=water.union(cover(lots).buffer(.1))
            road=road.difference(blocked).simplify(.12)
            walk=walk.difference(blocked).simplify(.12).difference(road)
            a,b=encode(road,x,z),encode(walk,x,z)
            if a or b:
                out.extend(struct.pack('<BBII',i+24,j+24,len(a)//12,len(b)//12))
                out.extend(a+b)
        print(i,len(out),flush=True)
    return out


if __name__=="__main__":
    Path(sys.argv[2]).write_bytes(bake(sys.argv[1]))
