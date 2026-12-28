"""Shared street trenches. The pressure networks run against the drain tree."""
from collections import defaultdict
from math import dist,ceil,atan2,sin,cos
from heapq import heappush,heappop
import json,struct
from shapely import STRtree,Point
from power import streets,ground,lots

def mains(data,nodes,path):
    edges=defaultdict(set)
    positions={}
    def pit(p,angle,w):
        x,z=p
        key=round(x/3),round(z/3)
        positions.setdefault(key,(x+w*sin(angle),z-w*cos(angle),angle))
        return key
    for street,w in streets(data):
        if any(max(map(abs,p))>5960 for p in street.coords): continue
        bends=set([0,street.length])
        length=0
        coords=list(street.coords)
        for a,b,c in zip(coords,coords[1:],coords[2:]):
            length+=dist(a,b)
            if dist(a,c)<.97*(dist(a,b)+dist(b,c)): bends.add(length)
        ds=sorted(bends)
        for a,b in zip(ds,ds[1:]):
            n=ceil((b-a)/76)
            for i in range(1,n): bends.add(a+(b-a)*i/n)
        last=None
        for d in sorted(bends):
            a,b=street.interpolate(max(0,d-.5)),street.interpolate(d+.5)
            key=pit(street.interpolate(d).coords[0],atan2(b.y-a.y,b.x-a.x),w)
            if last is not None and key!=last:
                edges[last].add(key)
                edges[key].add(last)
            last=key
    shore=[]
    for rings in json.load(open('assets/world/land.lakes.json')).values():
        for ring in rings:
            for part in ring:
                for lon,lat in part:
                    p=((lon+43.3219)*102446,-(lat+23.0116)*110770)
                    if max(map(abs,p))<5990: shore.append(p)
    water=STRtree([Point(p) for p in shore])
    rows=[]
    visited={}
    seeds=sorted(edges,key=lambda k:ground(positions[k][:2]))
    for start in seeds:
        if start in visited: continue
        p=shore[water.nearest(Point(positions[start][:2]))]
        root=len(rows)
        rows.append([*p,root,-2.0,0])
        todo=[(0,start,root)]
        while todo:
            cost,k,parent=heappop(todo)
            if k in visited: continue
            x,z,angle=positions[k]
            i=len(rows)
            visited[k]=i
            rows.append([x,z,parent,ground((x,z))-1.4,0])
            if dist((x,z),(2681,-2329))>380 and dist((x,z),(0,0))>80:
                def add(name,off,h=0):
                    nodes.append((name,x+off*cos(angle),z+off*sin(angle),angle,h,0,0,1,0))
                add('manhole',0)
                add('drain',.9)
                if len(edges[k])>=3:
                    add('hydrant',-1)
                    add('signal',-2)
            for neighbor in sorted(edges[k]):
                if neighbor not in visited:
                    heappush(todo,(cost+dist((x,z),positions[neighbor][:2]),neighbor,i))
    index=STRtree([Point(r[:2]) for r in rows])
    for key,_,_,poly in lots():
        p=poly.centroid.coords[0]
        rows.append([*p,int(index.nearest(Point(p))),ground(p)-.85,key])
    for x,z,parent,y,key in reversed(rows):
        row=rows[parent]
        row[3]=min(row[3],y-.003*dist((x,z),row[:2]))
    with path.open('wb') as f:
        for x,z,parent,y,key in rows:
            f.write(struct.pack('<iiIiI',round(x*100),round(z*100),parent,round(y*1000),key))
