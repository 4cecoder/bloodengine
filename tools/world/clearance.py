"""Root exclusion mask from the shipped buildings and paving. Same ODbL as city.bin."""
import numpy as np
from PIL import Image, ImageDraw

from city_test import records
from streets_test import city, tiles


def bake():
    # Rasterise at one metre, then reserve whole 2 m cells and a one-cell
    # verge on all sides. Both the renderer and trunk collision read this.
    image=Image.new("1",(12000,12000))
    brush=ImageDraw.Draw(image)
    for _,_,_,p,_ in records():
        brush.polygon((p+6000).astype(int).ravel().tolist(),fill=1)
    for _,_,_,pts in tiles():
        for tri in (pts+6000).astype(int).reshape(-1,6).tolist():
            brush.polygon(tri,fill=1)
    mask=np.asarray(image).reshape(6000,2,6000,2).any(axis=(1,3))
    pad=np.pad(mask,1)
    clear=mask.copy()
    for i in range(3):
        for j in range(3):
            clear|=pad[i:i+6000,j:j+6000]
    for _,_,_,p,_ in records():
        x,z=((p+6000)*.5).astype(int).T
        assert clear[z,x].all()
    return np.packbits(clear,bitorder="little").tobytes()


if __name__=="__main__":
    (city.WORLD/"clearance.bin").write_bytes(bake())
