"""Keeps what hangs on a wall off the real windows and doors behind it: a door is slid along to bare wall, anything else is left out.

    python3 tools/alleys/clear.py            # puts the made assets/world/alleys.bin right
"""
import struct
from math import sin,cos,pi
from pathlib import Path

WORLD=Path('assets/world')
FRAMES={'hospital':(2681,-2329,-pi*5/12,57,39),'windsor':(12.16,-140.75,.1937315,0,0)}
DOORS={'door','staff','shutter'}
# Signs hung on purpose over the glass of an entrance.
HUNG={'wait','entry','coffee','shopfront','awning','span','high','drop','bird'}

def openings(name):
    """The windows and doors of a plan: middle, half width, direction along the wall, foot and head. Rows follow their level's."""
    floor,out=0.0,[]
    for row in (WORLD/f'{name}.txt').read_text().splitlines():
        w=row.split()
        f=dict(a.split('=',1) for a in w if '=' in a)
        if w and w[0]=='level': floor=float(f['floor'])
        if not w or w[0] not in ('window','door'): continue
        x,z=map(float,(f['hinge'] if w[0]=='door' else w[1]).split(','))
        wide,low=float(f['width']),floor+float(f.get('sill',0))
        # Which way a door lies from its hinge isn't in the row, so both are kept clear.
        out.append((x,z,wide if w[0]=='door' else wide/2,float(f.get('heading',0))*pi/180,low,low+float(f.get('h',2.2))))
    return out

def local(x,z,a,frame):
    u,v,t,ox,oz=FRAMES[frame]
    x,z=x-u,z-v
    return x*cos(t)+z*sin(t)+ox,-x*sin(t)+z*cos(t)+oz,a-t

def world(x,z,a,frame):
    u,v,t,ox,oz=FRAMES[frame]
    x,z=x-ox,z-oz
    return u+x*cos(t)-z*sin(t),v+x*sin(t)+z*cos(t),a+t

def covers(x,z,a,y,size,o,room=.04):
    """Whether something standing out from the wall at x,z lies over an opening."""
    ox,oz,half,t,low,high=o
    if abs(sin(a-t))>.2: return False
    dx,dz=x-ox,z-oz
    along,off=dx*cos(t)+dz*sin(t),-dx*sin(t)+dz*cos(t)
    way=1 if cos(a-t)>0 else -1
    l,r=sorted((along+way*size[0],along+way*size[1]))
    return abs(off)<.6 and l<half-room and r>-half+room and y+size[2]<high-room and y+size[3]>low+room

def mounted(name,y,size):
    """On the wall, or tall enough against it to hide what is behind."""
    return name not in HUNG and size[4]<.3 and (y+size[2]>.45 or size[3]>1.5)

def clear(records,sizes):
    out=list(records);gone=set();moved=0
    for frame in FRAMES:
        holes=openings(frame)
        near=[]
        for i,r in enumerate(records):
            if r[5] or r[0] in HUNG: continue
            x,z,a=local(r[1],r[2],r[3],frame)
            if abs(x)<200 and abs(z)<200: near.append((i,x,z,a))
        for i,x,z,a in near:
            name,y,size=records[i][0],records[i][4],sizes[records[i][0]]
            if not mounted(name,y,size): continue
            if not any(covers(x,z,a,y,size,o) for o in holes): continue
            place=None
            if name in DOORS:
                for k in range(1,16):
                    for s in (k*.2,-k*.2):
                        q=(x+s*cos(a),z+s*sin(a))
                        if not any(covers(*q,a,y,size,o) for o in holes): place=q;break
                    if place: break
            steps=[j for j,u,v,_ in near if records[j][0]=='step' and (u-x)**2+(v-z)**2<1.2] if name in DOORS else []
            if not place: gone.add(i);gone.update(steps);continue
            moved+=1
            px,pz=place
            for j in [i]+steps:
                r=out[j];u,v,b=local(r[1],r[2],r[3],frame)
                wx,wz,_=world(u+px-x,v+pz-z,b,frame)
                out[j]=(r[0],wx,wz,*r[3:])
            hole=(px,pz,(size[1]-size[0])/2,a,y+size[2],y+size[3])
            for j,u,v,b in near:
                n=records[j][0]
                if j!=i and mounted(n,records[j][4],sizes[n]) and covers(u,v,b,records[j][4],sizes[n],hole): gone.add(j)
    return [r for i,r in enumerate(out) if i not in gone],len(gone),moved

def load(path):
    b=path.read_bytes()
    n,m=struct.unpack_from('<II',b);j=53;names=[];sizes={}
    for _ in range(n):
        name=b[j:j+16].rstrip(b'\0').decode();j+=16;names.append(name)
        for level in range(3):
            c,=struct.unpack_from('<I',b,j);j+=4
            if level==0:
                p=[struct.unpack_from('<9h',b,j+19*t) for t in range(c)]
                xs,ys,zs=([v/1000 for t in p for v in t[k::3]] or [0] for k in range(3))
                sizes[name]=(min(xs),max(xs),min(ys),max(ys),min(zs))
            j+=19*c
    rows=[]
    for k in range(m):
        q=struct.unpack_from('<IiiiiIIii',b,j+36*k)
        rows.append((names[q[0]],q[1]/100,q[2]/100,q[3]/100000,q[4]/1000,*q[5:]))
    return b[:j],names,sizes,rows

def fix(path=WORLD/'alleys.bin'):
    head,names,sizes,rows=load(path)
    rows,gone,moved=clear(rows,sizes)
    body=b''.join(struct.pack('<IiiiiIIii',names.index(r[0]),round(r[1]*100),round(r[2]*100),round(r[3]*100000),round(r[4]*1000),*r[5:]) for r in rows)
    path.write_bytes(head[:4]+struct.pack('<I',len(rows))+head[8:]+body)
    print(f'{gone} left out, {moved} doors moved, {len(rows)} kept')

if __name__=='__main__': fix()
