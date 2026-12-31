"""Makes the forest's own pictures.

sprays.py ISLAND_SCANS BARK_DIR OUT

wild_spray{,_n,_r}.pic: four twigs, two of Island Tree 02's leaves (cut by the photograph's alpha), one of Pachira Aquatica 01's
rosettes and one of Shrub 02's long leaves (cut by the outlines of the scan's own leaf meshes; all Poly Haven, CC0), normals turned
with them. Prints how wide each twig is at its foot, middle and tip, for the cards in engine/plants/wild.blood. wild_bark{,_n,_r}.pic: Poly Haven "Bark Brown 02" (CC0; diff, nor_gl and rough, 1k) blotched
with pale lichen. Moss is laid on by the shader, by height and side."""
import math,random,sys,tempfile,os,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from picture import make

def read(path):
    b=open(path,'rb').read();w,h,_=struct.unpack('<III',b[4:16])
    return Image.frombytes('RGBA',(w,h),b[16:16+w*h*4])

def runs(on):
    at,out=None,[]
    for i,v in enumerate(list(on)+[False]):
        if v and at is None: at=i
        if not v and at is not None:
            if i-at>20: out.append((at,i))
            at=None
    return out

def boxes(alpha):
    """The box about each leaf: rows of them, then each row's own."""
    a=np.asarray(alpha)>127
    return [(x0,y0,x1,y1) for y0,y1 in runs(a.any(1)) for x0,x1 in runs(a[y0:y1].any(0))]

def turned(n,deg):
    """A normal picture turned with its leaf: the picture, and the directions in it."""
    im=n.rotate(deg,Image.BICUBIC,expand=True,fillcolor=(128,128,255,255))
    v=np.asarray(im).astype('f4');x,y=v[...,0]-127.5,v[...,1]-127.5;c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    v[...,0],v[...,1]=c*x-s*y+127.5,s*x+c*y+127.5
    return Image.fromarray(v.clip(0,255).astype('u1'),'RGBA')

def meshed(scans,plant,name):
    """The leaves of a scan whose leaves are meshes: its pictures, their alpha drawn from where the meshes lie in them."""
    col=read(f'{scans}/{name}.pic');w,h=col.size
    b=open(f'{scans}/{plant}.plant','rb').read();at=8
    n,m=struct.unpack('<II',b[at:at+8]);at+=8
    v=np.frombuffer(b,'<f4',n*12,at).reshape(n,12);at+=n*48
    ix=np.frombuffer(b,'<u4',m,at).reshape(-1,3)
    mask=Image.new('L',(w,h),0);d=ImageDraw.Draw(mask)
    for t in ix: d.polygon([(float(v[i,8]%1*w),float(v[i,9]%1*h)) for i in t],fill=255,outline=255)
    col.putalpha(mask)
    return col

def cut(col,nor,rough):
    nor=nor.resize(col.size);rough=rough.resize(col.size)
    # Scraps and bare stalks are no leaves: a box must be a fair share of the largest.
    bs=boxes(col.getchannel('A'));most=max((b[2]-b[0])*(b[3]-b[1]) for b in bs)
    return [(col.crop(b),nor.crop(b).convert('RGBA'),rough.crop(b)) for b in bs if (b[2]-b[0])*(b[3]-b[1])>most*0.3]

def trim(alpha):
    """The half-widths at the foot, the middle and the tip of the narrowest card, as shares of the tile, that holds every leaf."""
    a=np.asarray(alpha)>100;side=a.shape[0]
    need=np.zeros(side)
    for y in range(side):
        xs=np.nonzero(a[y])[0]
        if len(xs): need[y]=max(side/2-xs[0],xs[-1]+1-side/2)/side
    f=1-(np.arange(side)+0.5)/side
    steps=[i/32 for i in range(1,17)];best=None
    for w1 in steps:
        for w0 in steps:
            low=f<0.5
            if (np.interp(f[low],[0,0.5],[w0,w1])<need[low]).any(): continue
            for w2 in steps:
                if (np.interp(f[~low],[0.5,1],[w1,w2])<need[~low]).any(): continue
                area=w0+2*w1+w2
                if best is None or area<best[0]: best=(area,w0,w1,w2)
                break
    return best[1:]

def sprays(scans,side=512):
    rng=random.Random(7)
    def pics(name): return read(f'{scans}/{name}_n.pic'),read(f'{scans}/{name}_r.pic')
    island=cut(read(f'{scans}/island_tree_02_leaf.pic'),*pics('island_tree_02_leaf'))
    pachira=cut(meshed(scans,'pachira_aquatica_01_c','pachira_aquatica_01_leaf'),*pics('pachira_aquatica_01_leaf'))
    shrub=cut(meshed(scans,'shrub_02_a','shrub_02_leaf'),*pics('shrub_02_leaf'))
    size=(side*2,side*2)
    C=Image.new('RGBA',size,(0,0,0,0));N=Image.new('RGBA',size,(128,128,255,255));R=Image.new('RGBA',size,(255,140,0,255))
    # Leaves a twig, their length as a share of the tile, and how far off the stem they stand, in degrees.
    for tile,(leaves,count,longs,off) in enumerate(((island,13,(0.31,0.39),(38,78)),(island,19,(0.27,0.34),(35,80)),
                                                    (pachira,7,(0.46,0.54),(35,75)),(shrub,21,(0.38,0.48),(28,70)))):
        # Each twig on its own square, so that none of it lies over another's.
        atlas=(C,N,R);C,N,R=(im.crop((0,0,side,side)) for im in (Image.new('RGBA',size,(0,0,0,0)),Image.new('RGBA',size,(128,128,255,255)),Image.new('RGBA',size,(255,140,0,255))))
        bow=rng.uniform(-0.12,0.12);high=0.99-longs[1]
        def stem(t): return (side*(0.5+bow*math.sin(math.pi*t)),side*(0.99-high*t))
        ImageDraw.Draw(C).line([stem(i/12) for i in range(13)],fill=(72,56,36,255),width=side//56)
        for i in range(count):
            end=i==count-1
            t=0.96 if end else 0.08+0.9*i/(count-1)+rng.uniform(-0.03,0.03)
            deg=rng.uniform(-14,14) if end else (1 if i%2 else -1)*rng.uniform(*off)
            leaf,ln,lr=leaves[rng.randrange(len(leaves))]
            long=side*rng.uniform(*longs);k=long/leaf.height
            box=(max(1,round(leaf.width*k)),round(long))
            # Padded below so that it turns about its stalk.
            def pad(im,fill):
                big=Image.new('RGBA',(box[0],box[1]*2),fill);big.paste(im.resize(box,Image.LANCZOS).convert('RGBA'),(0,0));return big
            a=pad(leaf,(0,0,0,0)).rotate(deg,Image.BICUBIC,expand=True)
            x,y=stem(t);at=(int(x-a.width/2),int(y-a.height/2))
            shade=rng.uniform(0.8,1.15)
            rgb=np.asarray(a).astype('f4');rgb[...,:3]*=shade;a=Image.fromarray(rgb.clip(0,255).astype('u1'),'RGBA')
            mask=a.getchannel('A')
            C.alpha_composite(a,(max(0,at[0]),max(0,at[1])),(max(0,-at[0]),max(0,-at[1])))
            N.paste(turned(pad(ln,(128,128,255,255)),deg).resize(a.size),at,mask)
            R.paste(pad(lr,(255,140,0,255)).rotate(deg,expand=True,fillcolor=(255,140,0,255)).resize(a.size),at,mask)
        for whole,part in zip(atlas,(C,N,R)): whole.paste(part,(tile%2*side,tile//2*side))
        C,N,R=atlas
    for tile in range(4):
        ox,oy=tile%2*side,tile//2*side
        print('tile',tile,'half-widths',trim(C.crop((ox,oy,ox+side,oy+side)).getchannel('A')))
    return C,N,R

def lichened(path):
    rng=np.random.default_rng(11)
    im=np.asarray(Image.open(path).convert('RGB').resize((512,512),Image.LANCZOS)).astype('f4')
    def noise(n):
        """Noise that joins at the edges, as the bark does."""
        small=rng.random((n,n)).astype('f4');big=np.tile(small,(3,3))
        up=np.asarray(Image.fromarray((big*255).astype('u1')).resize((512*3,512*3),Image.BICUBIC)).astype('f4')/255
        return up[512:1024,512:1024]
    patch=np.clip((noise(7)*0.65+noise(29)*0.35-0.58)*9,0,1)*np.clip((noise(96)-0.25)*3,0,1)
    pale=np.array([150,158,136],'f4')*(0.8+0.4*noise(128))[...,None]
    out=im*(1-patch[...,None]*0.85)+pale*patch[...,None]*0.85
    return Image.fromarray(out.clip(0,255).astype('u1'),'RGB')

if __name__=='__main__':
    scans,bark,out=sys.argv[1:]
    C,N,R=sprays(scans)
    with tempfile.TemporaryDirectory() as d:
        def pic(im,name,width,data=False):
            p=os.path.join(d,'a.png');im.save(p);open(f'{out}/{name}.pic','wb').write(make(p,width,data=data))
        pic(C,'wild_spray',1024);pic(N.convert('RGB'),'wild_spray_n',512,True);pic(R.convert('RGB'),'wild_spray_r',512,True)
        pic(lichened(f'{bark}/diff.jpg'),'wild_bark',512)
        pic(Image.open(f'{bark}/nor_gl.jpg').convert('RGB'),'wild_bark_n',256,True)
        rough=np.asarray(Image.open(f'{bark}/rough.jpg').convert('L'))
        pic(Image.fromarray(np.dstack([np.full_like(rough,255),rough,np.zeros_like(rough)])),'wild_bark_r',256,True)
