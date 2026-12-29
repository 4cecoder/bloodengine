"""Perspective CPU check of the terrain and paving captured with town --script."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
import shapely as sh
from street_views import WINDOWS
from streets import approach
from network import graph

CAM=Path("out/drivers.json")
COLORS=np.array([[69,71,76],[170,163,150],[138,99,74],[127,95,65],[251,196,57],[236,236,228],
                 [87,64,41],[105,126,64],[135,133,132],[52,89,48],[210,195,149],[110,142,84],
                 [110,142,84],[66,97,121],[120,100,75],[56,114,155]])


def prepare():
    g=graph()
    cameras=[]
    with Path("out/drivers.txt").open("w") as f:
        for j,(name,x,z) in enumerate(WINDOWS):
            focus=sh.Point(x+155 if name=="Windsor Tower" else x,z)
            _,i=min((focus.distance(l),i) for i,(l,s) in enumerate(zip(g.lines,g.sections))
                    if s.width>=5 and l.length>=45 and "bridge" not in g.rows[i][1])
            l=g.lines[i] if j!=10 else approach()
            d=np.clip(l.project(focus),8,l.length-20)
            p=np.array(l.interpolate(d).coords[0])
            u=np.array(l.interpolate(d+10).coords[0])-p
            u/=np.linalg.norm(u)
            if not g.sections[i].forward:
                u=-u
            p+=np.array([-u[1],u[0]])*1.4
            print("atworld",*p,1.35,file=f)
            print("streetmesh",f"out/view{j}.bin",file=f)
            cameras.append(u.tolist())
    CAM.write_text(json.dumps(cameras))


def render(j,dx,dz):
    data=np.fromfile(f"out/view{j}.bin",dtype=[("kind","B"),("tri","<f4",(3,3))])
    tri=data["tri"].astype(float)
    x,y,z=tri.transpose(2,0,1)
    # Eye looks down by 0.14 radians.
    u,v=x*dz-z*dx,x*dx+z*dz
    a,b=np.cos(.14),np.sin(.14)
    h,w=270,480
    depth=a*v-b*y
    px=240+265*u/np.maximum(.1,depth)
    py=135-265*(a*y+b*v)/np.maximum(.1,depth)
    use=(depth.max(1)>.1)&(depth.min(1)<300)&(px.max(1)>0)&(py.max(1)>0)&(px.min(1)<w)&(py.min(1)<h)
    frame=np.full((h,w,3),[170,202,224],dtype="B")
    nearest=np.full((h,w),np.inf)
    for i in np.flatnonzero(use):
        # View rays intersect the triangle plane. Barycentrics in
        # camera space also handle a corner behind the near plane.
        mat=np.array([u[i],-(a*y[i]+b*v[i]),depth[i]])
        if abs(np.linalg.det(mat))<1e-10:
            continue
        left,right=max(0,int(px[i].min())),min(w,int(px[i].max())+1)
        top,bottom=max(0,int(py[i].min())),min(h,int(py[i].max())+1)
        if min(depth[i])<=.1:
            left,right,top,bottom=0,w,0,h
        ry,rx=np.ogrid[top:bottom,left:right]
        m=np.linalg.inv(mat)
        A,B,C=[r[0]*((rx-239.5)/265)+r[1]*((ry-134.5)/265)+r[2] for r in m]
        d=1/np.maximum(1e-8,A+B+C)
        old=nearest[top:bottom,left:right]
        hit=(A>=0)&(B>=0)&(C>=0)&(d<old)
        old[hit]=d[hit]
        color=COLORS[data["kind"][i]]
        haze=np.minimum(.7,d[hit,None]/360)
        frame[top:bottom,left:right][hit]=color*(1-haze)+[170,202,224]*haze
    return Image.fromarray(frame)


if __name__=="__main__":
    if "--prepare" in sys.argv:
        prepare()
    else:
        page=Image.new("RGB",(960,1080),"#1b2731")
        draw=ImageDraw.Draw(page)
        for j,u in enumerate(json.loads(CAM.read_text())):
            x,z=j%3*320,j//3*270
            page.paste(render(j,*u).resize((320,180)),(x,z+30))
            draw.text((x+6,z+8),WINDOWS[j][0])
        draw.text((650,865),"Town CPU mesh   /   driver height 1.35 m\n© OpenStreetMap contributors\nRelief Copernicus GLO-30")
        page.save("docs/game/pictures/drivers.png")
