"""Makes the lawns' and wastelands' grass from Poly Haven's scans (CC0):  sward.py FOLDER_OF_GLTFS FOLDER_OF_ALPHAS

`assets/scans/sward.bin`: 'BSWD', how many sorts, kinds of each, and corners a clump has; then for every clump that many corners of eight
floats (x y z, how high it is on its clump, normal's x and z, u v), a triangle after another, the spare ones of no size. Sorts: lawn (Bermuda
grass, what Rio's lawns are), weeds, straw, and tall uncut grass. After them eight floats a clump: its card (centre x, foot, half
width, height, and its square in the picture).
`sward.pic` holds the scans' pictures and the cards, which are photographs of the clumps themselves seen from the side; `sward_n.pic` the lean of
the leaves' surface (red, green), how rough (blue) and how much light comes through (alpha)."""
import math,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image
from picture import spread
from things import parts,fewer,compact

W,H=2048,1024
PLACE={'grass_bermuda_01':(0,0,1024),'grass_medium_02':(1024,0,512),'weed_plant_02':(1536,0,512)}
CARD,CARDS=256,(1024,512)
CORNERS,KINDS=480,4
rng=np.random.default_rng(11)

def clean(rgb,a):
    """No dark rim: a leaf's edge takes its colour from well inside it."""
    return spread(rgb,np.where(a>235,255,0).astype('u1'))

def pieces(folder,model):
    """Every plant of a model by name: corners (x y z, normal, u v) and triangles."""
    import json
    g=json.loads((folder/model/(model+'.gltf')).read_text());out={}
    for n in g['nodes']:
        if 'mesh' not in n: continue
        P,N,uv,ix,_=next(parts(folder,model,[],[n['name']]))
        foot=P[P[:,1]<P[:,1].min()+0.012];P=P-[foot[:,0].mean(),max(P[:,1].min(),-0.005),foot[:,2].mean()]
        out[n['name'].replace(model+'_','').replace('_LOD0','')]=(np.hstack([P,N,uv]),ix)
    return out

def placed(piece,x,z,turn,size,lean=0.0):
    v,ix=piece;v=v.copy();c,s=math.cos(turn),math.sin(turn);R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    v[:,:3]=v[:,:3]@R.T*size;v[:,3:6]=v[:,3:6]@R.T
    v[:,0]+=x+lean*v[:,1]**2/0.1;v[:,2]+=z
    return v,ix

def gather(list_):
    V,I,at=[],[],0
    for v,ix in list_: V.append(v);I.append(ix+at);at+=len(v)
    return np.vstack(V),np.concatenate(I)

def scatter(kit,names,area,triangles,size,least=3):
    """Plants about a square of `area` metres until there are as many triangles."""
    out=[];n=0
    while n<triangles:
        p=kit[names[rng.integers(len(names))]]
        if n and n+len(p[1])//3>triangles+4: break
        n+=len(p[1])//3
        out.append(placed(p,*(rng.uniform(-area/2,area/2,2)),rng.uniform(0,6.283),size*rng.uniform(0.75,1.3),rng.uniform(-0.3,0.3)))
    return gather(out)

def shift(model,v):
    """A scan's own u v to the shared picture's."""
    x,y,s=PLACE[model];v=v.copy();uv=np.clip(v[:,6:8],0.001,0.999)
    v[:,6]=(x+uv[:,0]*s)/W;v[:,7]=(y+uv[:,1]*s)/H
    return v

def shoot(v,ix,picture,normal,half,tall):
    """The clump from the side, straight on: colour with cover, and its lean, roughness and light through it. Four looks a point."""
    n=CARD*2;C=np.zeros((n,n,4),'f4');D=np.full((n,n),-1e9,'f4');L=np.zeros((n,n,4),'f4')
    q=np.stack([(v[:,0]/half*0.5+0.5)*n,(1-v[:,1]/tall)*n],1);uv=v[:,6:8]*[W,H]
    for t in ix.reshape(-1,3):
        a,b,c=q[t];lo=np.floor(np.minimum(np.minimum(a,b),c)).astype(int).clip(0,n-1);hi=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int).clip(0,n-1)
        area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(area)<1e-6 or (hi<lo).any(): continue
        Y,X=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];px,py=X+0.5,Y+0.5
        w1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/area;w2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/area;w0=1-w1-w2
        ok=(w0>=0)&(w1>=0)&(w2>=0);z=w0*v[t[0],2]+w1*v[t[1],2]+w2*v[t[2],2]
        ok&=z>D[Y,X]
        if not ok.any(): continue
        u=(w0[...,None]*uv[t[0]]+w1[...,None]*uv[t[1]]+w2[...,None]*uv[t[2]])[ok].astype(int)
        tx=picture[u[:,1].clip(0,H-1),u[:,0].clip(0,W-1)];keep=tx[:,3]>110
        yy,xx=Y[ok][keep],X[ok][keep];C[yy,xx,:3]=tx[keep,:3];C[yy,xx,3]=255;D[yy,xx]=z[ok][keep]
        L[yy,xx]=normal[u[:,1].clip(0,H-1),u[:,0].clip(0,W-1)][keep]
    # Far leaves are in the others' shade.
    d=np.where(C[...,3]>0,D,0);shade=np.clip(0.80+0.35*(d/max(half,1e-3)),0.55,1.0);C[...,:3]*=shade[...,None]
    def half_size(a,cover):
        k=cover.reshape(CARD,2,CARD,2);s=(a.reshape(CARD,2,CARD,2,-1)*k[...,None]).sum((1,3));return s/np.maximum(k.sum((1,3)),1e-3)[...,None],k.mean((1,3))
    cover=(C[...,3]>0).astype('f4');rgb,al=half_size(C[...,:3],cover);nn,_=half_size(L,cover)
    al=np.clip(al*255*1.4,0,255).astype('u1')
    return np.dstack([clean(rgb.clip(0,255).astype('u1'),al),al]),nn.clip(0,255).astype('u1')

def main(folder,alphas):
    picture=np.zeros((H,W,4),'u1');normal=np.zeros((H,W,4),'u1');normal[...,:]=(127,127,220,120)
    for model,(x,y,s) in PLACE.items():
        t=folder/model/'textures';load=lambda k,m='RGB':np.asarray(Image.open(t/f'{model}_{k}_1k.jpg').convert(m).resize((s,s),Image.LANCZOS))
        a=np.asarray(Image.open(alphas/(model+'_alpha.png')).convert('L').resize((s,s),Image.LANCZOS)) if (alphas/(model+'_alpha.png')).exists() else ((load('diff').max(2)>18)*255).astype('u1')
        picture[y:y+s,x:x+s]=np.dstack([clean(load('diff'),a),a])
        n=load('nor_gl');normal[y:y+s,x:x+s]=np.dstack([n[...,0],n[...,1],load('arm')[...,1],np.full((s,s),150,'u1')])
    kit={m:{k:(shift(m,v),ix) for k,(v,ix) in pieces(folder,m).items()} for m in PLACE}
    B,M,D=kit['grass_bermuda_01'],kit['grass_medium_02'],kit['weed_plant_02']
    green=[k for k in B if k.startswith(('medium','small'))];odd=[k for k in B if k.startswith(('seedling_c','flattened','single'))];dead=[k for k in B if k.startswith('dead')]
    lean={k:fewer(v,ix,150,0.02) for k,(v,ix) in M.items()};M2={k:compact(M[k][0],lean[k]) for k in M}
    D2={k:compact(v,fewer(v,ix,110,0.02)) for k,(v,ix) in D.items()}
    most=CORNERS//3
    clumps=[]
    for sort in range(4):
        for kind in range(KINDS):
            if sort==0: c=scatter(B,green*3+odd,0.26,most,1.15);full=scatter(B,green*3+odd,0.36,900,1.15)
            elif sort==1:
                w=placed(D2['abcde'[kind]],0,0,rng.uniform(0,6),0.95);g=scatter(B,green,0.26,most-len(w[1])//3-2,1.0);c=gather([w,g])
                full=gather([placed(D[k],x,z,rng.uniform(0,6),1.0) for k,x,z in (('a',-0.08,0),('c',0.1,0.05),('e',0.02,-0.1))]+[scatter(B,green,0.36,500,1.1)])
            elif sort==2: c=scatter(B,dead*3+green,0.26,most,1.1);full=scatter(B,dead*4+green+odd,0.36,700,1.1)
            else:
                c=placed(M2['abce'[kind]],0,0,rng.uniform(0,6),1.35);c=(c[0],c[1][:most*3])
                full=gather([placed(M['abcde'[(kind+j)%5]],rng.uniform(-0.12,0.12),rng.uniform(-0.12,0.12),rng.uniform(0,6),rng.uniform(1.1,1.5)) for j in range(3)])
            clumps.append((sort,kind,c,full))
    # Straw and dead leaves are the same scans, bleached: the shader does it by sort.
    data=[];cards=[]
    for i,(sort,kind,(v,ix),(fv,fi)) in enumerate(clumps):
        ix=ix[:CORNERS];tri=v[ix];top=max(v[:,1].max(),1e-3)
        o=np.zeros((CORNERS,8),'<f4');o[:len(ix),:3]=tri[:,:3];o[:len(ix),3]=tri[:,1]/top;o[:len(ix),4]=tri[:,3];o[:len(ix),5]=tri[:,5];o[:len(ix),6:]=tri[:,6:8]
        data.append(o)
        half=float(np.percentile(np.abs(fv[:,0]),99.5));tall=float(np.percentile(fv[:,1],98.5))*1.02
        C,N=shoot(fv,fi,picture,normal,half,tall)
        x,y=CARDS[0]+(i%4)*CARD,CARDS[1]+(i//4)*CARD
        if y+CARD>H: x,y=(i%4)*CARD+1024,CARDS[1]+((i//4)%2)*CARD
        cards.append((sort,kind,C,N,half,tall))
        print('sort',sort,'kind',kind,'triangles',len(ix)//3,'tall',round(top,3),'card',round(half*2,2),round(tall,2),'cover',round(C[...,3].mean()/255,2))
    # Two kinds of card a sort fit the picture.
    rows=[]
    for sort in range(4):
        for kind in range(KINDS):
            _,_,C,N,half,tall=cards[sort*KINDS+kind%2]
            x,y=CARDS[0]+((sort*2+kind%2)%4)*CARD,CARDS[1]+((sort*2+kind%2)//4)*CARD
            picture[y:y+CARD,x:x+CARD]=C;normal[y:y+CARD,x:x+CARD]=N
            rows.append([half,tall,(x+1)/W,(y+1)/H,(CARD-2)/W,(CARD-2)/H,0,0])
    out=Path('assets/scans')
    (out/'sward.bin').write_bytes(b'BSWD'+struct.pack('<III',4,KINDS,CORNERS)+np.concatenate(data).tobytes()+np.asarray(rows,'<f4').tobytes())
    (out/'sward.pic').write_bytes(b'BPIC'+struct.pack('<III',W,H,1)+picture.tobytes())
    small=np.asarray(Image.fromarray(normal).resize((W//2,H//2),Image.BOX))
    (out/'sward_n.pic').write_bytes(b'BPIC'+struct.pack('<III',W//2,H//2,0)+small.tobytes())
    Image.fromarray(picture).save(sys.argv[3]) if len(sys.argv)>3 else None

if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]))
