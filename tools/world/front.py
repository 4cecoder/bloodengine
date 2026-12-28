"""Barra's sea front from the map:  front.py out/rio.pbf

Writes `assets/world/front.csv`: x,z of the cycle path along the beach (OpenStreetMap way 29915543, "Ciclovia Orla Barra da Tijuca", (c)
OpenStreetMap contributors, ODbL 1.0) every four metres, west to east, so that the sea is on the right; smoothed over 24 m because a path
bends and a map's corners don't. Then takes out of `city.bin` the houses our infill put where the beach is: from the land to the water come
the avenue, the cycle path, the walk, the dunes and the sand, and nothing is built between them that the map doesn't show."""
import math,struct,sys
from pathlib import Path
import numpy as np
from shapely import LineString,Point,Polygon,prepare

WORLD=Path("assets/world")
WAY,STEP=29915543,4.0


def line(source):
    import osmium
    for w in osmium.FileProcessor(source).with_locations().with_filter(osmium.filter.IdFilter([WAY])):
        if w.is_way():
            return [((n.lon+43.3219)*111320*math.cos(math.radians(23.0116)),-(n.lat+23.0116)*110770) for n in w.nodes]
    raise SystemExit("the cycle path is not in this map")


def smooth(points):
    path=LineString(points[::-1] if points[0][0]>points[-1][0] else points)
    n=round(path.length/STEP)
    p=np.array([path.interpolate(i/n,normalized=True).coords[0] for i in range(n+1)])
    out=p.copy()
    for i in range(1,n):
        k=min(3,i,n-i)
        out[i]=p[i-k:i+k+1].mean(0)
    return out


def lots(b):
    """Each lot of a city file: its bytes, whether the infill made it, and its outline."""
    i=4
    while i<len(b):
        key,_,_,n,cap=struct.unpack_from("<IBBBH",b,i)
        end=i+9+8*n+10*cap
        yield b[i:end],key>>31==1,[(x/100,z/100) for x,z in struct.iter_unpack("<2i",b[i+9:i+9+8*n])]
        i=end


def clear(b,p):
    path=LineString(p)
    # A strip on one side only: from the avenue's middle, 8 m inland, to the water.
    beach=path.buffer(190,single_sided=True).union(path.buffer(-8,single_sided=True))
    way=path.buffer(9.5,single_sided=True).union(path.buffer(-2,single_sided=True))
    assert beach.contains(Point(300,280))    # the sand south of the hotels, not the town behind them
    prepare(beach);prepare(way)
    out,gone=bytearray(b[:4]),[0,0]
    for raw,made,ring in lots(b):
        poly=Polygon(ring)
        if made and beach.intersects(poly) or way.intersects(poly):
            gone[made]+=1
            continue
        out+=raw
    return bytes(out),gone


def shape(p):
    """The beach's own fall, for the land's 4.5 m grid: level to the wall, a bank about two metres down in eight, then sand sloping evenly to
    where the survey has the water. The survey (30 m cells) had the road's level run on for twenty metres and more. As `streets.grade`:
    'FRG1', then a cell and its height, in cell order."""
    side,step=2667,4.5
    land=np.frombuffer((WORLD/"land.bin").read_bytes(),"<u2",side*side,12).reshape(side,side).astype("f4")*.02-60
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
    sea=np.stack([-d[:,1],d[:,0]],1)
    lo,hi=p.min(0)-200,p.max(0)+200
    i=np.arange(max(0,int(lo[0]/step+1333)),min(side,int(hi[0]/step+1334)));j=np.arange(max(0,int(lo[1]/step+1333)),min(side,int(hi[1]/step+1334)))
    out={}
    from scipy.spatial import cKDTree
    tree=cKDTree(p);X,Z=np.meshgrid((i-1333)*step,(j-1333)*step);q=np.stack([X.ravel(),Z.ravel()],1)
    away,near=tree.query(q,distance_upper_bound=170)
    look=lambda a:land[np.clip(np.round(a[...,1]/step+1333).astype(int),0,side-1),np.clip(np.round(a[...,0]/step+1333).astype(int),0,side-1)]
    # Where the water starts on each line out to sea.
    reach=np.arange(12,170,1.5);out_=look(p[:,None]+sea[:,None]*reach[None,:,None])
    wet=np.where((out_<.05).any(1),reach[(out_<.05).argmax(1)],np.nan)
    wet=np.array([np.nanmedian(wet[max(0,k-12):k+13]) if np.isfinite(wet[max(0,k-12):k+13]).any() else np.nan for k in range(len(p))])
    for n in np.nonzero(np.isfinite(away))[0]:
        k=near[n];o=float((q[n]-p[k])@sea[k])
        if o<9.2 or not np.isfinite(wet[k]) or wet[k]<34 or o>=wet[k] or 0<k<len(p)-1 and abs((q[n]-p[k])@d[k])>4: continue
        if k in (0,len(p)-1): continue
        a=j[n//len(i)];b=i[n%len(i)];old=float(land[a,b]);top=float(look(p[k]))
        foot=min(top,1.75);t=min(1,(o-9.2)/8);bank=top+(foot-top)*t*t*(3-2*t)
        new=bank if o<17.2 else foot*(1-(o-17.2)/(wet[k]-17.2))
        # Never up, and let go of the shape over the last 40 m at either end.
        s=min(1,min(k,len(p)-1-k)/10);new=old+(min(new,old)-old)*s
        if old-new>.03: out[int(a)*side+int(b)]=round((new+60)/.02)
    fall=[land.flat[c]-(v*.02-60) for c,v in out.items()]
    print(len(out),"cells of beach shaped, most",round(max(fall),1),"m down; water",round(float(np.nanmin(wet))),"to",round(float(np.nanmax(wet))),"m out")
    return b"FRG1"+b"".join(struct.pack("<IH",c,out[c]) for c in sorted(out))


if __name__=="__main__":
    p=smooth(line(sys.argv[1]))
    (WORLD/"front.csv").write_text("".join(f"{x:.2f},{z:.2f}\n" for x,z in p))
    (WORLD/"front.grade").write_bytes(shape(p))
    b,gone=clear((WORLD/"city.bin").read_bytes(),p)
    (WORLD/"city.bin").write_bytes(b)
    turn=np.unwrap(np.arctan2(*np.diff(p,axis=0).T[::-1]))
    print(len(p),"points,",gone[1],"invented and",gone[0],"mapped lots taken off the beach; sharpest bend in 40 m",round(math.degrees(np.abs(turn[10:]-turn[:-10]).max()),1),"degrees")
