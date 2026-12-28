"""Makes assets/scans/fabrics.pic, the weave pictures that cloth is drawn with:  fabrics.py OUT SCANS_DIR

Six fabrics (CC0 scans from Poly Haven) in a grid of 3 by 2 tiles of 512 pixels. Each pixel holds, as numbers and not as
colours: red, the brightness of the weave with its average at half, so that any dye can be put on it; green and blue, the
way the surface leans (a normal map, x and y); alpha, how deep in a hollow of the weave it lies (the scan's own occlusion).
The order is the one `FABRICS` in engine/render/surface.blood names."""
import struct,sys
import numpy as np
from PIL import Image

TILE,COLS,ROWS=512,3,2
SOURCES=['cotton_jersey','denim_fabric_03','rough_linen','ribbed_corduroy','crepe_georgette','jersey_melange']

def tile(folder):
    def load(name,mode):
        return np.asarray(Image.open(f'{folder}/{name}.jpg').convert(mode).resize((TILE,TILE),Image.LANCZOS)).astype('f4')/255
    col=load('Diffuse','RGB')
    nor=load('nor_gl','RGB')
    arm=load('arm','RGB')
    lin=np.where(col<=0.04045,col/12.92,((col+0.055)/1.055)**2.4)
    lum=lin@np.array([0.2126,0.7152,0.0722],'f4')
    lum=lum/lum.mean()*0.5
    # A weave that is barely seen in its brightness is shown a little more, so that dye on it has grain.
    lum=0.5+(lum-0.5)*min(3.0,0.10/max(lum.std(),1e-3))
    out=np.dstack([np.clip(lum,0,1),nor[...,0],nor[...,1],arm[...,0]])
    return (out*255).round().astype('u1')

if __name__=='__main__':
    out,scans=sys.argv[1:3]
    atlas=np.zeros((TILE*ROWS,TILE*COLS,4),'u1')
    for i,name in enumerate(SOURCES):
        r,c=divmod(i,COLS);atlas[r*TILE:(r+1)*TILE,c*TILE:(c+1)*TILE]=tile(f'{scans}/{name}')
    open(out,'wb').write(b'BPIC'+struct.pack('<III',atlas.shape[1],atlas.shape[0],0)+atlas.tobytes())
