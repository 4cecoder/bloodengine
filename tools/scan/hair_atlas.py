"""Draws the hair strand atlas: thousands of fine strands in each tile, all drawn here, none taken from elsewhere.

    python3 tools/scan/hair_atlas.py OUT.bpic [OUT.png]

Eight tiles of 128 x 384 in an atlas of 4 x 2 (512 x 768), each a lock of hair seen flat, root at the top, tip at the bottom, and
tileable across. Red is the strand's number, green how high in the lock it lies (0 beneath, 1 outermost), blue which way it runs
against the lock's length (0.5 straight on), alpha its coverage. Colour is not here: the shader dyes it. The strands are dense at the
root and thin out towards the tips, as cut hair does. Tiles: 0 straight, 1 wavy, 2 curly, 3 coily, 4 short crop, 5 flyaways,
6 wide clumps, 7 short and dense. A tile has 8 pixels of margin all round so that small mip levels don't read the next tile."""
import math,random,struct,sys
import numpy as np
from PIL import Image,ImageDraw

CW,CH,PAD,SS=128,384,8,3           # tile size, margin, supersampling
IW,IH=CW-2*PAD,CH-2*PAD            # the part that holds the hair

# name: clumps, spread of a clump (share of width), strands, strand width px, sway (share of width), sway cycles, chaos, shortest strand, clump length range
STYLES=[
 dict(clumps=7, spread=.05, strands=126,width=1.1,amp=.010,freq=1.0, chaos=.15,short=.45,length=(.82,1.0),drift=.0),
 dict(clumps=7, spread=.06, strands=144,width=1.1,amp=.055,freq=2.4, chaos=.25,short=.45,length=(.82,1.0),drift=.0),
 dict(clumps=8, spread=.07, strands=180,width=1.1,amp=.085,freq=6.0, chaos=.35,short=.40,length=(.75,1.0),drift=.0),
 dict(clumps=12,spread=.09, strands=270,width=1.1, amp=.070,freq=14.,chaos=.75,short=.35,length=(.60,.92),drift=.0),
 dict(clumps=9, spread=.05, strands=126,width=1.1, amp=.015,freq=1.0, chaos=.20,short=.20,length=(.22,.55),drift=.12),
 dict(clumps=0, spread=.0,  strands=60,  width=.85, amp=.130,freq=2.2, chaos=.60,short=.50,length=(.55,1.0),drift=.0),
 dict(clumps=4, spread=.10, strands=99,width=1.1, amp=.025,freq=1.2, chaos=.15,short=.50,length=(.85,1.0),drift=.0),
 dict(clumps=10,spread=.05, strands=144,width=1.1, amp=.012,freq=1.0, chaos=.20,short=.20,length=(.12,.32),drift=.0),
]

def tile(style,seed):
    rnd=random.Random(seed)
    W,H=IW*SS,IH*SS
    img=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(img)
    st=style
    clumps=[]
    for c in range(max(st['clumps'],1)):
        clumps.append(dict(x=(c+rnd.random())/max(st['clumps'],1)*IW if st['clumps'] else rnd.random()*IW,
                           ph=rnd.random()*6.283,ln=rnd.uniform(*st['length']),h=rnd.random(),
                           fq=st['freq']*rnd.uniform(.8,1.25)))
    strands=[]
    for i in range(st['strands']):
        c=rnd.choice(clumps)
        x0=(c['x']+rnd.gauss(0,st['spread']*IW)) if st['clumps'] else rnd.random()*IW
        # thinning towards the tip: a strand is as long as its lock, less a skewed share
        L=c['ln']*(1-(1-st['short']/c['ln'] if st['short']<c['ln'] else .3)*rnd.random()**1.7) if st['clumps'] else rnd.uniform(*st['length'])
        L=max(L,.05)
        strands.append(dict(x0=x0,L=L,ph=c['ph']+rnd.gauss(0,st['chaos']*2.2),fq=c['fq']*rnd.uniform(1-st['chaos']*.3,1+st['chaos']*.3),
                            amp=st['amp']*IW*rnd.uniform(.7,1.3),depth=min(1,c['h']*.6+rnd.random()*.4),id=rnd.randint(20,255),
                            w=st['width']*rnd.uniform(.8,1.3),drift=(rnd.random()-.5)*2*st['drift']*IW))
    strands.sort(key=lambda s:s['depth'])
    for s in strands:
        n=max(6,int(s['L']*IH/3))
        pts=[]
        for k in range(n+1):
            v=s['L']*k/n
            x=s['x0']+s['drift']*v+s['amp']*math.sin(6.2832*s['fq']*v+s['ph'])*(.25+.75*v)
            pts.append((x,v*IH))
        for dx in (-IW,0,IW):
            for k in range(n):
                t=k/n
                (xa,ya),(xb,yb)=pts[k],pts[k+1]
                slope=(xb-xa)/max(yb-ya,1e-6)
                b=int(max(0,min(255,128+slope*100)))
                w=s['w']*(1-.55*t**2)*SS
                fill=(s['id'],int(s['depth']*255),b,255)
                dr.line([((xa+dx)*SS,ya*SS),((xb+dx)*SS,yb*SS)],fill=fill,width=max(1,int(round(w))))
    a=np.asarray(img).astype('f4')
    al=a[...,3]/255
    # down to 1x: alpha is the mean, the other numbers the mean of what is covered
    def down(x): return x.reshape(IH,SS,IW,SS).mean((1,3))
    cov=down(al)
    out=np.zeros((IH,IW,4),'f4')
    for ch in range(3):
        out[...,ch]=down(a[...,ch]*al)/np.maximum(cov,1e-4)
    out[...,3]=cov*255
    return out

def atlas():
    rows,cols=2,4
    big=np.zeros((rows*CH,cols*CW,4),'u1')
    for i,st in enumerate(STYLES):
        t=tile(st,1000+i)
        # a margin all round: wrapped across, repeated down
        full=np.zeros((CH,CW,4),'f4')
        full[PAD:PAD+IH,PAD:PAD+IW]=t
        full[PAD:PAD+IH,:PAD]=t[:,IW-PAD:]
        full[PAD:PAD+IH,PAD+IW:]=t[:,:PAD]
        full[:PAD]=full[PAD:PAD+1]
        full[PAD+IH:]=full[PAD+IH-1:PAD+IH]
        full[:PAD,:,3]=full[PAD:PAD+1,:,3]; full[PAD+IH:,:,3]=0
        r,c=divmod(i,cols)
        big[r*CH:(r+1)*CH,c*CW:(c+1)*CW]=np.clip(full.round(),0,255).astype('u1')
    return big

if __name__=='__main__':
    big=atlas()
    open(sys.argv[1],'wb').write(b'BPIC'+struct.pack('<III',big.shape[1],big.shape[0],0)+big.tobytes())
    if len(sys.argv)>2:
        p=big.copy(); p[...,:3]=np.where(big[...,3:4]>0,255,0); p[...,3]=255
        Image.fromarray(big[...,3]).save(sys.argv[2])
