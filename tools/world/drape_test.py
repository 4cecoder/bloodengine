"""Verify clearance against actual town triangles, in two distance bands."""
from pathlib import Path
import numpy as np
import shapely as sh
from street_views import WINDOWS


def check(data):
    tri=data["tri"].astype(float)
    ground=tri[data["kind"]>=8]
    road=tri[data["kind"]<8]
    samples=road.mean(axis=1)
    # Remove zero-area edge contacts before testing the interior.
    a,b,c=road.transpose(1,0,2)
    samples=samples[np.cross(b-a,c-a)[:,1]>1e-5]
    tree=sh.STRtree(sh.polygons(ground[:,:,[0,2]]))
    i,j=tree.query(sh.points(samples[:,[0,2]]),predicate="intersects")
    assert len(np.unique(i))==len(samples)
    a,b,c=ground[j].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    gap=((samples[i]-a)*normal).sum(axis=1)/normal[:,1]
    assert gap.min()>.009 and gap.max()<.125,(gap.min(),gap.max())
    near=np.linalg.norm(samples[i][:,[0,2]],axis=1)<100
    assert near.any() and not near.all()
    return len(gap),gap.min(),gap.max()


if __name__=="__main__":
    for j,(label,_,_) in enumerate(WINDOWS):
        data=np.fromfile(Path(f"out/view{j}.bin"),dtype=[("kind","B"),("tri","<f4",(3,3))])
        print(label,*check(data))
