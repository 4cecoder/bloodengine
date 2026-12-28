"""What stands along Barra's beach, from the map:  stalls.py out/rio.pbf

Writes `assets/world/stalls.csv`: kind, metres along the line of `front.csv` (four a row), metres towards the sea, how far it is turned from
the shore in degrees, and a number. Kinds: kiosk, posto (a lifeguard station, with its number), court (beach volleyball, turned the way its
long side lies), rack (bicycles), hire (a stand of bicycles for hire), play (a playground). The places are OpenStreetMap's, (c)
OpenStreetMap contributors, ODbL 1.0; what the things look like and what they are called is ours."""
import bisect,math,re,sys
from pathlib import Path
from shapely import LineString,Point,Polygon,prepare

WORLD=Path("assets/world")
ORDER=("posto","kiosk","court","play","hire","rack")
# How much of the shore each needs to itself, half of it, and how far off the line it may stand.
ROOM={"kiosk":7.0,"posto":7.0,"court":9.5,"play":7.0,"hire":7.0,"rack":2.5}
OUT={"kiosk":(-2,16),"posto":(4,24),"court":(14,60),"play":(6,60),"hire":(-12,12),"rack":(-2,16)}


def kind(t):
    if re.match(r"Posto \d+$",t.get("name","")) or t.get("emergency")=="lifeguard": return "posto"
    if t.get("amenity") in ("fast_food","bar","restaurant","cafe"): return "kiosk"
    if t.get("leisure")=="pitch" and "volley" in t.get("sport",""): return "court"
    return {"bicycle_parking":"rack","bicycle_rental":"hire"}.get(t.get("amenity")) or ("play" if t.get("leisure")=="playground" else None)


def found(source):
    import osmium
    for o in osmium.FileProcessor(source).with_locations().with_filter(osmium.filter.KeyFilter("amenity","leisure","emergency")):
        if o.is_relation(): continue
        t=dict(o.tags); k=kind(t)
        if not k: continue
        pts=[(o.location.lon,o.location.lat)] if o.is_node() else [(n.lon,n.lat) for n in o.nodes if n.location.valid()]
        yield k,t.get("name",""),[((x+43.3219)*111320*math.cos(math.radians(23.0116)),-(y+23.0116)*110770) for x,y in pts]


def place(things,line):
    path=LineString(line); near=path.buffer(70); prepare(near); rows=[]
    for k,name,pts in things:
        c=Polygon(pts).centroid if len(pts)>3 else Point(pts[0])
        if not near.contains(c): continue
        s=path.project(c)
        if s<12 or s>path.length-12: continue
        a,b=path.interpolate(s-1),path.interpolate(s+1); u=(b.x-a.x)/2,(b.y-a.y)/2; q=path.interpolate(s)
        o=(c.y-q.y)*u[0]-(c.x-q.x)*u[1]
        if not OUT[k][0]<=o<=OUT[k][1]: continue
        turn=0
        if k=="court" and len(pts)>3:
            i=max(range(len(pts)-1),key=lambda i:math.dist(pts[i],pts[i+1])); d=pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]
            turn=90 if abs(d[0]*u[0]+d[1]*u[1])<abs(d[1]*u[0]-d[0]*u[1]) else 0
        rows.append((k,s,o,turn,int(re.sub(r"\D","",name) or 0) if k=="posto" else 0))
    # The same thing is often in the map twice, as a point and as an outline: the first of each kind keeps its place. A post with a number
    # goes before one without.
    rows.sort(key=lambda r:(ORDER.index(r[0]),-min(r[4],1),r[1])); kept=[]
    for r in rows:
        beach=r[0] in ("court","play")
        if r[0]=="posto" and any(q[0]=="posto" and abs(q[1]-r[1])<300 for q in kept): continue
        if any((q[0] in ("court","play"))==beach and abs(q[1]-r[1])<ROOM[q[0]]+ROOM[r[0]] and (not beach or abs(q[2]-r[2])<20) for q in kept): continue
        kept.append(r)
    kept.sort(key=lambda r:r[1])
    # The game counts four metres from each point of the line to the next, whatever a bend makes of it.
    along=[0.0]
    for a,b in zip(line,line[1:]): along.append(along[-1]+math.dist(a,b))
    def counted(s):
        i=min(bisect.bisect_right(along,s)-1,len(line)-2); return 4*(i+(s-along[i])/(along[i+1]-along[i]))
    n=0; out=[]
    for k,s,o,turn,number in kept:
        if k=="kiosk": number=n; n+=1
        out.append(f"{k},{counted(s):.1f},{o:.1f},{turn},{number}")
    return out


if __name__=="__main__":
    line=[tuple(map(float,l.split(","))) for l in (WORLD/"front.csv").read_text().split()]
    out=place(found(sys.argv[1]),line)
    (WORLD/"stalls.csv").write_text("\n".join(out)+"\n")
    from collections import Counter
    print(Counter(l.split(",")[0] for l in out))
