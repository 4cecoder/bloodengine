from network import *

def survey_test(rows, signs):
    assert len(rows)>5000 and len(signs)>100
    assert any(t.get("route_names") for _,t,_ in rows)
    assert any(t.get("tunnel") for _,t,_ in rows)
    assert all(len(p)>=2 for _,_,p in rows)

if __name__=="__main__":
    survey_test(*survey())

def sections_test():
    from sections import section
    for n in range(1,6):
        s=section(dict(highway="motorway",lanes=str(n)))
        assert s.forward==n and not s.backward
    s=section({"highway":"primary","lanes:forward":"3","lanes:backward":"1","sidewalk":"left"})
    assert (s.forward,s.backward)==(3,1) and s.left>0 and not s.right
    assert section(dict(highway="path",width="5")).width==1.5
    assert section(dict(highway="track")).left==0
    assert section(dict(highway="service",oneway="-1")).backward==1
    assert section(dict(highway="residential",lanes="3")).centre==1


if __name__=="__main__":
    sections_test()

def graph_test(g):
    import math
    for (_,t,p),ids,s in zip(g.rows,g.paths,g.sections):
        assert [g.ids[i] for i in ids]==[n for n,x,z in p]
        a=sum(math.dist(u[1:],v[1:]) for u,v in zip(p,p[1:]))
        b=np.linalg.norm(np.diff(g.xy[ids],axis=0),axis=1).sum()
        assert abs(a-b)<=.01*a+1e-6
    assert len(g.pairs)>10
    assert len(g.nodes)>20000


def alignment_test(g,xy,y,limits):
    assert np.linalg.norm(xy-g.xy,axis=1).max()<=1.5
    assert np.max(np.abs(y[g.a]-y[g.b])-limits)<1e-6
    assert np.isfinite(y).all()


if __name__=="__main__":
    from alignment import solve
    g=graph()
    graph_test(g)
    jobs=[]
    xy,y,limits=solve(g,jobs)
    from alignment import refine
    key,ids,job=max(jobs,key=lambda item:len(item[1]))
    _,alone,_,_=refine(job)
    assert np.array_equal(alone,y[ids[job[1]]])
    assert np.array_equal(job[5][~job[1]],y[ids[~job[1]]])
    alignment_test(g,xy,y,limits)
    top,bottom,gap=np.loadtxt("out/crossings.csv",delimiter=",").T
    assert len(gap)>200 and gap.min()>=5.5
    length=lambda p:np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    for p in g.paths:
        assert abs(length(xy[p])-length(g.xy[p]))<=.01*length(g.xy[p])+1e-6
