"""An opening owns the whole depth of its bay, including overhead fittings."""
from kit import bounds
from random import Random

stock={
 'hospital':'staff oxygen clinical dock cabinet ashtray bench generator fuel',
 'kitchen':'bin crate bottle keg carton broom bucket',
 'flat':'pot bowl bike chair tin mop ball motorcycle',
 'shop':'pallet carton crate keg rack bin table sack',
 'garden':'bench tree fern palm bowl hedge pot',
 'beach':'palm bench rack bollard bike hydrant pot',
}
wall={
 'hospital':'lamp cctv notice meter vent downpipe conduit',
 'kitchen':'flue vent sign lamp downpipe hose',
 'flat':'washing ac windowbox grille tiles flowers ivy meter',
 'shop':'awning shutter sign poster lamp mural junction',
 'garden':'fern weed moss',
 'beach':'phone post board lamp tiles ac',
}
heights=dict(lamp=2.4,cctv=2.9,meter=1.2,vent=2.1,notice=1.6,sign=2.35,ac=2.4,
             washing=2.85,windowbox=1.1,grille=1.3,tiles=.67,flowers=1.8,ivy=1.9,
             awning=2.5,poster=1.67,mural=1.25,junction=1.2,phone=1.1,post=1,board=1,hose=.5)

def dress(use,length,gap,doors,seed):
    rng=Random(seed)
    placed=[]
    boxes=[]
    def fit(name,x,y,offset):
        a,b=bounds[name]
        z=offset-a[2]
        lo,hi=bounds[name]+[x,y,z]
        if lo[0]<0 or hi[0]>length or hi[2]>(gap-1.2)/2: return
        if any(hi[0]>u and lo[0]<v for u,v in doors): return
        if any(all((lo<v+.015)&(hi>u-.015)) for u,v in boxes): return
        boxes.append((lo,hi))
        placed.append((name,x,y,z))
    for items,step in [(stock[use],1.65),(wall[use],1.34),('channel drain weed puddle',2.15)]:
        deck=items.split()
        rng.shuffle(deck)
        for i in range(int(length/step)):
            name=deck[i%len(deck)]
            fit(name,(i+.5)*step,heights.get(name,-bounds[name][0,1]),.005 if items==wall[use] else .06)
    return placed

def frontage(poly,kind,key,neighbors,owner):
    """Longest convex edge. Reserve its middle for town's inferred entrance."""
    from math import dist,atan2,cos,sin,pi
    from shapely import LineString
    if kind not in (1,2,3,4) or not poly.equals(poly.convex_hull): return
    edges=list(zip(poly.exterior.coords,list(poly.exterior.coords)[1:]))
    a,b=max(edges,key=lambda e:dist(*e))
    if poly.exterior.is_ccw: a,b=b,a
    length=dist(a,b)
    if length<8: return
    inward=.68 if kind==2 else .32
    angle=atan2(b[1]-a[1],b[0]-a[0])
    c,s=cos(angle),sin(angle)
    def point(x,z): return a[0]+x*c-z*s,a[1]+x*s+z*c
    line=LineString([point(.9,0),point(length-.9,0)])
    if any(j!=owner for j in neighbors.query(line,predicate='dwithin',distance=3.6)): return
    mid=(length-2)/2
    use='shop' if kind==2 else 'kitchen' if kind==4 else 'flat'
    for name,x,y,z in dress(use,min(22,length-2),3.6,[(mid-2.45,mid+2.45)],key):
        u,v=point(x+1,z-inward)
        yield name,u,v,angle,y,0,0,1,0
