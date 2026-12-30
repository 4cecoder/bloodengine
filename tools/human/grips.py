"""Natural grips for round vessels, solved on the average hand's mesh: a least-squares search over the fifteen finger joints, the thumb's root and where
the vessel lies, for pads that touch, a palm that touches, no skin inside, joints in range, neighbours alike and the thumb on the vessel's near side.
Everything is in the right hand's own frame at rest: across the knuckles, along the fingers, out of the palm. About 20 seconds.

    python3 tools/human/grips.py assets/human/body.behuman --into engine/crowd/holds.blood --picture grips.png
"""
import argparse, struct, numpy as np
from scipy.optimize import least_squares
from PIL import Image, ImageDraw
def load(p):
    b=bytearray(open(p,'rb').read()); h=struct.unpack_from('<12I',b,8)
    V,J,K,I,E,T,N,SK,BA,C,G,L=h; at=56
    f=lambda n,t='<f4':np.frombuffer(b,t,n,at)
    d=dict(b=b,V=V,J=J,K=K,N=N,T=T,C=C,at_counts=8)
    d['v']=f(V*3).reshape(V,3).astype(float).copy(); at+=V*12
    d['j']=f(J*3).reshape(J,3).astype(float).copy(); at+=J*12
    d['par']=f(J,'<u4').copy(); at+=J*4
    d['ori']=f(J*9).reshape(J,3,3).copy(); at+=J*36
    d['fol']=f(K,'<u4').copy(); d['drv']=np.frombuffer(b,'<u4',K,at+K*4).copy(); d['tw']=np.frombuffer(b,'<f4',K,at+K*8).copy(); at+=K*12
    d['at_starts']=at; d['st']=f(V+1,'<u4').astype(int).copy(); at+=(V+1)*4
    d['jo']=f(N,'<u4').astype(int).copy(); at+=N*4
    d['we']=f(N).astype(float).copy(); at+=N*4
    d['at_after']=at
    cv=f(C,'<u4').astype(int); at+=C*4; at+=C*8
    d['tri']=cv[f(T*3,'<u4').astype(int)].reshape(T,3)
    W=np.zeros((V,K)); W[np.repeat(np.arange(V),np.diff(d['st'])),d['jo']]=d['we']; d['W']=W
    return d
D=np.pi/180
body=argparse.ArgumentParser(description=__doc__); body.add_argument('body'); body.add_argument('--into'); body.add_argument('--picture'); args=body.parse_args(); d=load(args.body)
v,J,W,tri=d['v'],d['j'],d['W'],d['tri']
H0=11; F=[[12,13,14,15],[16,17,18,19],[20,21,22,23],[24,25,26,27],[28,29,30,31]]
hj=list(range(11,32))
unit=lambda a:a/np.linalg.norm(a)
across=unit(J[16]-J[28]); a=J[20]-J[11]; front=unit(a-across*(a@across)); face=unit(np.cross(across,front))
if (J[12]-J[11])@face<0 and (J[14]-J[11])@face<0: face=-face
B=np.stack([across,front,face])           # rows
h=lambda p:(p-J[H0])@B.T
Hs=W[:,hj].sum(1)>0.5; ids=np.flatnonzero(Hs); X=h(v[ids]); Wh=W[np.ix_(ids,hj)]; Wh=Wh/Wh.sum(1,keepdims=True)
P0=h(J[hj]); idx={j:i for i,j in enumerate(hj)}
remap=-np.ones(len(v),int); remap[ids]=np.arange(len(ids)); T=remap[tri[(remap[tri]>=0).all(1)]]
if np.linalg.det(B)<0: T=T[:,::-1]
def nrm(V):
    n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for k in range(3): np.add.at(n,T[:,k],f)
    return n/(np.linalg.norm(n,axis=1)[:,None]+1e-15)
N0=nrm(X); dom=Wh.argmax(1)
def rot(w):
    t=np.linalg.norm(w)
    if t<1e-9: return np.eye(3)
    k=w/t; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
FACE=np.array([0,0,1.])
# Each finger's bend axis is square to its bone and to the palm's side; the thumb's is square to its own pad, found from its nail's flat side.
axes=[]; pads=[]; pulp=[]
for f in range(5):
    j=[idx[q] for q in F[f]]
    if f:
        dirn=unit(P0[j[2]]-P0[j[0]]); bend=unit(np.cross(dirn,FACE)); 
        if (np.cross(bend,dirn)@FACE)<0: bend=-bend
        pd=np.cross(bend,dirn)
    else:
        dirn=unit(P0[j[3]]-P0[j[1]]); q=X[(dom==j[2])&(((X-P0[j[2]])@unit(P0[j[3]]-P0[j[2]]))>0.012)]; q=q-q.mean(0); q=q-np.outer(q@dirn,dirn)
        w,u=np.linalg.eigh(q.T@q); pd=u[:,1]           # least across (0 is along)
        # The pad's side is the one towards the fingers' curl: the index side and the palm's.
        if pd@(FACE*1.0+np.array([0.3,0.3,0]))<0: pd=-pd
        pd=unit(pd-dirn*(pd@dirn)); pd=np.cross(pd,dirn)        # seen in profile, the pulp bulges a quarter turn from there 
        bend=unit(np.cross(dirn,pd))
    axes.append((dirn,bend,pd))
    for s in range(3):
        a0,b0=P0[j[s]],P0[j[s+1]]; L=np.linalg.norm(b0-a0); u=(b0-a0)/L; t=((X-a0)@u)/L
        lo,hi=((.35,.75) if s<2 else (.45,.95)); m=np.flatnonzero((dom==j[s])&(t>lo)&(t<hi)); e=X[m]@pd; c=m[np.argsort(-e)[:6]]; pads.append(c)
# the palm: skin over the finger roots and the middle, not the thumb's
palm=np.flatnonzero((dom==0)&(N0[:,2]>0.6)&(X[:,1]>0.03)&(X[:,1]<0.095))
r_=np.random.default_rng(1); sub=np.unique(np.r_[r_.choice(len(X),1500,replace=False),np.concatenate(pads),palm])
par={idx[F[f][s]]:(0 if s==0 else idx[F[f][s-1]]) for f in range(5) for s in range(4)}
def locals_(q):
    L=np.zeros((21,3))
    for f in range(1,5):
        k=(f-1)*4; dirn,bend,pd=axes[f]; j=[idx[x] for x in F[f]]
        # spread first (about the palm's side), then bend
        R=rot(pd*q[k+1])@rot(bend*q[k]); L[j[0]]=logm(R); L[j[1]]=bend*q[k+2]; L[j[2]]=bend*q[k+3]
    dirn,bend,pd=axes[0]; j=[idx[x] for x in F[0]]; k=16
    d0=unit(P0[j[1]]-P0[j[0]])
    R=rot(d0*q[k+2])@rot(pd*q[k+1])@rot(bend*q[k]); L[j[0]]=logm(R); L[j[1]]=bend*q[k+3]; L[j[2]]=bend*q[k+4]
    return L
def logm(R):
    c=np.clip((np.trace(R)-1)/2,-1,1); t=np.arccos(c); w=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])
    return w*(0.5 if t<1e-6 else t/(2*np.sin(t)))
def fk(L):
    R=[np.eye(3)]*21; P=P0.copy()
    for f in range(5):
        for s in range(4):
            i=idx[F[f][s]]; p=par[i]; R[i]=R[p]@(rot(L[i]) if L[i].any() else np.eye(3)); P[i]=P[p]+R[p]@(P0[i]-P0[p])
    return np.stack(R),P
def skin(L,s=None):
    x=X if s is None else X[s]; w=Wh if s is None else Wh[s]; R,P=fk(L)
    return np.einsum('vj,jab,vjb->va',w,R,x[:,None]-P0[None])+w@P, R, P
class Cyl:
    def __init__(s,r,up=.12,down=.12): s.r=r; s.up=up; s.down=down
    def dist(s,p,c,ax):
        o=p-c; y=o@ax; rad=np.linalg.norm(o-np.outer(y,ax),axis=1); return rad-s.r
class Ball:
    def __init__(s,r,k): s.r=r; s.k=k      # radius and half height
    def dist(s,p,c,ax):
        o=p-c; y=o@ax; rad=np.linalg.norm(o-np.outer(y,ax),axis=1); k0=np.sqrt((rad/s.r)**2+(y/s.k)**2)+1e-9; k1=np.sqrt((rad/s.r**2)**2+(y/s.k**2)**2)+1e-9; return k0*(k0-1)/k1
# Half a finger's width at its middle joint and near its tip, from the mesh. Fingers that curl come together (Kapandji: their lines meet at the wrist's thumb side), so in
# a grip each lies along the next; the model rests with them apart, which is no hand's shape round a glass.
WIDE=np.array([[9.2,7.7],[9.5,7.5],[8.7,6.7],[7.9,6.2]])*1e-3
def apart(P):
    """Air between neighbouring fingers, at the middle joint, the end joint and the tip of the shorter one: three pairs by three, in metres."""
    out=[]
    for f in range(1,4):
        a=[P[idx[x]] for x in F[f]]; b=[P[idx[x]] for x in F[f+1]]
        for k in (1,2,3):
            p=b[k]; near=min(np.linalg.norm(p-(a[i]+(a[i+1]-a[i])*np.clip((p-a[i])@(a[i+1]-a[i])/((a[i+1]-a[i])@(a[i+1]-a[i])),0,1))) for i in range(3))
            t=(k-1)/2; out.append(near-(WIDE[f-1][0]*(1-t)+WIDE[f-1][1]*t)-(WIDE[f][0]*(1-t)+WIDE[f][1]*t))
    return np.array(out).reshape(3,3)
# q: 16 finger, 5 thumb, vessel: tilt in the palm's plane, tilt out of it, centre (front, face, across)
lo=np.array([-10,-18,0,0]*4+[-45,-45,-50,0,-5]+[-5,-14,0,0,0],float); hi=np.array([90,18,105,70]*4+[45,60,50,50,60]+[50,14,0,0,0],float)
lo*=D; hi*=D; lo[23:]=[0.02,0.02,-0.05]; hi[23:]=[0.092,0.14,0.05]
def ax_of(q): 
    a=np.array([np.cos(q[21]),-np.sin(q[21]),0.]); return unit(a+FACE*np.tan(q[22]))
padw=np.array([.0,.5,1.8, 1,.8,1.6, 1,.8,1.6, 1,.8,1.4, .8,.6,1.1])
def solve(o,q0,natural,opp=140,tilt=24):
    lo,hi=globals()['lo'].copy(),globals()['hi'].copy()
    if isinstance(o,Ball): lo[25],hi[25]=-.012,.03; hi[14]=60*D; lo[16]=-30*D; lo[22],hi[22]=25*D,50*D; lo[21],hi[21]=-25*D,25*D
    soft=lambda x:np.sign(x)*(0.012*np.log1p(abs(x)/0.012))
    where={int(x):i for i,x in enumerate(sub)}; pi=[np.array([where[int(x)] for x in p]) for p in pads]; pm=np.array([where[int(x)] for x in palm])
    def res(q):
        V,R,P=skin(locals_(q),sub); ax=ax_of(q); c=np.array([q[25],q[23],q[24]]); g=o.dist(V,c,ax); out=[]
        for k,p in enumerate(pi): out.append([padw[k]*soft(g[p].min()+0.0008)*300])
        gp=np.sort(g[pm]); out.append(1.2*(gp[:25]+0.0005)*300/5)
        out.append(np.minimum(g+0.0012,0)*1000*0.6)
        ang=lambda p:np.arctan2((V[p].mean(0)-c)@np.cross(ax,FACE),(V[p].mean(0)-c)@FACE)
        t=V[pi[2]].mean(0)-c; t=unit(t-ax*(t@ax)); m=(V[pi[5]].mean(0)+V[pi[8]].mean(0))/2-c; ym=m@ax; m=unit(m-ax*ym)
        # The thumb's pad is round the near side: `opp` degrees round from where the palm touches, towards the wrist's side of the vessel.
        sd=np.cross(ax,FACE); sd=sd if sd@np.array([0,1.,0])<0 else -sd; phi=np.arctan2(t@sd,-(t@FACE)); out.append([4*max(0,opp*D-phi) if phi>-1.8 else 4*(opp*D+2)])
        # The thumb's pad faces the surface, and lies along it, no higher up the vessel than the index.
        dirn,bend,pd=axes[0]; i=idx[14]; n=R[i]@pd; out.append([1.2*(1+n@t)]); 
        yt=(V[pi[2]].mean(0)-c)@ax; yi=(V[pi[5]].mean(0)-c)@ax; out.append([150*np.clip((yt-yi)-0.008,0,None), 100*np.clip((yi-yt)-0.02,0,None)]); u=R[i]@unit(P0[idx[15]]-P0[idx[14]]); u0=R[idx[13]]@unit(P0[idx[14]]-P0[idx[13]]); out.append([4*max(0,abs(u@ax)-.35), 3*max(0,abs(u0@ax)-.6)])
        # A finger's root goes sideways up to 17 degrees while it is nearly straight and not at all at a right angle (its side ligaments tighten);
        # neighbours bend alike, no more than 28 degrees apart all told, end joints two thirds of the middle ones, and near what's natural
        fq=q[:16].reshape(4,4); tot=fq[:,0]+fq[:,2]+fq[:,3]; out.append(2.0*np.diff(fq[:,0])); out.append(2.0*np.diff(fq[:,2])); out.append(15*np.maximum(np.abs(np.diff(tot))-28*D,0)); out.append(0.8*(fq[:,3]-0.62*fq[:,2])); air=apart(P); w=0.25 if isinstance(o,Ball) else 1.; out.append(w*250*np.maximum(air-0.0010,0).ravel()); out.append(500*np.minimum(air,0).ravel()); tip=[P[idx[x]] for x in F[0][1:]]; thumb=np.linspace(tip[1],tip[2],4)
        for f in (1,2,3):
            b=[P[idx[x]] for x in F[f]]; near=min(np.linalg.norm(b[i]+(b[i+1]-b[i])*np.clip((p-b[i])@(b[i+1]-b[i])/((b[i+1]-b[i])@(b[i+1]-b[i])),0,1)-p) for i in (1,2) for p in thumb); out.append([400*min(0,near-0.0165)])
        side=0.29*np.clip(1-(fq[:,0]-0.35)/1.22,0,1); out.append(40*np.maximum(np.abs(fq[:,1])-side+0.01,0)); out.append(0.5*fq[1,1:2])
        out.append(0.35*(q[16:21]-natural[16:21])); out.append([3.0*(q[21]-tilt*D),1.0*(q[22]-(38*D if isinstance(o,Ball) else 0))]); out.append(0.10*(q[:16]-natural[:16]))
        return np.concatenate([np.ravel(x) for x in out])
    s=least_squares(res,np.clip(q0,lo+1e-4,hi-1e-4),bounds=(lo,hi),max_nfev=80,x_scale=np.where(np.arange(26)<23,.2,.01)); return s.x,s.cost
NAT=np.array([40,2,45,28, 45,0,48,30, 50,-2,48,30, 52,-6,45,28, 10,10,10,12,20, 25,0,0,0,0],float)*D
def start(r): q=NAT.copy(); q[23]=0.075; q[24]=0.022+r; q[25]=0.0; return q
def draw(q,o,size=420):
    V,R,P=skin(locals_(q)); ax=ax_of(q); c=np.array([q[25],q[23],q[24]]); im=Image.new('RGB',(size*4,size),(70,80,90)); dr=ImageDraw.Draw(im)
    # vessel mesh
    ys=np.linspace(-.075,.075,9) if isinstance(o,Cyl) else np.sin(np.linspace(-1.57,1.57,13))*o.k; e1=unit(np.cross(ax,FACE)); e2=np.cross(ax,e1); th=np.linspace(0,2*np.pi,37)
    rr=[o.r]*len(ys) if isinstance(o,Cyl) else [o.r*np.sqrt(max(0,1-(y/o.k)**2)) for y in ys]
    G=np.array([[c+ax*y+(e1*np.cos(t)+e2*np.sin(t))*r for t in th] for y,r in zip(ys,rr)]); quads=[]
    for i in range(len(ys)-1):
        for k in range(36): quads.append([G[i,k],G[i,k+1],G[i+1,k+1],G[i+1,k]])
    quads=np.array(quads)
    m=(V.mean(0)+c)/2
    for w,vd in enumerate([FACE,-FACE,np.cross(ax,FACE),-np.cross(ax,FACE)*.8-FACE*.6]):   # looking from: palm side, back, one side, thumb side
        dep=unit(vd); up=unit(ax-dep*(ax@dep)); u=np.cross(up,dep); items=[]
        t=V[T]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-15; f=n@dep>0; L=unit(dep+up*.6-u*.5)
        for k in np.flatnonzero(f): s=max(0,n[k]@L)*.75+.22; items.append((t[k].mean(0)@dep,t[k],(int(235*s),int(185*s),int(155*s))))
        for Q in quads:
            nn=np.cross(Q[1]-Q[0],Q[3]-Q[0]); nn=unit(nn+1e-12); 
            if nn@(Q.mean(0)-c)<0: nn=-nn
            if nn@dep>0: s=max(0,nn@L)*.7+.25; items.append((Q.mean(0)@dep,Q,(int(90*s),int(150*s),int(200*s))))
        for z,p,col in sorted(items,key=lambda i:i[0]): dr.polygon([(size*w+size/2+((x-m)@u)*size/.21,size/2-((x-m)@up)*size/.21) for x in p],fill=col)
    return im
def report(q,o):
    V,R,P=skin(locals_(q)); g=o.dist(V,np.array([q[25],q[23],q[24]]),ax_of(q)); t=[round(float(g[p].min()*1e3),1) for p in pads]
    print('deep %.1f mm | pads'%(-g.min()*1e3),t,'| air',np.round(apart(P)*1e3,1).tolist(),'| palm %.1f'%(np.sort(g[palm])[:10].mean()*1e3),'| q',np.round(q[:23]/D).astype(int).tolist(),np.round(q[23:]*1e3).tolist())
OPP=lambda r:float(np.interp(r,[.018,.026,.034,.042,.07],[125,105,88,72,50]))
def chain(job):
    kind,rs,q=job; out=[]
    for r in rs:
        o=Cyl(r) if kind=='cyl' else Ball(r,r*1.4583)
        if out: q=out[-1][1].copy(); q[24]+=r-out[-1][0]
        q,c=solve(o,q,q if out else NAT,opp=OPP(r),tilt=24 if kind=='cyl' else 30); out.append((r,q,c,kind))
    return out
def write(R,path):
    """Puts the grips in the tables of engine/crowd/holds.blood: radius, the fifteen joints' turns, the vessel's axis, the place on it nearest to the wrist joint (a ball: its middle)."""
    text=open(path).read().split('\n'); f=lambda x:('%.4f'%x).replace('-0.0000','0.0000')
    for name,kind in(('ROUND','cyl'),('BALL','ball')):
        rows=[]
        for r,q,c,k in R:
            if k!=kind: continue
            L=locals_(q); ax=ax_of(q); ce=np.array([q[25],q[23],q[24]]); ce=ce-ax*(ce@ax) if k=='cyl' else ce
            rows.append('    ['+', '.join(f(x) for x in [r]+[x for a in range(5) for s in range(3) for x in L[idx[F[a][s]]]]+list(ax)+list(ce))+'],')
        a=next(i for i,l in enumerate(text) if l.startswith('priv const %s_GRIPS'%name)); text[a+1:text.index(']',a)]=rows
    print('hand size %.5f (HAND_SIZE)'%np.linalg.norm(P0[idx[20]])); open(path,'w').write('\n'.join(text))
if __name__=='__main__':
    import multiprocessing as mp, time
    t0=time.time(); q=start(.030); q[16:21]=np.array([0,30,20,15,20])*D; q,c=solve(Cyl(.030),q,NAT,opp=OPP(.030)); report(q,Cyl(.03)); print('base %.1f'%c,'%.0fs'%(time.time()-t0))
    ball=q.copy(); ball[24]=.090; ball[:16]=np.array([12,0,18,8]*4)*D; ball[25]=.01; ball[22]=38*D; ball[21]=0
    with mp.get_context('spawn').Pool(3) as p: A=p.map(chain,[('cyl',[.026,.022,.018,.0145,.0115],q),('cyl',[.034,.038,.042],q),('ball',[.062,.070,.078],ball)])
    R=A[0][::-1]+[(.030,q,c,'cyl')]+A[1]+A[2]
    ims=[]
    for r,q,c,k in R:
        o=Cyl(r) if k=='cyl' else Ball(r,r*1.4583); print(k,r,'cost %.1f'%c,end=' '); report(q,o)
        if r in(.0115,.0145,.018,.030,.070): ims.append(draw(q,o))
    if args.picture:
        S=Image.new('RGB',(ims[0].width,ims[0].height*len(ims)))
        for i,m in enumerate(ims): S.paste(m,(0,i*ims[0].height))
        S.save(args.picture)
    if args.into: write(R,args.into)
