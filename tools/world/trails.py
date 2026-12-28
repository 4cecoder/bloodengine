"""Least-effort informal paths. Negative IDs belong only to the game."""
from heapq import heappop,heappush
from math import hypot
from scipy.spatial import cKDTree
from network import graph,city,np,sh
from city_test import records


def least_effort(h,blocked,start,end):
    queue=[(0,start)]
    cost={start:0}
    back={}
    while queue:
        total,p=heappop(queue)
        if total!=cost[p]:
            continue
        if p==end:
            path=[end]
            while path[-1]!=start:
                path.append(back[path[-1]])
            return path[::-1]
        x,z=p
        for i in range(x-1,x+2):
            for j in range(z-1,z+2):
                if not (0<=i<h.shape[1] and 0<=j<h.shape[0]) or blocked[j,i] or (x,z)==(i,j):
                    continue
                distance=4.5*hypot(i-x,j-z)
                slope=abs(h[j,i]-h[z,x])/distance
                if slope>.45:
                    continue
                effort=total+distance*(1+12*slope*slope)
                if effort<cost.get((i,j),float("inf")):
                    cost[i,j]=effort
                    back[i,j]=p
                    heappush(queue,(effort,(i,j)))
    return []


def shortcuts(g):
    h,wet,_=city.terrain()
    blocks=sh.STRtree([sh.Polygon(p) for _,_,_,p,_ in records()]+[city.sites()])
    ids=sorted({j for (_,t,_),p in zip(g.rows,g.paths) if t["highway"] in ("track","path","footway","steps")
                and t.get("access") not in ("private","no") for j in p if max(abs(g.xy[j]))<5800})
    tree=cKDTree(g.xy[ids])
    links=[]
    used=[]
    roads=sh.STRtree(g.lines)
    for a in ids:
        if g.degree[a]!=1 or any(np.linalg.norm(g.xy[a]-u)<300 for u in used):
            continue
        x,z=np.rint(g.xy[a]/4.5).astype(int)+1333
        if h[z,x]<35:
            continue
        for i in sorted(tree.query_ball_point(g.xy[a],95)):
            b=ids[i]
            if np.linalg.norm(g.xy[a]-g.xy[b])<25:
                continue
            u,v=np.rint(g.xy[b]/4.5).astype(int)+1333
            path=least_effort(h[z-30:z+31,x-30:x+31],wet[z-30:z+31,x-30:x+31],(30,30),(int(30+u-x),int(30+v-z)))
            if not path:
                continue
            pts=[tuple(g.xy[a])]+[((x+i-1363)*4.5,(z+j-1363)*4.5) for i,j in path[1:-1]]+[tuple(g.xy[b])]
            line=sh.LineString(pts)
            if blocks.query(line.buffer(3),predicate="intersects").size or roads.query(line,predicate="crosses").size:
                continue
            if roads.query(line.interpolate(.5,normalized=True),predicate="dwithin",distance=10).size:
                continue
            key=-1-len(links)
            p=[(key*1000-j,float(cx),float(cz)) for j,(cx,cz) in enumerate(pts)]
            p[0]=(g.ids[a],*pts[0])
            p[-1]=(g.ids[b],*pts[-1])
            links.append((key,dict(highway="path",surface="ground",width=".55",invented=True),p))
            used.append(g.xy[a])
            break
        if len(links)==3:
            break
    return links
