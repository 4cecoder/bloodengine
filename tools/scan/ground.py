"""The ground's surfaces from Poly Haven's scans (CC0), two pictures each:  ground.py FOLDER

`ground_NAME.pic` is the colour. `ground_NAME_n.pic` holds the rest of a physically based surface in one: red and green how far the
surface leans along x and z (127.5 is level), blue how rough it is, and alpha how high it stands, from the deepest hollow to the top."""
import struct,sys
from pathlib import Path
import numpy as np
from PIL import Image

#        name       scan                         side  size of the second picture
SURFACES={'grass_a':('grass_ground',512,512),'grass_b':('sparse_grass',512,0),'soil':('dirt_floor',512,512),'path':('grass_path_2',512,512),
    'litter':('forest_leaves_02',512,0),'asphalt':('asphalt_02',1024,512),'paving':('pavement_03',512,512),'yard':('cracked_concrete',512,512),
    'straw':('withered_grass',512,512),'weeds':('leafy_grass',512,512),
    'slabs':('concrete_pavement',512,512),'pavers':('overgrown_concrete_pavers',512,512)}

def load(folder,scan,what,side,mode='RGB'):
    p=next(folder.glob(f'{scan}_{what}.*'))
    im=Image.open(p)
    if im.mode.startswith('I'): im=Image.fromarray((np.asarray(im).astype('f8')/257).clip(0,255).astype('u1'))
    return np.asarray(im.convert(mode).resize((side,side),Image.LANCZOS))

def write(path,rgba,colour):
    path.write_bytes(b'BPIC'+struct.pack('<III',rgba.shape[1],rgba.shape[0],colour)+rgba.tobytes())

def main(folder):
    out=Path('assets/scans')
    for name,(scan,side,second) in SURFACES.items():
        c=load(folder,scan,'Diffuse',side)
        write(out/f'ground_{name}.pic',np.dstack([c,np.full((side,side),255,'u1')]),1)
        if not second: continue
        n=load(folder,scan,'nor_gl',second);r=load(folder,scan,'Rough',second,'L');h=load(folder,scan,'Displacement',second,'L').astype('f4')
        lo,hi=np.percentile(h,(1,99));h=((h-lo)/max(hi-lo,1)*255).clip(0,255).astype('u1')
        # A scan's green leans up the picture, which is towards smaller z.
        write(out/f'ground_{name}_n.pic',np.dstack([n[...,0],255-n[...,1],r,h]),0)
        print(name,scan,'mean',c.reshape(-1,3).mean(0).round(),'rough',r.mean().round(),r.std().round())

if __name__=='__main__': main(Path(sys.argv[1]))
