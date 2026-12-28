import json,sys,struct
from collections import Counter
from pathlib import Path
from power import network,equipment
from kit import levels,palette
world=Path('assets/world')
data=json.load(open(sys.argv[1]))
nodes=network(data)
print(Counter(n[0] for n in nodes),flush=True)
import numpy as np

def save(models,records):
    names=list(models[0])
    with (world/'alleys.bin').open('wb') as f:
        f.write(struct.pack('<II',len(names),len(records)))
        for rgb in palette: f.write(bytes.fromhex(rgb))
        for name in names:
            f.write(struct.pack('<16s',name.encode()))
            for level in models:
                mesh=level[name]
                f.write(struct.pack('<I',len(mesh)))
                tri=np.rint(np.array([t[:3] for t in mesh])*1000)
                assert abs(tri).max()<32768
                out=np.empty(len(mesh),dtype=[('p','<i2',(3,3)),('c','u1')])
                out['p']=tri
                out['c']=[t[3] for t in mesh]
                f.write(out.tobytes())
        for name,x,z,angle,y,parent,key,length,rise in records:
            f.write(struct.pack('<IiiiiIIii',names.index(name),round(100*x),round(100*z),
                                round(angle*100000),round(y*1000),parent,key,round(length*1000),round(rise*1000)))

from services import mains
from signs import plates
from wear import debris
from places import details,surfaces
mains(data,nodes,world/'mains.bin')
nodes.extend(details())
for name,x,z,a,y,parent,key,length,rise in nodes.copy():
    if name=="span" and parent%7==0:
        from math import sin,cos
        nodes.append(("whitewash",x+.5*length*cos(a),z+.5*length*sin(a),a,.009,0,0,1,0))
save([equipment(i)|levels[i]|plates(i)|surfaces(i)|debris(i) for i in range(3)],nodes)
from clear import fix
fix()
