"""CPU inspection of the baked meshes against simplified architectural envelopes."""
from ctypes import CDLL,c_void_p
from PIL import Image,ImageDraw
import numpy as np
from math import cos,sin,pi
from kit import levels,palette,Workshop,steel,zinc,wood,china,glass
from places import places,surfaces
from signs import plates
from wear import debris
import sys
raster=CDLL('./raster.so').paint
rgb=np.array([list(bytes.fromhex(c)) for c in palette])
models=[levels[i]|surfaces(i)|debris(i)|plates(i) for i in range(3)]

def scene(site):
    s=Workshop(0)
    s.start('context')
    s.panel(steel,site.length/2,-.15,0,90,.29,60)
    if site.name not in ('garden','beco'):
        c={'shops':wood,'service':zinc,'beach':china}[site.name]
        s.panel(c,site.length/2,6,-2.02,site.length+5,12,4)
        for x in range(1,site.length,3):
            for y in (4.8,8.6):
                s.panel(glass,x,y,0,1.75,1.75,.05)
                s.panel(china,x,y-.86,.06,1.98,.13,.19)
    parts=[]
    lamps=[]
    for name,x,y,z,t in site.items+[('context',0,0,0,0)]:
        m=s.mesh if name=='context' else models[0][name]
        p=np.array([q[:3] for q in m])@np.array([[cos(t),0,sin(t)],[0,1,0],[-sin(t),0,cos(t)]])+[x,y,z]
        parts.append((p,rgb[[q[3] for q in m]]))
        if name=='lamp': lamps.append([x,y,z+.44])
    p,c=map(np.concatenate,zip(*parts))
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    n/=np.maximum(.00000001,np.linalg.norm(n,axis=1)[:,None])
    diffuse=np.maximum(0,n@[.47,.77,.42])
    day=c*(.6+.48*diffuse[:,None])
    evening=c*[.32,.36,.51]
    for lamp in lamps:
        evening+=c*[1.8,1.25,.65]/(1+np.sum((p.mean(1)-lamp)**2,axis=1)[:,None])
    return p,day,evening

def view(p,c,eye,aim,dusk):
    w,h=960,540
    f=np.subtract(aim,eye)
    f=f/np.linalg.norm(f)
    side=np.cross(f,[0,1,0])
    side/=np.linalg.norm(side)
    a=(p-eye)@np.array([side,np.cross(f,side),f]).T
    # Clip straddling triangles at the near plane.
    keep=a[:,:,2]>.06
    ids=np.where(keep.any(1)&~keep.all(1))[0]
    more=[]
    cols=[]
    for i in ids:
        poly=[]
        for j,b in enumerate(a[i]):
            u=a[i,j-1]
            if keep[i,j]!=keep[i,j-1]: poly.append(u+(b-u)*((.06-u[2])/(b[2]-u[2])))
            if keep[i,j]: poly.append(b)
        for j in range(2,len(poly)):
            more.append([poly[0],poly[j-1],poly[j]])
            cols.append(c[i])
    a,c=a[keep.all(1)],c[keep.all(1)]
    if more: a,c=np.concatenate((a,more)),np.concatenate((c,cols))
    a[:,:,2]=1/a[:,:,2]
    a[:,:,:2]=a[:,:,:2]*a[:,:,2:]*490+[w/2,h/2]
    out=np.empty((h,w,3),np.uint8)
    out[:]=[70,76,114] if dusk else [155,197,228]
    arrays=[np.ascontiguousarray(a,np.float32),np.ascontiguousarray(c.clip(0,255),np.uint8),np.zeros((h,w),np.float32),out]
    raster(w,h,len(a),*[c_void_p(x.ctypes.data) for x in arrays])
    return Image.fromarray(out).resize((480,270),Image.Resampling.LANCZOS)

if __name__=='__main__':
    for site,target in zip(places(),[22,4.5,9,34,5]):
        p,day,dusk=scene(site)
        sheet=Image.new('RGB',(1440,540))
        for i,d in enumerate([1,3,10]):
            aim=[target,1.27,.54]
            eye=[target+(.8 if d==1 else .94)*d,1.6,.54+(.6 if d==1 else .341)*d]
            for j,c in enumerate([day,dusk]):
                sheet.paste(view(p,c,eye,aim,j),(480*i,270*j))
        sheet.save('docs/game/pictures/alley-'+site.name+'.jpg',quality=92)
