"""Barra's sea front from the map:  front.py out/rio.pbf   (or no argument, to shape the sand again)

Writes `assets/world/front.csv`: x,z of the cycle path along the beach (OpenStreetMap way 29915543, "Ciclovia Orla Barra da Tijuca", (c)
OpenStreetMap contributors, ODbL 1.0) every four metres, west to east, so that the sea is on the right; smoothed over 24 m because a path
bends and a map's corners don't. Then takes out of `city.bin` the houses our infill put where the beach is: from the land to the water come
the avenue, the cycle path, the walk, the dunes and the sand, and nothing is built between them that the map doesn't show."""
import math,struct,sys
from pathlib import Path
import numpy as np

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
    from shapely import LineString,Point,Polygon,prepare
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


# Sand height under the wall, the berm's gentle fall to 15 m off the path, and the slope from there to meet the old line down to the water.
UNDER_WALL,BERM,BERM_TO,SLOPE=.2,.04,15.0,.075


def lumps(x,z,period):
    """Value noise in -1..1 on a grid of `period` metres: the dunes' hummocks. Baked into the grade, so the same everywhere."""
    def corner(i,j):
        n=(i*374761393+j*668265263)&0xffffffff
        n=((n^(n>>13))*1274126177)&0xffffffff
        return ((n^(n>>16))&0xffff)/32767.5-1
    u,v=x/period,z/period;i,j=math.floor(u),math.floor(v);a,b=u-i,v-j
    a,b=a*a*(3-2*a),b*b*(3-2*b)
    return (corner(i,j)*(1-a)+corner(i+1,j)*a)*(1-b)+(corner(i,j+1)*(1-a)+corner(i+1,j+1)*a)*b


def sand(o,top,wet,x,z):
    """How high the beach is `o` metres off the path, where the walk is `top` high and the water `wet` metres out."""
    foot=min(top,1.75)
    t=min(1,(o-9.2)/8);bank=top+(foot-top)*t*t*(3-2*t)
    low=bank if o<17.2 else foot*(1-(o-17.2)/(wet-17.2))
    berm=top-UNDER_WALL-BERM*(min(o,BERM_TO)-9.2)
    # A narrow beach slopes more steeply, evenly all the way down.
    fall=max(SLOPE,(top-UNDER_WALL-BERM*(BERM_TO-9.2)-.2)/(wet-4-BERM_TO))
    high=berm-fall*max(0,o-BERM_TO)
    # The higher of the two, rounded where they cross; let go of near the water so that the swash stays where it was.
    k=.3;h=max(k-abs(high-low),0)/k
    lift=max(high,low)+h*h*k*.25-low
    near=max(0,min(1,(wet-4-o)/10))
    hummocks=.2*lumps(x,z,11.0)*max(0,min(1,(o-16)/6))*near
    return min(low+lift*near+hummocks,top-.12)


def shape(p):
    """The beach's own fall, for the land's 4.5 m grid: the sand lies just under the wall and falls in one gentle slope, with low hummocks,
    to where the survey has the water. The survey (30 m cells) had the road's level run on for twenty metres and more. As `streets.grade`:
    'FRG1', then a cell and its height, in cell order."""
    side,step=2667,4.5
    land=np.frombuffer((WORLD/"land.bin").read_bytes(),"<u2",side*side,12).reshape(side,side).astype("f4")*.02-60
    d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1)[:,None]
    sea=np.stack([-d[:,1],d[:,0]],1)
    lo,hi=p.min(0)-200,p.max(0)+200
    i=np.arange(max(0,int(lo[0]/step+1333)),min(side,int(hi[0]/step+1334)));j=np.arange(max(0,int(lo[1]/step+1333)),min(side,int(hi[1]/step+1334)))
    out={}
    X,Z=np.meshgrid((i-1333)*step,(j-1333)*step);q=np.stack([X.ravel(),Z.ravel()],1)
    away=np.empty(len(q));near=np.empty(len(q),int)
    for a in range(0,len(q),4000):
        far=((q[a:a+4000,None]-p[None])**2).sum(2)
        near[a:a+4000]=far.argmin(1);away[a:a+4000]=np.sqrt(far.min(1))
    look=lambda a:land[np.clip(np.round(a[...,1]/step+1333).astype(int),0,side-1),np.clip(np.round(a[...,0]/step+1333).astype(int),0,side-1)]
    # Where the water starts on each line out to sea.
    reach=np.arange(12,170,1.5);out_=look(p[:,None]+sea[:,None]*reach[None,:,None])
    wet=np.where((out_<.05).any(1),reach[(out_<.05).argmax(1)],np.nan)
    wet=np.array([np.nanmedian(wet[max(0,k-12):k+13]) if np.isfinite(wet[max(0,k-12):k+13]).any() else np.nan for k in range(len(p))])
    # The walk's level, as the game finds it: the highest ground under it.
    walk=np.max([look(p+sea*o) for o in (-1.0,2.5,5.0)],axis=0)
    for n in np.nonzero(away<170)[0]:
        k=near[n];o=float((q[n]-p[k])@sea[k])
        if o<7 or not np.isfinite(wet[k]) or wet[k]<34 or o>=wet[k] or 0<k<len(p)-1 and abs((q[n]-p[k])@d[k])>4: continue
        if k in (0,len(p)-1): continue
        a=j[n//len(i)];b=i[n%len(i)];old=float(land[a,b]);top=float(walk[k])
        new=max(old,min(top,top-UNDER_WALL)) if o<9.2 else sand(o,top,float(wet[k]),float(q[n,0]),float(q[n,1]))
        # Let go of the shape over the last 40 m at either end.
        s=min(1,min(k,len(p)-1-k)/10);new=old+(new-old)*s
        if abs(old-new)>.03: out[int(a)*side+int(b)]=round((new+60)/.02)
    fall=[land.flat[c]-(v*.02-60) for c,v in out.items()]
    print(len(out),"cells of beach shaped, most",round(float(max(fall)),1),"m down,",round(float(-min(fall)),1),"m up; water",round(float(np.nanmin(wet))),"to",round(float(np.nanmax(wet))),"m out")
    return b"FRG1"+b"".join(struct.pack("<IH",c,out[c]) for c in sorted(out))


if __name__=="__main__":
    # With no map given, only the sand is shaped again, along the line already written.
    if len(sys.argv)<2:
        (WORLD/"front.grade").write_bytes(shape(np.loadtxt(WORLD/"front.csv",delimiter=",")))
        raise SystemExit
    p=smooth(line(sys.argv[1]))
    (WORLD/"front.csv").write_text("".join(f"{x:.2f},{z:.2f}\n" for x,z in p))
    (WORLD/"front.grade").write_bytes(shape(p))
    b,gone=clear((WORLD/"city.bin").read_bytes(),p)
    (WORLD/"city.bin").write_bytes(b)
    turn=np.unwrap(np.arctan2(*np.diff(p,axis=0).T[::-1]))
    print(len(p),"points,",gone[1],"invented and",gone[0],"mapped lots taken off the beach; sharpest bend in 40 m",round(math.degrees(np.abs(turn[10:]-turn[:-10]).max()),1),"degrees")
