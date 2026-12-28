"""Sparse vertical alignment and district refinement, metres."""
from concurrent.futures import ThreadPoolExecutor
import time
from pathlib import Path
from hashlib import sha256
import numpy as np
from scipy import sparse
from scipy.ndimage import map_coordinates
from sections import RULES
from network import graph,city,sh


def plan(g):
    # Freeze junctions and each way end. Even a single short route
    # through a bend keeps both incident lengths within one percent.
    xy=g.xy.copy()
    for p,s in zip(g.paths,g.sections):
        if len(p)<3 or s.kind=="trail":
            continue
        a,b,c=g.xy[p[:-2]],g.xy[p[1:-1]],g.xy[p[2:]]
        l=np.linalg.norm(a-b,axis=1)
        r=np.linalg.norm(c-b,axis=1)
        d=((a-b)*r[:,None]+(c-b)*l[:,None])/np.maximum(.01,l+r)[:,None]
        budget=np.minimum(1.49,.0049*np.minimum(l,r))
        d*=np.minimum(.45,budget/np.maximum(.001,np.linalg.norm(d,axis=1)))[:,None]
        xy[p[1:-1]]+=d*(g.degree[p[1:-1]]==2)[:,None]
    return xy


def envelope(edges,target):
    # Distance from a virtual source with one edge per survey observation.
    n=len(target)
    start=target.min()-1
    aug=sparse.vstack((edges,sparse.csr_matrix(target-start)),format="csr")
    aug.resize((n+1,n+1))
    return sparse.csgraph.dijkstra(aug,indices=n)[:n]+start


def refine(job):
    key,free,a,b,limit,y,target=job
    start=time.perf_counter()
    y=y.copy()
    # Block Jacobi. Half a feasible one-vertex move at either end
    # keeps every edge feasible even if its ends move apart.
    for _ in range(12):
        low=np.full(len(y),-np.inf)
        high=-low
        np.maximum.at(low,a,y[b]-limit)
        np.minimum.at(high,a,y[b]+limit)
        mean=np.bincount(a,y[b],minlength=len(y))/np.maximum(1,np.bincount(a,minlength=len(y)))
        step=np.clip(.6*target+.4*mean,low,high)
        y[free]+=.5*(step[free]-y[free])
    return key,y[free],time.perf_counter()-start,float(np.max(abs(y[a]-y[b])-limit))


def crossings(g,xy):
    lines=sh.linestrings(xy[np.column_stack((g.a,g.b))])
    i,j=sh.STRtree(lines).query(lines,predicate="crosses")
    tags=[t for _,t,_ in g.rows]
    def layer(e):
        t=tags[g.w[e]]
        try:
            return int(t.get("layer",int("bridge" in t)-int("tunnel" in t)))
        except ValueError:
            return 0
    pairs=[]
    unresolved=[]
    for u,v in zip(i,j):
        if u>=v:
            continue
        if layer(u)==layer(v):
            unresolved.append((u,v))
        else:
            pairs.append((u,v) if layer(u)>layer(v) else (v,u))
    print("separated",len(pairs),"unmarked crossings",len(unresolved))
    np.savetxt("out/unmarked.csv",unresolved,fmt="%d",delimiter=",")
    return np.array(pairs,dtype=int).reshape(-1,2).T


def clearance(g,xy,y,adj,limit):
    # Conservative at long spans. Both ends of the upper chord must
    # clear both ends below. Report physically inconsistent constraints.
    top,bottom=crossings(g,xy)
    upper=np.stack((g.a[top],g.b[top]))
    lower=np.stack((g.a[bottom],g.b[bottom]))
    ceiling=y+14
    for _ in range(5):
        demand=y[lower].max(axis=0)+5.5
        if np.all(y[upper]>=demand-1e-7):
            break
        for ids in upper:
            np.maximum.at(y,ids,demand)
        assert np.isfinite(y).all()
        y=np.minimum(ceiling,-envelope(adj,-y))
    gap=y[upper].min(axis=0)-y[lower].max(axis=0)
    print("clearance misses",sum(gap<5.49999))
    np.savetxt("out/crossings.csv",np.column_stack((top,bottom,gap)),fmt=["%d","%d","%.3f"],delimiter=",")
    return y,np.r_[upper.ravel(),lower.ravel()]


def cached(job):
    # The fixed halo is part of the key. A moved border invalidates both
    # neighbours even when only one district changed its interior.
    start=time.perf_counter()
    digest=sha256(Path(__file__).read_bytes())
    for array in job[1:]:
        digest.update(str(array.shape).encode())
        digest.update(array.tobytes())
    path=Path("out/districts")/f"{job[0]}.npz"
    key=digest.hexdigest()
    if path.exists():
        with np.load(path) as old:
            if str(old["key"])==key:
                return job[0],old["values"],time.perf_counter()-start,float(old["error"])
    district,values,_,error=refine(job)
    path.parent.mkdir(exist_ok=True)
    np.savez(path,key=key,values=values,error=error)
    return district,values,time.perf_counter()-start,error


def solve(g,inspect=None):
    start=time.perf_counter()
    xy=plan(g)
    a,b,w=g.a,g.b,g.w
    n=len(xy)
    h=city.terrain()[0]
    terrain=map_coordinates(h,(xy[:,::-1]/4.5+1333).T,order=1,mode="nearest")
    target=terrain.copy()
    rank=[]
    for (_,t,_),p,s in zip(g.rows,g.paths,g.sections):
        bridge=t.get("bridge","no")!="no"
        tunnel=t.get("tunnel","no")!="no"
        rank.append(0 if bridge or tunnel or s.kind in ("avenue","motorway") else
                    1 if s.kind=="collector" else 3 if s.kind in ("lane","cycle","trail") else 2)
        if bridge or tunnel:
            u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy[p],axis=0),axis=1))]
            target[p]=np.interp(u,[0,u[-1]],terrain[[p[0],p[-1]]])
            if bridge:
                target[p]=np.maximum(target[p],6.4)
    ranks=np.array(rank)[w]
    length=np.linalg.norm(xy[a]-xy[b],axis=1)
    grade=np.array([RULES[s.kind]["grade"] for s in g.sections])[w]
    junction=(g.degree[a]>2)|(g.degree[b]>2)
    limit=np.maximum(.00001,length*grade*np.where(junction & (length<8),.45,1))
    # Minimise squared earthwork and squared graph Laplacian, with
    # the highest priority links frozen before solving local streets.
    y=target.copy()
    fixed=np.zeros(n,bool)
    for k in range(4):
        mask=ranks==k
        adj=sparse.coo_matrix((1/np.maximum(1,length[mask]),(a[mask],b[mask])),shape=(n,n)).tocsr()
        lap=sparse.csgraph.laplacian(adj+adj.T)
        free=(lap.diagonal()>0)&~fixed
        A=(sparse.eye(n)+[100,50,25,1][k]*(lap.T@lap)).tocsr()
        y[free]=sparse.linalg.spsolve(A[free][:,free],target[free]-A[free][:,fixed]@y[fixed])
        fixed|=free
    # Collapse duplicate edges by minimum cost, not by summing lengths.
    costs={}
    for i,j,d in zip(a,b,limit):
        costs[i,j]=costs[j,i]=min(costs.get((i,j),np.inf),d)
    r,c=zip(*costs)
    adj=sparse.csr_matrix((list(costs.values()),(r,c)),shape=(n,n))
    # A mountain sample can be a roof or cliff above a coastal road.
    # Limit its influence on the whole connected lowland.
    low=envelope(adj,y)
    y=np.minimum(low+4,(low-envelope(adj,-y))*.5)
    y,spans=clearance(g,xy,y,adj,limit)
    district=np.floor(xy/768).astype(int)
    keys=district[:,0]*1000+district[:,1]
    frozen=np.zeros(n,bool)
    border=(keys[a]!=keys[b])|(ranks==0)
    frozen[spans]=True
    frozen[a[border]]=frozen[b[border]]=True
    jobs=[]
    for k in np.unique(keys):
        free=(keys==k)&~frozen
        if not free.any():
            continue
        mask=free[a]|free[b]
        ids,local=np.unique(np.r_[a[mask],b[mask]],return_inverse=True)
        u,v=np.split(local,2)
        jobs.append((k,free[ids],local,np.r_[v,u],np.tile(limit[mask],2),y[ids],target[ids]))
        if inspect is not None:
            inspect.append((k,ids,jobs[-1]))
    with ThreadPoolExecutor(4) as pool:
        for key,values,seconds,residual in pool.map(cached,jobs):
            y[(keys==key)&~frozen]=values
            print("district",key,round(seconds*1000,2),"ms excess",max(0,residual))
    print("solve",time.perf_counter()-start,"seconds, max earthwork",abs(y-terrain).max())
    return xy,y,limit


if __name__=="__main__":
    from network_test import alignment_test
    from street_views import sheet
    g=graph()
    xy,y,limit=solve(g)
    alignment_test(g,xy,y,limit)
    np.savez("out/alignment.npz",xy=xy,y=y)
    rows=[(key,t,[(g.ids[i],*xy[i]) for i in p]) for (key,t,_),p in zip(g.rows,g.paths)]
    sheet(rows,"profiles",["#9f3548" if np.ptp(y[p])>5 else "white" for p in g.paths])
