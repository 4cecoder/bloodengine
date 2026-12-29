"""Bake surveyed footprints and street approaches. © OpenStreetMap contributors, ODbL 1.0."""
import json
from collections import Counter
from pathlib import Path
import math
import struct
import sys

import numpy as np
import osmium
import shapely as sh
from shapely import LineString, Point, Polygon, STRtree, box

WORLD = Path("assets/world")
SCALE = 111320 * math.cos(math.radians(23.0116))
MAP = box(-5990, -5990, 5990, 5990)
WIDTH = {"motorway": 7, "trunk": 6, "primary": 5, "secondary": 4,
         "tertiary": 3.5, "residential": 3, "unclassified": 3, "service": 2,
         "footway": .8, "pedestrian": 1.6, "path": .7, "steps": .8, "living_street": 2.5}


# Beside Windsor Tower: the map says nothing of its height, and from the rooftop one looks over it.
HEIGHTS = {732563379: {"building:levels": "16"}}


def ways(source):
    buildings, roads, districts, open_space = [], [], [], []
    reader = osmium.FileProcessor(source).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
    for w in reader:
        t = w.tags
        if not any(k in t for k in ("building", "highway", "landuse", "leisure", "natural", "aeroway")):
            continue
        p = w.nodes[0].location
        if not p.valid() or abs(p.lon+43.3219) > .08 or abs(p.lat+23.0116) > .08:
            continue
        pts = [((n.lon+43.3219)*SCALE, -(n.lat+23.0116)*110770) for n in w.nodes if n.location.valid()]
        if "highway" in t and len(pts) >= 2 and t.get("tunnel", "no") == "no":
            hw = t["highway"].removesuffix("_link")
            if hw in WIDTH:
                roads.append((LineString(pts), WIDTH[hw],hw))
        if len(pts)<4 or pts[0]!=pts[-1]:
            continue
        poly = Polygon(pts)
        if not poly.is_valid or poly.area<18:
            continue
        if "building" in t and t["building"] not in {"no","roof","ruins","bridge","carport","construction"}:
            if MAP.contains(poly):
                buildings.append((w.id, poly, dict(t) | HEIGHTS.get(w.id, {})))
        if t.get("landuse") in {"industrial","commercial","residential","retail"}:
            districts.append((poly,t["landuse"]))
        if t.get("leisure") in {"pitch","stadium","park","golf_course","sports_centre","playground"} or t.get("landuse") in {"cemetery","forest","grass","recreation_ground"} or t.get("natural") in {"water","beach","wetland"} or t.get("aeroway")=="aerodrome":
            open_space.append(poly)
    # Round Windsor Tower the map lacks most buildings, so their outlines come from Overture Maps (ODbL): neighbours.json, in the game's
    # metres. Nothing says how tall they are; the photographs show towers.
    known = STRtree([p for _,p,_ in buildings])
    for i,pts in enumerate(json.loads((Path(__file__).parent/"neighbours.json").read_text())):
        poly = Polygon(pts)
        if not any(buildings[k][1].intersection(poly).area>.2*poly.area for k in known.query(poly)):
            tall = 11+(i*5)%6 if poly.area>380 else 4+(i*3)%7      # Windsor Tower's deck, 63 m up, looks over them
            buildings.append((100+i,poly,{"building":"apartments","building:levels":str(tall)}))
    return sorted(buildings),roads,districts,open_space


def sites():
    reserved = [box(-4065,-1730,-3475,-1440),LineString([(-5178.3,-2305.2),(-5129.2,-3198.7)]).buffer(55)]
    for name in ("hospital","windsor"):
        nx,nz,x,z,u,v,a,b,c,s = struct.unpack_from("<HHhh6i",(WORLD/f"{name}.grade").read_bytes(),4)
        reserved.append(Polygon([(u/100+(i-a/100)*c/1e6-(j-b/100)*s/1e6,
                                  v/100+(i-a/100)*s/1e6+(j-b/100)*c/1e6)
                                 for i,j in box(x,z,x+nx-1,z+nz-1).exterior.coords]))
    return sh.union_all(reserved).buffer(3)


def terrain():
    h = np.memmap(WORLD/"land.bin","<u2","r",offset=12,shape=(2667,2667)).astype(float)*.02-60
    f = np.memmap(WORLD/"land.bin","B","r",offset=12+2*h.size,shape=h.shape)
    # Include channel and lagoon cells, plus all four samples of wet bilinear quads.
    wet = ((f&84)!=0) | (h<=0.0)
    wet = np.logical_or.reduce([np.roll(wet,(i,j),(0,1)) for i in (-1,0,1) for j in (-1,0,1)])
    return h,wet,(f&1)!=0


def raster(poly,mask):
    a,b,c,d = poly.bounds
    x,z = math.floor(a/4.5)+1332,math.floor(b/4.5)+1332
    j,i = np.nonzero(mask[z:math.ceil(d/4.5)+1335,x:math.ceil(c/4.5)+1335])
    u,v = (x+i-1333)*4.5,(z+j-1333)*4.5
    return sh.box(u-2.25,v-2.25,u+2.25,v+2.25)


def height(h,p):
    return h[round(p.y/4.5)+1333,round(p.x/4.5)+1333]


def style(poly,t,zone,h,seed):
    typ = t["building"]
    ctr = poly.centroid
    levels = t.get("building:levels","").split(";")[0]
    try:
        levels = int(float(levels)) if levels else round(float(t.get("height","0").split()[0])/3.2)
    except (ValueError,IndexError,OverflowError):
        levels = 0
    y = height(h,ctr)
    beach = ctr.y > -750 and ctr.x<1700
    if typ in {"church","chapel","cathedral"} or t.get("amenity")=="place_of_worship":
        return 5,1
    if typ in {"industrial","warehouse","hangar"} or zone=="industrial":
        return 4,1
    if (typ=="yes" and poly.area>2500 and levels==0) or typ in {"commercial","retail","shop","supermarket","school","university","public"} or "shop" in t or zone in {"retail","commercial"} and typ=="yes" and levels<5:
        return 2,min(6,max(1,levels or 1+seed%2))
    if typ in {"apartments","hotel","office","hospital"} or levels>=5 or (poly.area>230 and y<32 and typ!="house"):
        return 0,min(38,max(3,levels or (10 if beach else 5)+seed%10))
    if y>22 and levels<5:
        return 3,max(1,levels or 1+seed%3)
    return 1,max(1,min(4,levels or 1+seed%2))


def clean(source):
    buildings,roads,districts,open_space = ways(source)
    h,wet,asphalt = terrain()
    blocked = wet|asphalt
    zones = STRtree([p for p,_ in districts])
    reserve = sites()
    buffers = [r.buffer(w,quad_segs=3) for r,w,_ in roads]
    road_area = STRtree(buffers)
    taken = STRtree([p for _,p,_ in buildings])
    lots = []
    for idx,(key,poly,t) in enumerate(buildings):
        if reserve.intersects(poly):
            continue
        zone = min((districts[k] for k in zones.query(poly.centroid,predicate="within")),key=lambda x:x[0].area,default=(None,""))[1]
        kind,floors = style(poly,t,zone,h,key)
        expanded = poly.buffer(2)
        obstacles = [buffers[i] for i in road_area.query(expanded,predicate="intersects")]
        obstacles.extend(raster(expanded,blocked))
        margin = 1.7 if kind==0 else .65
        if obstacles:
            poly = poly.difference(sh.union_all(obstacles).buffer(margin,quad_segs=2))
        if poly.is_empty:
            continue
        poly = max(sh.get_parts(poly),key=lambda p:p.area)
        # Preserve concavities. Skip courtyards rather than roofing over them.
        if poly.area<24 or poly.interiors or poly.area<.42*buildings[idx][1].area:
            continue
        poly = sh.set_precision(poly.simplify(.18),.01)
        if poly.geom_type!="Polygon" or poly.is_empty or poly.interiors:
            continue
        if obstacles and sh.intersects(poly.buffer(margin-.25),obstacles).any():
            continue
        if any(k!=idx and (buildings[k][1].area>buildings[idx][1].area or
                (buildings[k][1].area==buildings[idx][1].area and k<idx)) and
                buildings[k][1].intersection(poly).area>.1 for k in taken.query(poly)):
            continue
        poly = sh.orient_polygons(poly)
        lots.append((key,poly,kind,floors))
    print(len(buildings),"surveyed",len(roads),"streets",len(lots),"clear",Counter(i for _,_,i,_ in lots),flush=True)
    return lots,roads,road_area,h,blocked,taken,STRtree(open_space),zones,districts


def infill(roads,road_area,h,blocked,taken,parks,zones,districts):
    # The road owns a row on each side. Earlier rows reserve space at junctions.
    buckets = {}
    # Where the real outlines are known nothing is invented between them (neighbours.json reaches 450 m from Windsor Tower).
    reserved = sites().union(Point(27,-118).buffer(450))
    sh.prepare(reserved)
    serial = 0
    for line,width,hw in roads:
        if hw not in {"primary","secondary","tertiary","residential","unclassified","living_street","service","steps","footway","path"}:
            continue
        length = line.length
        if length<9 or not line.intersects(MAP):
            continue
        mid = line.interpolate(.5,normalized=True)
        if not MAP.contains(mid):
            continue
        zone = min((districts[k] for k in zones.query(mid,predicate="within")),key=lambda x:x[0].area,default=(None,""))[1]
        hill = height(h,mid)>24
        small = hw in {"path","footway","steps","service"}
        if small and zone!="residential" and not (hill and hw=="steps"):
            continue
        if hill and height(h,mid)>140 and not zone:
            continue
        coast = -720<mid.y<180 and mid.x<2050
        avenue = hw in {"primary","secondary"}
        for side in [-1,1]:
            d = 0
            while d<length:
                serial+=1
                seed = (serial*2654435761)&0x7fffffff
                if hill:
                    kind,w,depth,floors = 3,5+seed%4,6+seed%5,1+seed%4
                elif zone=="industrial":
                    kind,w,depth,floors = 4,24+seed%20,32,1
                elif zone in {"commercial","retail"} or avenue and seed%3==0:
                    kind,w,depth,floors = 2,13+seed%13,15,1+seed%3
                elif not small and (coast and seed%3!=0 or avenue or seed%13==0):
                    kind,w,depth,floors = 0,16+seed%10,15+seed%12,(10 if coast else 6)+seed%11
                else:
                    kind,w,depth,floors = 1,8+seed%6,9+seed%7,1+seed%2
                gap = 1.6 if hill else 10 if kind==0 else 3
                at = d+w/2
                d+=w+gap
                if at>=length:
                    break
                p = line.interpolate(at)
                if not MAP.contains(p) or height(h,p)>120 and not zone:
                    continue
                if hill and not zone and (avenue or not len(taken.query(p,predicate="dwithin",distance=130))):
                    continue
                q = line.interpolate(max(0,at-3))
                a = math.atan2(p.y-q.y,p.x-q.x)
                u,v = math.cos(a)*side,math.sin(a)*side
                offset = max(width+2,7)+(6 if kind==0 else 0)
                x,z = p.x-v*offset,p.y+u*offset
                poly = Polygon([(round(x+u*i-v*j,2),round(z+v*i+u*j,2))
                                for i,j in [(-w/2,0),(w/2,0),(w/2,depth),(-w/2,depth)]])
                if not MAP.contains(poly) or reserved.intersects(poly):
                    continue
                if any(len(tree.query(poly,predicate="dwithin",distance=1)) for tree in (parks,taken,road_area)):
                    continue
                if sh.intersects(poly,raster(poly,blocked)).any():
                    continue
                ys = [height(h,Point(pt)) for pt in poly.exterior.coords]
                if max(ys)-min(ys)>(5 if hill else 3):
                    continue
                key = math.floor(x/64),math.floor(z/64)
                if any(poly.distance(b)<1 for i in range(-1,2) for j in range(-1,2)
                       for b in buckets.get((key[0]+i,key[1]+j),())):
                    continue
                buckets.setdefault(key,[]).append(poly)
                yield seed|0x80000000,poly,kind,floors


def roof(poly,kind):
    # Clip the four planes of a hipped roof to the measured perimeter.
    # Warehouses use a short hip at either end of the long ridge.
    if kind not in (1,4,5):
        return [(x,z,0) for tri in sh.constrained_delaunay_triangles(poly).geoms
                for x,z in list(tri.exterior.coords)[:-1]]
    r = list(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    if math.dist(r[0],r[1])<math.dist(r[1],r[2]):
        r = r[1:]+r[:1]
    long,short = math.dist(r[0],r[1]),math.dist(r[1],r[2])
    u = (.15 if kind==4 else .45)*short/long
    ridge = LineString([LineString([r[0],r[3]]).interpolate(.5,normalized=True),
                        LineString([r[1],r[2]]).interpolate(.5,normalized=True)])
    a,b = [ridge.interpolate(t,normalized=True) for t in [u,1-u]]
    faces = [Polygon([r[0],r[1],b,a]),Polygon([r[2],r[3],a,b])]
    if u:
        faces.extend([Polygon([r[3],r[0],a]),Polygon([r[1],r[2],b])])
    peak = min(4,short*(.1 if kind==4 else .23))
    cap = []
    for face in faces:
        for tri in sh.constrained_delaunay_triangles(face.intersection(poly)).geoms:
            if tri.area<.0001:
                continue
            for x,z in list(tri.exterior.coords)[:-1]:
                p = Point(x,z)
                h = min(1,2*p.distance(LineString(r[:2]))/short,2*p.distance(LineString(r[2:]))/short)
                if u:
                    h = min(h,p.distance(LineString([r[3],r[0]]))/(u*long),p.distance(LineString(r[1:3]))/(u*long))
                cap.append((x,z,peak*h))
    return cap


def traffic():
    # Include the independently dated commuter map, even tunnel approaches.
    traffic = (WORLD/"traffic.bin").read_bytes()
    n,m = struct.unpack_from("<II",traffic,4)
    xy = (np.frombuffer(traffic,"<u2",2*n,20).reshape(-1,2).astype(float)-32768)*.25
    edges = np.ndarray((m,2),dtype="<u2",buffer=traffic,offset=20+n*4,strides=(7,2))
    lanes = np.ndarray((m,),dtype="B",buffer=traffic,offset=24+n*4,strides=(7,))
    return STRtree(sh.buffer(sh.linestrings(xy[edges]),np.maximum(2.5,lanes*1.75),quad_segs=2))


def bake(source):
    lots,*context = clean(source)
    lots.extend(infill(*context))
    traffic_lanes = traffic()
    lots = [lot for lot in lots if not len(traffic_lanes.query(lot[1],predicate="intersects"))]
    out = bytearray(b"RIO3")
    for key,poly,kind,floors in lots:
        pts = list(poly.exterior.coords)[:-1]
        cap = roof(poly,kind)
        if not cap or len(pts)>255:
            raise ValueError(key)
        out.extend(struct.pack("<IBBBH",key,kind,floors,len(pts),len(cap)))
        for x,z in pts:
            out.extend(struct.pack("<2i",round(x*100),round(z*100)))
        for x,z,y in cap:
            out.extend(struct.pack("<2iH",round(x*100),round(z*100),round(y*100)))
    print("city",len(lots),Counter(a[2] for a in lots),len(out),flush=True)
    return out


if __name__=="__main__":
    Path(sys.argv[2]).write_bytes(bake(sys.argv[1]))
