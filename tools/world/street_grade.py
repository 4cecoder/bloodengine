"""Sparse BAR2 lattice edits for city streets. Keep site margins and waterways intact."""
from pathlib import Path
import numpy as np
import shapely as sh
from network import city


def grade(g,xy,y):
    h,wet,_=city.terrain()
    eligible=np.array([s.kind not in ("trail","cycle") and not ("bridge" in t or "tunnel" in t)
                       for s,(_,t,_) in zip(g.sections,g.rows)])[g.w]
    a,b,w=g.a[eligible],g.b[eligible],g.w[eligible]
    u,v=xy[a],xy[b]
    radii=np.array([s.width/2 for s in g.sections])[w]
    # Generate only cells touched by a segment's expanded bounds.
    start=np.maximum(0,np.floor((np.minimum(u,v)-radii[:,None]-6)/4.5+1333).astype(int))
    end=np.minimum(2666,np.ceil((np.maximum(u,v)+radii[:,None]+6)/4.5+1333).astype(int))
    nx,nz=np.maximum(0,end-start+1).T
    counts=nx*nz
    i=np.repeat(np.arange(len(w)),counts)
    k=np.arange(len(i))-np.repeat(np.cumsum(counts)-counts,counts)
    x,z=(start[i]+np.stack([k%nx[i],k//nx[i]],axis=1)).T
    p=(np.stack([x,z],axis=1)-1333)*4.5
    delta=v[i]-u[i]
    f=np.clip(((p-u[i])*delta).sum(axis=1)/np.maximum(.0001,(delta**2).sum(axis=1)),0,1)
    d=np.linalg.norm(p-u[i]-delta*f[:,None],axis=1)
    goal=y[a[i]]+f*(y[b[i]]-y[a[i]])-.02*np.minimum(radii[i],d)
    weight=np.clip((radii[i]+6-d)/5,0,1)
    # Feather the bank and leave major retaining work to engineered sites.
    reserve=city.sites().buffer(10)
    sh.prepare(reserve)
    keep=(weight>0)&~wet[z,x]&(abs(goal-h[z,x])<3)
    keep[keep]&=~sh.contains_xy(reserve,*p[keep].T)
    key=z*2667+x
    order=np.lexsort((i,d,-weight,key))
    order=order[keep[order]]
    best=order[np.r_[True,np.diff(key[order])!=0]]
    old=h[z[best],x[best]]
    height=old+np.clip(goal[best]-old,-.8,.8)*weight[best]
    value=np.rint(height*50+3000)
    changed=value!=np.rint(old*50+3000)
    out=np.empty(changed.sum(),dtype=[("cell","<u4"),("value","<u2")])
    out["cell"]=key[best][changed]
    out["value"]=value[changed]
    assert np.all(np.diff(out["cell"].astype(int))>0)
    assert np.max(abs(value-np.rint(old*50+3000)))<=40
    print(len(out),"graded knots")
    return b"STG1"+out.tobytes()


if __name__=="__main__":
    from network import graph
    data=np.load("out/alignment.npz")
    Path("assets/world/streets.grade").write_bytes(grade(graph(),data["xy"],data["y"]))
