"""Road regions and paint. All offsets are in metres."""
from collections import Counter
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.ops import substring
from sections import EARTH


def recognise(t,paired,arms):
    if t.get("junction")=="roundabout":
        return "roundabout"
    if t.get("tunnel","no")!="no":
        return "tunnel"
    if t.get("bridge","no")!="no":
        return "bridge"
    if t["highway"].endswith("_link"):
        return "ramp"
    if t.get("service"):
        return t["service"]
    if paired:
        return "divided"
    return {1:"end",2:"through",3:"three arms",4:"cross"}.get(arms,"multi-arm")


def markings(line,s):
    yellow,white=[],[]
    if s.surface in EARTH or s.kind in ("cycle","trail","lane") or s.width<4.8:
        return yellow,white
    n=s.forward+s.backward+s.centre
    for i in range(1,n):
        offset=s.width*(i/n-.5)
        opposing=not s.one and s.backward<=i<=s.backward+s.centre
        if opposing:
            for delta in (-.13,.13):
                yellow.append(line.offset_curve(offset+delta).buffer(.065,cap_style="flat"))
        else:
            stripe=line.offset_curve(offset)
            for start in np.arange(0,stripe.length,10):
                if stripe.geom_type=="LineString":
                    white.append(substring(stripe,start,start+3).buffer(.075,cap_style="flat"))
    return yellow,white


def regions(g,xy):
    # Priority order when regions meet. Sidewalks and dirt yield to paved roads.
    road,walk,dirt,trail,yellow,white,trim=[],[],[],[],[],[],[]
    bars,ruts,grass=[],[],[]
    marked=set()
    counts=Counter()
    km=Counter()
    for i,((key,t,_),ids,s) in enumerate(zip(g.rows,g.paths,g.sections)):
        line=sh.LineString(xy[ids]).simplify(.16)
        block=recognise(t,i in g.pairs,max(g.degree[ids]))
        counts[block]+=1
        label=f"{s.kind} {s.forward}+{s.backward}+{s.centre} {s.surface}"
        km[label]+=line.length/1000
        if block in ("bridge","tunnel") or line.length<.02:
            continue
        r=s.width/2
        area=line.buffer(r,quad_segs=3)
        foot=s.kind in ("cycle","trail")
        if s.surface in EARTH:
            (trail if foot else dirt).append(area)
            if not foot and r>1.1:
                for offset in (-.78,.78):
                    ruts.append(line.offset_curve(offset).buffer(.19,quad_segs=2))
                grass.append(line.buffer(.32,quad_segs=2))
            continue
        if foot:
            walk.append(area)
            continue
        road.append(area)
        for offset,side in ((s.left,-1),(s.right,1)):
            if offset:
                walk.append(line.buffer(side*(r+offset),single_sided=True,quad_segs=3))
        for at,j in enumerate(ids):
            sign=g.signs.get(g.ids[j],{}).get("highway")
            if sign in ("crossing","traffic_signals","stop") and j not in marked and r>1:
                marked.add(j)
                u=xy[ids[min(len(ids)-1,at+1)]]-xy[ids[max(0,at-1)]]
                if not s.forward:
                    u=-u
                bars.extend(crossing(xy[j],u,r,sign=="crossing",sign!="crossing"))
                trim.append(sh.Point(xy[j]).buffer(r+4,quad_segs=3))
            if g.degree[j]>2:
                trim.append(sh.Point(xy[j]).buffer(r+2,quad_segs=3))
            if g.degree[j]==1 and s.kind in ("local","hill") and line.length>25:
                road.append(sh.Point(xy[j]).buffer(r+2,quad_segs=5))
        y,w=markings(line,s)
        yellow.extend(y)
        white.extend(w)
    print(counts,flush=True)
    Path("docs/game/street-lengths.md").write_text("# Surveyed ways by section\n\nForward + backward + shared centre. Single shared lanes count in both travel directions. Includes border tails before clipping. © OpenStreetMap contributors, ODbL 1.0.\n\n| Class and surface | km |\n|---|---:|\n"+"".join(f"| {k} | {v:.3f} |\n" for k,v in sorted(km.items())))
    return [sh.STRtree(a) for a in (road,walk,dirt,trail,yellow,white,trim,bars,ruts,grass)]


def crossing(origin,heading,r,zebra,stop):
    u=np.asarray(heading,dtype=float)
    u/=max(.001,np.linalg.norm(u))
    v=np.array([-u[1],u[0]])
    def bar(start,end,x1,x2):
        return sh.Polygon([origin+u*x+v*y for x,y in ((start,x1),(start,x2),(end,x2),(end,x1))])
    parts=[]
    if zebra:
        for x in np.arange(-r+.2,r-.4,.8):
            parts.append(bar(-1.6,1.6,x,x+.4))
    if stop:
        parts.append(bar(-4,-3.6,.1,r-.1))
    return parts
