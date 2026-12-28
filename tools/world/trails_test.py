from trails import least_effort,shortcuts,graph,city,np


def check():
    h=np.zeros((11,11))
    h[5,:8]=10
    path=least_effort(h,np.zeros_like(h,bool),(5,1),(5,9))
    assert path[0]==(5,1) and path[-1]==(5,9)
    assert (8,5) in path
    assert all(h[z,x]==0 for x,z in path)
    g=graph()
    links=shortcuts(g)
    assert len(links)>=2
    for key,t,p in links:
        assert key<0 and t["invented"] and p[0][0] in g.nodes and p[-1][0] in g.nodes


if __name__=="__main__":
    check()
