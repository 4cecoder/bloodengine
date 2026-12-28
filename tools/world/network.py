"""Street and trail survey. © OpenStreetMap contributors, ODbL 1.0."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np
import osmium
import shapely as sh
import city


def extract(source):
    rows, signs, routes = [], {}, defaultdict(list)
    dropped = Counter()
    for w in osmium.FileProcessor(source).with_locations():
        t = w.tags
        if w.is_relation():
            if t.get("route") in ("hiking","foot"):
                for m in w.members:
                    if m.type=="w":
                        routes[m.ref].append(t.get("name",str(w.id)))
        elif w.is_node():
            if t.get("highway") in ("crossing","traffic_signals","stop","give_way","mini_roundabout","bus_stop") or "crossing" in t or t.get("tourism")=="viewpoint":
                signs[w.id]=dict(t)
        elif w.is_way() and "highway" in t:
            if any(not p.location.valid() for p in w.nodes):
                dropped["missing location"]+=1
                continue
            pts=[(p.ref,round((p.lon+43.3219)*city.SCALE,3),round(-(p.lat+23.0116)*110770,3)) for p in w.nodes]
            if len(pts)<2 or not any(max(abs(x),abs(z))<5999 for _,x,z in pts):
                dropped["outside or short"]+=1
                continue
            rows.append((w.id,dict(t),pts))
    for i,t,_ in rows:
        if i in routes:
            t["route_names"]=routes[i]
    print(dropped)
    return rows,{n:signs[n] for _,_,p in rows for n,_,_ in p if n in signs}


def survey():
    rows,signs=json.loads(Path("out/survey.json").read_text())
    return rows,{int(k):v for k,v in signs.items()}


if __name__=="__main__":
    rows,signs=extract("out/rio.pbf")
    Path("out/survey.json").write_text(json.dumps([rows,signs]))
    print(len(rows),len(signs),Counter(t["highway"] for _,t,_ in rows))
    print(Counter(name for _,t,_ in rows for name in t.get("route_names",[])))


class Graph:
    def __init__(self,rows,signs,h):
        from sections import section
        self.rows=[]
        self.signs=signs
        self.nodes={}
        self.paths=[]
        self.sections=[]
        dropped=Counter()
        coords=[]
        edges=[]
        for key,t,p in rows:
            if t["highway"] in ("proposed","corridor","raceway","services") or t.get("area")=="yes":
                dropped[t["highway"] if t.get("area")!="yes" else "area"]+=1
                continue
            ids=[]
            for n,x,z in p:
                i=self.nodes.setdefault(n,len(self.nodes))
                if i==len(coords):
                    coords.append((x,z))
                ids.append(i)
            x,z=coords[ids[len(ids)//2]]
            hill=h[np.clip(round(z/4.5)+1333,0,2666),np.clip(round(x/4.5)+1333,0,2666)]>30
            self.sections.append(section(t,hill))
            self.paths.append(ids)
            edges.extend((a,b,len(self.rows)) for a,b in zip(ids,ids[1:]))
            self.rows.append((key,t,p))
        print("Excluded",dropped)
        self.ids=list(self.nodes)
        self.xy=np.asarray(coords)
        self.a,self.b,self.w=np.array(edges).T
        self.degree=np.bincount(np.r_[self.a,self.b])
        self.lines=[sh.LineString(self.xy[p]) for p in self.paths]
        self.pairs=self.medians()

    def medians(self):
        tree=sh.STRtree(self.lines)
        pairs={}
        for i,(line,s) in enumerate(zip(self.lines,self.sections)):
            if not s.one or s.kind not in ("motorway","avenue","collector") or line.length<8:
                continue
            t=self.rows[i][1]
            if t["highway"].endswith("_link"):
                continue
            mid=line.interpolate(.5,normalized=True)
            def tangent(l,d,s):
                v=np.array(l.interpolate(d+4).coords[0])-l.interpolate(max(0,d-4)).coords[0]
                return v/max(.01,np.linalg.norm(v))*(1 if s.forward else -1)
            u=tangent(line,line.length/2,s)
            options=[]
            for j in tree.query(mid,predicate="dwithin",distance=40):
                other=self.sections[j]
                tag=self.rows[j][1]
                if i==j or not other.one or any(tag.get(k)!=t.get(k) for k in ("layer","name","highway")):
                    continue
                l=self.lines[j]
                gap=mid.distance(l)-(s.width+other.width)/2
                if gap>=0 and u@tangent(l,l.project(mid),other)<-.92:
                    options.append((gap,int(j)))
            if options:
                gap,j=min(options)
                pairs[i]=(j,gap)
        return pairs


def graph():
    return Graph(*survey(),city.terrain()[0])
