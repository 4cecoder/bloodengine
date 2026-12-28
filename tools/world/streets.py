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


def encode(poly,x,z,kind=0):
    # Clip the interior as well as the edges. Otherwise triangulating an
    # intersection can span several hills with a single long diagonal.
    if poly.is_empty:
        return b''
    poly=sh.set_precision(poly,0.02)
    grid=np.arange(0,256,16)
    a,b=np.meshgrid(grid+x,grid+z)
    cells=sh.box(a.ravel(),b.ravel(),a.ravel()+16,b.ravel()+16)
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
    q[:,0,0]|=(kind&3)<<14
    q[:,0,1]|=(kind>>2)<<14
    return q.astype('<u2').tobytes()


def bake(source,destination=city.WORLD):
    from network import Graph,extract
    from alignment import solve
    from surfaces import regions
    from street_grade import grade
    if source=="--cached":
        from network import survey
        rows,signs=survey()
    else:
        rows,signs=extract(source)
    g=Graph(rows,signs,city.terrain()[0])
    from trails import shortcuts
    from handoffs import write
    links=shortcuts(g)
    print("Invented trails",[(key,p[0],p[-1]) for key,t,p in links])
    g=Graph(rows+links,signs,city.terrain()[0])
    xy,y,_=solve(g)
    write(g,xy,y,destination)
    streets,walks,earth,trails,centre,lanes,junctions,bars,ruts,grass=regions(g,xy)
    reserve=city.sites().buffer(-3)
    lots=sh.STRtree([sh.Polygon(r[3]) for r in records()])
    h,wet,_=city.terrain()
    out=bytearray(b'STR2')
    link=approach()
    print(link,flush=True)
    for i in range(-24,24):
        for j in range(-24,24):
            x,z=i*256,j*256
            tile=box(x,z,x+256,z+256).intersection(box(-5990,-5990,5990,5990))
            if tile.is_empty:
                continue
            def cover(tree):
                geom=tree.geometries[np.sort(tree.query(tile))]
                return sh.union_all(sh.intersection(geom,tile),grid_size=.02)
            road=cover(streets).difference(reserve)
            walk=cover(walks).difference(reserve)
            dirt=cover(earth).difference(reserve)
            tread=cover(trails).difference(reserve)
            if link.intersects(tile):
                road=road.union(link.buffer(4).intersection(tile))
                walk=walk.union(link.buffer(5.5).intersection(tile))
            if all(p.is_empty for p in (road,walk,dirt,tread)):
                continue
            water=sh.union_all(city.raster(tile,wet))
            # The old drainage raster predates the engineered hospital ramp.
            if link.intersects(tile):
                water=water.difference(link.buffer(5.6))
            blocked=water.union(cover(lots).buffer(.25))
            road=road.simplify(.09).difference(blocked)
            dirt=dirt.difference(blocked).difference(road)
            walk=walk.simplify(.09).difference(blocked).difference(road).difference(dirt)
            tread=tread.difference(blocked).difference(road).difference(dirt).difference(walk)
            paint=road.difference(cover(junctions))
            yellow=cover(centre).intersection(paint)
            white=cover(lanes).intersection(paint).difference(yellow)
            white=white.union(cover(bars).intersection(road)).difference(yellow)
            tracks=cover(ruts).intersection(dirt)
            middle=cover(grass).intersection(dirt).difference(tracks)
            dirt=dirt.difference(tracks).difference(middle)
            a=encode(road,x,z)+encode(dirt,x,z,2)+encode(yellow,x,z,4)+encode(white,x,z,5)
            a+=encode(tracks,x,z,6)+encode(middle,x,z,7)
            b=encode(walk,x,z,1)+encode(tread,x,z,3)
            if a or b:
                out.extend(struct.pack('<BBII',i+24,j+24,len(a)//12,len(b)//12))
                out.extend(a+b)
        print(i,len(out),flush=True)
    (destination/"streets.grade").write_bytes(grade(g,xy,y))
    return out


if __name__=="__main__":
    target=Path(sys.argv[2])
    target.write_bytes(bake(sys.argv[1],target.parent))
