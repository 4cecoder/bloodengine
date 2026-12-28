"""Makes a picture file for `be.render.picture`:  picture.py OUT WIDTH COLOUR.jpg [--alpha MASK.jpg] [--data]

--alpha puts a mask in the fourth number and grows the colour out under it, so cut edges have no dark or pale rim.
--data keeps the numbers as they are (normals, roughness) in place of screen colours."""
import argparse,struct
import numpy as np
from PIL import Image

def spread(rgb,alpha):
    """Colours from the nearest covered points, for those that aren't."""
    out,have=rgb.astype('f4'),(alpha>127)
    if not have.any(): return rgb
    mean=out[have].mean(0)
    for _ in range(32):
        if have.all(): break
        total,count=np.zeros_like(out),np.zeros(have.shape,'f4')
        for axis,step in ((0,1),(0,-1),(1,1),(1,-1)):
            h=np.roll(have,step,axis);total+=np.roll(out,step,axis)*h[...,None];count+=h
        new=~have&(count>0)
        out[new]=total[new]/count[new,None];have|=new
    out[~have]=mean
    return out.round().astype('u1')

def make(source,width,mask=None,data=False):
    im=Image.open(source);size=(width,max(1,round(im.height*width/im.width)))
    has=im.mode in('RGBA','LA')
    a=Image.open(mask).convert('L') if mask else im.getchannel('A') if has else None
    rgb=np.asarray(im.convert('RGB').resize(size,Image.LANCZOS))
    alpha=np.asarray(a.resize(size,Image.LANCZOS)) if a else np.full(size[::-1],255,'u1')
    if a: rgb=spread(rgb,alpha)
    return b'BPIC'+struct.pack('<III',*size,0 if data else 1)+np.dstack([rgb,alpha]).tobytes()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('width',type=int);p.add_argument('source');p.add_argument('--alpha');p.add_argument('--data',action='store_true')
    o=p.parse_args();open(o.out,'wb').write(make(o.source,o.width,o.alpha,o.data))
