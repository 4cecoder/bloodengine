"""Feeder bake. Locations from OpenStreetMap, connections inferred."""
from math import asinh, cosh, sinh, atan2, dist, ceil, sin, cos, tau
from pathlib import Path
import struct
import numpy as np
from shapely import Polygon, Point, LineString, STRtree
from kit import Workshop, iron, steel, china, glass, zinc, red, gold, light, teal, blue

def height(x,length,rise,temp=25,weight=1,tension=200):
    # Unequal supports. Horizontal tension / distributed weight is a.
    a=tension/(weight*(1+.003*(temp-25)))
    mid=length/2-a*asinh(rise/(2*a*sinh(length/(2*a))))
    return a*(cosh((x-mid)/a)-cosh(mid/a))

def equipment(lod):
    s=Workshop(lod)
    R,P,L=s.pipe,s.panel,s.lathe
    for name in ('pole','transformer'):
        s.start(name)
        L(zinc,0,0,0,(0,.34),(11,.18))
        for h in (7,8,10.6):
            P(steel,0,h,0,2.2,.1,.11)
            for x in (-.9,0,.9): L(glass,x,h,0,(0,.12),(.18,.09),(.21,.14))
        R(steel,.048,(0,8,0),(0,9,1.4),(0,9,2))
        P(light,0,8.95,2,.35,.13,.66)
        if lod<2:
            P(iron,0,6.5,.18,.24,.46,.24)
            R(iron,.026,*[(.31*cos(i*tau/14),6.9+.31*sin(i*tau/14),.22) for i in range(15)])
        if name=='transformer':
            L(steel,0,8.3,.47,(0,.65),(1,.65),(1.04,.75))
            for x in (-.22,0,.22):
                R(red,.043,(x,9.34,.47),(x,9.74,.47))
                R(iron,.017,(x,9.74,.47),(x,10.8,0))
    for name in ('tower','mast','water_tower'):
        s.start(name)
        h=32 if name=='tower' else 16
        n=(8,5,3)[lod]
        def leg(i,j):
            r=(1-j/n)*2.4+.42
            return (r*(1 if i%4<2 else -1),h*j/n,r*(1 if i%4 in (0,3) else -1))
        for i in range(4):
            R(steel,.105,leg(i,0),leg(i,n))
            for j in range(n):
                R(zinc,.052,leg(i,j),leg(i+1,j+1))
                if lod<2: R(steel,.046,leg(i+1,j),leg(i,j+1))
        if name=='tower':
            for y in (25,30):
                R(steel,.16,(-5,y,0),(5,y,0))
                for x in (-4,4):
                    R(zinc,.08,(0,y+2,0),(x,y,0))
                    L(teal,x,y-1,0,(0,.2),(1,.2))
        if name=='mast':
            for x in (-.7,.7): P(china,x,15,0,.44,3,.47)
        if name=='water_tower': L(blue,0,16,0,(0,2),(2,6),(5,6),(5.5,4))
    s.start('substation')
    for x in (-3,0,3):
        P(steel,x,1.5,0,2.4,3,2.2)
        for dx in (-.84,0,.84): L(glass,x+dx,3,0,(0,.28),(1,.19))
    for z in (-4,4):
        for x in range(-6,7): R(iron,.04,(x,0,z),(x,2.2,z))
        R(steel,.05,(-6,2,z),(6,2,z))
    for x in (-6,6):
        for j in range(5): R(iron,.045,(x,j*.48,-4),(x,j*.48,4))
    R(gold,.074,(-4,4,0),(4,4,0))
    s.start('bird')
    L(iron,0,0,0,(0,.06),(.1,.19),(.22,.07))
    R(gold,.021,(0,.16,.04),(0,.16,.14))
    for name,lines in [('span',[(10.8,x) for x in (-.9,0,.9)]+[(8.2,0),(7.2,.2),(7.2,.3),(7.2,.43)]),
                       ('high',[(y,x) for y in (24,29) for x in (-4,4)]),('drop',[(0,0)])]:
        s.start(name)
        n=(20,12,6)[lod]
        for y,z in lines:
            for i in range(n):
                a,b=i/n,(i+1)/n
                s.mesh.extend([((a,y-.012,z),(b,y-.012,z),(b,y+.012,z),iron),
                               ((a,y-.012,z),(b,y+.012,z),(a,y+.012,z),iron)])
    return s.parts

def lots():
    b=Path('assets/world/city.bin').read_bytes()
    i=4
    while i<len(b):
        key,kind,floors,n,m=struct.unpack_from('<IBBBH',b,i)
        i+=9
        poly=Polygon(np.frombuffer(b,'<i4',2*n,i).reshape(-1,2)*.01)
        i+=8*n+10*m
        yield key,kind,floors,poly

grid=np.memmap('assets/world/land.bin','<u2','r',offset=12,shape=(2667,2667))
def ground(p):
    x,z=p
    return (int(grid[round(z/4.5)+1333,round(x/4.5)+1333])-3000)/50

def streets(data):
    return [(LineString(p),w) for k,w,p in data if k=='road' and len(p)>1]

def network(data):
    buildings=list(lots())
    tree=STRtree([b[-1] for b in buildings])
    nodes=[]
    def add(name,p,parent=0,angle=0,y=0,key=0,length=1,rise=0):
        nodes.append((name,*p,angle,y,parent,key,length,rise))
        return len(nodes)
    def clear(line,r=.6):
        return not len(tree.query(line,predicate='dwithin',distance=r))
    def valid(p):
        return max(map(abs,p))<5980 and dist(p,(2681,-2329))>370 and dist(p,(0,0))>72
    def wire(a,b,parent,hv=False):
        length=dist(a,b)
        if not 2<length<900 or not clear(LineString([a,b]),5 if hv else 1.2): return parent
        if hv and length>110:
            mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
            join=add('tower',mid,wire(a,mid,parent,True))
            return wire(mid,b,join,True)
        rise=ground(b)-ground(a)
        for i in range(1,25):
            t=i/25
            p=(a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
            if ground(a)+height(length*t,length,rise,45,tension=1200 if hv else 200)-ground(p)<(-15 if hv else -1.55):
                return parent
        angle=atan2(b[1]-a[1],b[0]-a[0])
        if not hv and len(nodes)%7==0:
            p=((a[0]+b[0])/2,(a[1]+b[1])/2)
            add('bird',p,parent,angle,ground(a)+height(length/2,length,rise)+8.2-ground(p))
        return add('high' if hv else 'span',a,parent,angle,0,0,length,rise)
    stations=[]
    used=set()
    for k,w,pts in data:
        if k not in ('line','minor_line'): continue
        prev=None
        parent=0
        for p in pts:
            if not valid(p) or not clear(Point(p),3): prev=None; continue
            if prev: parent=wire(prev,p,parent,k=='line')
            parent=add('tower' if k=='line' else 'pole',p,parent)
            used.add(tuple(p))
            prev=p
    for k,w,pts in data:
        p=pts[0]
        if not valid(p) or tuple(p) in used or k in ('line','minor_line','road','pipeline'): continue
        name={'storage_tank':'fuel','telecom':'mast','street_cabinet':'cabinet'}.get(k,k)
        if k=='substation':
            parent=min((i for i,n in enumerate(nodes,1) if n[0]=='tower'),key=lambda i:dist(nodes[i-1][1:3],p))
            stations.append((p,add(name,p,parent)))
        elif clear(Point(p)): add(name,p)
    def source(p): return min(stations,key=lambda s:dist(p,s[0]))[1]
    supports=[]
    for road,w in streets(data):
        if road.length<14: continue
        prev=None
        parent=0
        for i in range(ceil(road.length/35)):
            d=i*35+6
            a,b=road.interpolate(d),road.interpolate(d+1)
            angle=atan2(b.y-a.y,b.x-a.x)
            p=(a.x+w*sin(angle),a.y-w*cos(angle))
            if not valid(p) or not clear(Point(p),.65): prev=None; continue
            buried=dist(p,(0,0))<750
            if not prev: parent=source(p)
            elif not buried: parent=wire(prev,p,parent)
            name='cabinet' if buried else ('transformer' if not prev or i%5==0 else 'pole')
            parent=add(name,p,parent,angle)
            supports.append((p,parent,buried))
            prev=p
    supply=STRtree([Point(p) for p,i,b in supports])
    from lanes import frontage
    for owner,(key,kind,floors,poly) in enumerate(buildings):
        p,parent,buried=supports[supply.nearest(poly)]
        a,b=max(zip(poly.exterior.coords,list(poly.exterior.coords)[1:]),key=lambda pair:dist(*pair))
        centre=((a[0]+b[0])/2,(a[1]+b[1])/2)
        angle=atan2(b[1]-a[1],b[0]-a[0])
        if poly.exterior.is_ccw: angle+=tau/2
        # Leave the middle of the entrance clear.
        inset=(.68 if kind==2 else .32) if poly.equals(poly.convex_hull) else 0
        offset=min(1.75,dist(a,b)*.34)
        meter=(centre[0]+offset*cos(angle)+inset*sin(angle),centre[1]+offset*sin(angle)-inset*cos(angle))
        length=dist(p,meter)
        if not buried and 3<length<23 and clear(LineString([p,meter]),.12):
            parent=add('drop',p,parent,atan2(meter[1]-p[1],meter[0]-p[0]),7.2,0,length,ground(meter)+4.07-ground(p)-7.2)
        add('meter',meter,parent,angle,1.2,key)
        if key%4==0:
            nodes.extend(frontage(poly,kind,key,tree,owner))
        if kind==3 and key%3==0: add('dish' if key%2 else 'aerial',centre,parent,angle,floors*2.85)
    for p,key in [((2681,-2329),4294967295),((0,0),4294967294)]:
        add('cabinet',(p[0]+45,p[1]+21),source(p),key=key)
    return nodes
