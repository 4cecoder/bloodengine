"""Set out kerbside furniture and recreation lots. Same ODbL input as city.bin."""
import math
import struct
import sys
from collections import Counter

import numpy as np
import shapely as sh

import city


def build(source):
    h,wet,_=city.terrain()
    mask=np.unpackbits(np.fromfile(city.WORLD/'clearance.bin','u1'),bitorder='little').reshape(6000,6000)
    sites=city.sites().buffer(9)
    sh.prepare(sites)
    out=bytearray(b'YRD1')
    counts=Counter()
    widths=[3,3,1,3,1,3,7,19]
    depths=[1,2,1,2,1,2,7,11]
    def put(k,x,z,angle):
        w,d=widths[k],depths[k]
        r=math.ceil(math.hypot(w,d))
        if abs(x)>5970 or abs(z)>5970:
            return
        i,j=int((x+6000)/2),int((z+6000)/2)
        a=(r+1)//2
        area=mask[j-a:j+a+1,i-a:i+a+1]
        if area.any() or sh.contains_xy(sites,x,z):
            return
        u,v=round(x/4.5)+1333,round(z/4.5)+1333
        a=max(1,round(r/4.5))
        patch=h[v-a:v+a+1,u-a:u+a+1]
        if wet[v-a:v+a+1,u-a:u+a+1].any() or patch.min()<1 or np.ptp(patch)>(.56 if k in (6,7,3) else 2.5):
            return
        area[:]=1
        out.extend(struct.pack('<BiiH',k,round(x*100),round(z*100),round((angle%math.tau)*10000)))
        counts[k]+=1
        return True
    _,roads,_,_=city.ways(source)
    for line,width,kind in roads:
        if kind not in ('residential','living_street','tertiary','secondary','primary','unclassified'):
            continue
        for a,b in zip(line.coords,list(line.coords)[1:]):
            length=math.dist(a,b)
            if length<10: continue
            t=math.atan2(b[1]-a[1],b[0]-a[0])
            u,v=math.cos(t),math.sin(t)
            for s in range(6,int(length)-2,12):
                x,z=a[0]+s*u,a[1]+s*v
                seed=(round(x*10)*31+round(z*10)*17)&0xffffffff
                side=1 if seed%2 else -1
                k=([4,5,2,4,2,3] if width>=3.5 else [0,1,2,3,4,2,3])[seed%6 if width>=3.5 else seed%7]
                for margin in (6,8,10,12):
                    dist=side*(width+margin)
                    if put(k,x-v*dist,z+u*dist,t+(math.pi if side<0 else 0)): break
                if seed%11==0:
                    k=6+seed%2
                    if counts[k]<(75 if k==6 else 25):
                        for margin in (20,30,40,55):
                            if put(k,x+v*margin*side,z-u*margin*side,t):break
    print(counts)
    assert min(counts.values())>2 and len(counts)==8
    return out

if __name__=='__main__':
    (city.WORLD/'yards.bin').write_bytes(build(sys.argv[1]))
