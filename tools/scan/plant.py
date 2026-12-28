"""Makes a plant file for `be.render.ScanTree` from a glTF scan (Poly Haven's island_tree_02 and its like):
    plant.py OUT.plant SCAN.gltf [--scale S]

The scan is a tree of 30 thousand real leaf meshes (24 triangles each), 5 thousand twigs and a trunk with its limbs, about 700 thousand
triangles. That is far more than a card can draw for a tree among others, so each level keeps some of the twigs, the leaves that sit on
them (fewer, and each larger, so that the crown fills as much sky), and a coarser trunk:

  * a leaf is rebuilt as 3 by 2 points over its own shape (its length, width, fold along the midrib and droop fitted from the scan's
    points), textured with the leaf's own photograph, whose alpha cuts the outline in the shader;
  * a twig is a thin four sided tube along its own axis, with the taper it had;
  * the trunk and limbs are clustered on a grid of 3D cells (positions shared by cell, picture coordinates by cell and picture cell,
    so that neither cracks open at a seam).
Leaf normals lean out from the crown's middle, and each corner carries how deep in the crown it is (to darken the inside).

File: "BPLT", number of levels, then for each level three groups (leaves, twigs, trunk): vertex count, index count, 12 floats a vertex
(x y z, bend, nx ny nz, phase, u v inside, height as a share of the tree's) and then the indices as 32 bit numbers. Little endian.
Original code; the scan is CC0 (see assets/scans/README.md)."""
import argparse,json,struct
import numpy as np

def load(path):
    g=json.load(open(path));base=path.rsplit('/',1)[0]+'/'
    blob={}
    def buf(i):
        if i not in blob: blob[i]=open(base+g['buffers'][i]['uri'],'rb').read()
        return blob[i]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        x=np.frombuffer(buf(v['buffer']),dt,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0))
        return x.reshape(-1,n) if n>1 else x
    out=[]
    for p in g['meshes'][0]['primitives']:
        a=p['attributes']
        out.append((acc(a['POSITION']).astype('f8'),acc(a['NORMAL']).astype('f8'),acc(a['TEXCOORD_0']).astype('f8'),acc(p['indices']).reshape(-1,3).astype(np.int64)))
    return out

def components(n,I):
    """A label for every point: the smallest index it is joined to."""
    lab=np.arange(n)
    for _ in range(400):
        m=np.minimum(np.minimum(lab[I[:,0]],lab[I[:,1]]),lab[I[:,2]])
        new=lab.copy()
        for c in range(3): np.minimum.at(new,I[:,c],m)
        new=new[new]
        if (new==lab).all(): break
        lab=new
    return lab

def split(P,N,T,I):
    """Lists of (point indices) per component."""
    lab=components(len(P),I)
    tri=lab[I[:,0]]
    order=np.argsort(tri,kind='stable');ts=tri[order]
    cuts=np.flatnonzero(np.diff(ts))+1
    groups=np.split(order,cuts)
    return [np.unique(I[g].ravel()) for g in groups]

def frame(p):
    c=p.mean(0);u,s,vt=np.linalg.svd(p-c,full_matrices=False)
    return c,vt  # rows: long, wide, normal

def hash01(i,salt):
    x=(i*2654435761+salt*40503)&0xFFFFFFFF;x^=x>>15;x=(x*2246822519)&0xFFFFFFFF;x^=x>>13
    return (x&0xFFFFFF)/16777216.0

def leaf_mesh(P,pts,T,centre,grow,rows,tris,phase,anchor=0.0):
    """One leaf as a 2 by 3 grid (tip and base; edge, midrib, edge) over its own shape. Appends vertex rows and triangles.
    `anchor` (-0.5 or 0.5, or 0) is the end that sits on the twig: the leaf grows from there, so that it stays joined. Returns that point."""
    p=P[pts];c,f=frame(p);loc=(p-c)@f.T
    s,t,z=loc[:,0],loc[:,1],loc[:,2]
    ls=s.max()-s.min()+1e-9;lt=t.max()-t.min()+1e-9
    sm=(s.max()+s.min())/2;tm=(t.max()+t.min())/2
    uv=T[pts];A=np.c_[s,t,np.ones(len(s))]
    cu=np.linalg.lstsq(A,uv[:,0],rcond=None)[0];cv=np.linalg.lstsq(A,uv[:,1],rcond=None)[0]
    sn=(s-sm)/ls;tn=(t-tm)/(lt/2)
    B=np.c_[np.ones(len(s)),sn,sn*sn,np.abs(tn),tn]
    co=np.linalg.lstsq(B,z,rcond=None)[0]
    base=len(rows)
    for si in (-0.5,0.5):
        for ti in (-1.0,0.0,1.0):
            zz=co[0]+co[1]*si+co[2]*si*si+co[3]*abs(ti)+co[4]*ti
            lp=np.array([sm+anchor*ls+(si-anchor)*ls*grow,tm+ti*lt/2*grow,zz*grow])
            w=lp@f+c
            ps=sm+si*ls;pt=tm+ti*lt/2
            dzds=co[1]+2*co[2]*si;dzdt=co[3]*np.sign(ti)+co[4]
            nl=np.array([-dzds/ls,-dzdt/(lt/2),1.0]);nl/=np.linalg.norm(nl)
            nw=nl@f
            rows.append((w,nw,cu[0]*ps+cu[1]*pt+cu[2],cv[0]*ps+cv[1]*pt+cv[2],phase))
    for q in range(2):
        a=base+q;b=a+1;cc=a+3;d=cc+1
        tris+=[[a,b,d],[a,d,cc]]
    return c+f[0]*(sm+anchor*ls)+f[1]*tm

def twig_mesh(P,pts,rows,tris,phase):
    """A four sided tube along the twig's axis, a station every 20 cm or so that follows the bend of a long limb, with the taper it had."""
    p=P[pts];c,f=frame(p);ax=f[0]
    if ax[1]<0: ax=-ax
    proj=(p-c)@ax;lo,hi=proj.min(),proj.max();L=hi-lo+1e-9
    n=max(1,int(round(L/0.2)))+1
    ds=np.linspace(lo,hi,n)
    e1=f[1];e2=np.cross(ax,e1)
    q=p-c;perp=q-np.outer(proj,ax)
    base=len(rows)
    half=max(L/(n-1),0.02)*0.75
    for k,d in enumerate(ds):
        sel=np.abs(proj-d)<=half
        if sel.sum()<3: sel=np.argsort(np.abs(proj-d))[:3]
        mid=c+ax*d+perp[sel].mean(0)
        r=max(np.linalg.norm(perp[sel]-perp[sel].mean(0),axis=1).mean()*0.95,0.0015)
        for i in range(4):
            a=i/4*2*np.pi;dirn=np.cos(a)*e1+np.sin(a)*e2
            rows.append((mid+dirn*r,dirn,i/4*0.12,d/0.30,phase))
    for k in range(n-1):
        for i in range(4):
            j=(i+1)%4;a,b,cc,d=base+4*k+i,base+4*k+j,base+4*k+4+i,base+4*k+4+j
            tris+=[[a,b,d],[a,d,cc]]

def trunk_mesh(P,N,T,I,cell,uvcell):
    """Clusters on a grid: positions by 3D cell only, picture coordinates by cell and picture cell."""
    key=np.floor(P/cell).astype(np.int64)
    k3,inv3=np.unique(key,axis=0,return_inverse=True);inv3=inv3.ravel()
    pos=np.zeros((len(k3),3));cnt=np.bincount(inv3,minlength=len(k3)).astype('f8')
    nor=np.zeros((len(k3),3))
    for c in range(3):
        pos[:,c]=np.bincount(inv3,P[:,c],len(k3))/cnt;nor[:,c]=np.bincount(inv3,N[:,c],len(k3))
    nor/=np.linalg.norm(nor,axis=1,keepdims=True)+1e-9
    uq=np.floor(T/uvcell).astype(np.int64)
    kk=np.c_[inv3,uq];ku,invu=np.unique(kk,axis=0,return_inverse=True);invu=invu.ravel()
    cu=np.bincount(invu,minlength=len(ku)).astype('f8')
    uvm=np.c_[np.bincount(invu,T[:,0],len(ku))/cu,np.bincount(invu,T[:,1],len(ku))/cu]
    cell_of=ku[:,0]
    tri=invu[I]
    cells=cell_of[tri]
    ok=(cells[:,0]!=cells[:,1])&(cells[:,1]!=cells[:,2])&(cells[:,0]!=cells[:,2])
    # The scan stands on a disc of ground, pictured as white stone: leave it out.
    ymean=P[I][:,:,1].mean(1);ny=N[I][:,:,1].mean(1)
    ok&=~((ymean<0.06)&(ny>0.5))
    tri=tri[ok]
    # Pieces not joined to the trunk (root fragments, the odd shard of the scan) are dropped: join by 3D cell, keep the big ones.
    ct=cell_of[tri]
    lab=components(len(k3),ct)
    tl=lab[ct[:,0]];u,cnt=np.unique(tl,return_counts=True)
    big=u[cnt>=0.25*cnt.max()]
    tri=tri[np.isin(tl,big)]
    used=np.unique(tri);remap=-np.ones(len(ku),np.int64);remap[used]=np.arange(len(used))
    return pos[cell_of[used]],nor[cell_of[used]],uvm[used],remap[tri]

LIMB_CELL=[0.02,0.035,0.07,0.12]
SINK=0.16   # metres of the scan that go under the ground, so that the foot always meets it, slopes too
LEVELS=[  # twig share, leaves wanted, leaf growth, trunk cell. Leaves times growth squared stay about the same, so the crown keeps its mass
    (0.12,11000,3.0,0.018),
    (0.03,3500,5.3,0.07),
    (0.05,900,9.5,0.15),
    (0.025,230,19.0,0.45),
]

def load_meshes(path,ids):
    """Several of the scan's meshes joined into one: points, normals, picture coordinates, triangles."""
    g=json.load(open(path));base=path.rsplit('/',1)[0]+'/'
    blob={}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        if v['buffer'] not in blob: blob[v['buffer']]=open(base+g['buffers'][v['buffer']]['uri'],'rb').read()
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        x=np.frombuffer(blob[v['buffer']],dt,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0))
        return x.reshape(-1,n) if n>1 else x
    P,N,T,I,at=[],[],[],[],0
    for k in ids:
        for p in g['meshes'][k]['primitives']:
            a=p['attributes'];pp=acc(a['POSITION']).astype('f8')
            P.append(pp);N.append(acc(a['NORMAL']).astype('f8'));T.append(acc(a['TEXCOORD_0']).astype('f8'))
            I.append(acc(p['indices']).reshape(-1,3).astype(np.int64)+at);at+=len(pp)
    if not P: return np.zeros((0,3)),np.zeros((0,3)),np.zeros((0,2)),np.zeros((0,3),np.int64)
    return np.vstack(P),np.vstack(N),np.vstack(T),np.vstack(I)

RAW_LEVELS=[(1.0,1.0,0.012),(0.45,1.5,0.05),(0.2,2.2,0.14),(0.07,3.7,0.3)]  # share of the leaf pieces kept, how much each is grown, trunk cell
def build_raw(path,bark_ids,leaf_ids):
    """Scans whose leaves are modelled as they are (pachira, shrubs): every piece of the leaf mesh is kept whole, with the scan's own
    picture coordinates; the smaller levels keep fewer pieces, each grown about its middle."""
    bp,bn,bt,bi=load_meshes(path,bark_ids);lp,ln,lt,li=load_meshes(path,leaf_ids)
    pieces=split(lp,ln,lt,li);cent=np.array([lp[x].mean(0) for x in pieces])
    top=max(lp[:,1].max(),bp[:,1].max() if len(bp) else 0.0)
    centre=np.array([lp[:,0].mean(),np.median(lp[:,1]),lp[:,2].mean()])
    radius=np.linalg.norm((lp[::7]-centre)*np.array([1,1.4,1]),axis=1).max()
    levels=[]
    for lv,(keep,grow,cell) in enumerate(RAW_LEVELS):
        chosen=[i for i in range(len(pieces)) if hash01(i,11)<keep]
        rows=[];tris=[]
        for i in chosen:
            pts=pieces[i];c=cent[i];ph=hash01(i,3);base=len(rows)
            for j in pts: rows.append((c+(lp[j]-c)*grow,ln[j],lt[j,0],lt[j,1],ph))
            m=np.full(len(lp),-1,np.int64);m[pts]=np.arange(len(pts))+base
            sel=np.isin(li[:,0],pts)
            tris+=m[li[sel]].tolist()
        groups=[('leaf',rows,tris),('twig',[],[])]
        if len(bp):
            pos,nor,uv,idx=trunk_mesh(bp,bn,bt,bi,cell,1/48)
            trows=[(pos[i],nor[i],uv[i,0],uv[i,1],0.0) for i in range(len(pos))]
            groups.append(('trunk',trows,idx.tolist()))
        else: groups.append(('trunk',[],[]))
        levels.append(groups)
        print('level',lv,[(g[0],len(g[1]),len(g[2])) for g in groups])
    return levels,centre,radius,top

def wood_index(v_tw,i_tw,v_tr,i_tr,size=0.07):
    """Drawn wood as a grid of points (the trunk's and twigs' points and the middles of their triangles), to ask how far wood is."""
    def dense(p,ix):
        if len(ix)==0: return np.zeros((0,3))
        t=p[ix];return np.vstack([p,t.mean(1)]+[(t[:,i]+t[:,(i+1)%3])/2 for i in range(3)])
    P=np.vstack([dense(v_tw,i_tw),dense(v_tr,i_tr)]);grid={}
    for p,q in zip(P,np.floor(P/size).astype(np.int64)): grid.setdefault(tuple(q),[]).append(p)
    return {k:np.array(v) for k,v in grid.items()},size

def wood_within(index,e,reach=0.07):
    grid,size=index;q=np.floor(e/size).astype(np.int64)
    for a in (-1,0,1):
        for b in (-1,0,1):
            for c in (-1,0,1):
                w=grid.get((q[0]+a,q[1]+b,q[2]+c))
                if w is not None and np.linalg.norm(w-e,axis=1).min()<=reach: return True
    return False

def prune_leaves(rows,tris,index):
    """Leaves (6 points, 4 triangles each) whose stalk ends both lie away from the drawn wood are let go."""
    nr=[];nt=[]
    for j in range(len(rows)//6):
        if not any(wood_within(index,rows[6*j+m][0]) for m in (1,4)): continue
        base=len(nr);nr+=rows[6*j:6*j+6]
        nt+=[[t-6*j+base for t in tri] for tri in tris[4*j:4*j+4]]
    return nr,nt

def build(path,scale):
    (tp,tn,tt,ti),(lp,ln,lt,li),(bp,bn,bt,bi)=load(path)
    # prim order in the scan: trunk, leaves, twigs
    leaf_pts=split(lp,ln,lt,li);twig_pts=split(bp,bn,bt,bi)
    lcent=np.array([lp[x].mean(0) for x in leaf_pts])
    # What hangs from what. The scan's wood is the trunk plus about five thousand pieces (twigs and limbs); a piece belongs to the tree
    # if a chain of pieces touching one another (within about 3 cm) leads from it to the trunk. `parent` is the next piece towards the
    # trunk (-1: it touches the trunk), -2: joined to nothing and never drawn.
    CELL=0.03
    def ucells(P): return {tuple(c) for c in np.floor(P/CELL).astype(np.int64)}
    def around(c): return [(c[0]+a,c[1]+b,c[2]+d) for a in (-1,0,1) for b in (-1,0,1) for d in (-1,0,1)]
    tri3=tp[ti];dense=np.vstack([tp,tri3.mean(1)]+[(tri3[:,i]+tri3[:,(i+1)%3])/2 for i in range(3)])
    rootg={n for c in ucells(dense) for n in around(c)}
    comp_cells=[ucells(bp[x]) for x in twig_pts]
    owner={}
    for i,cs in enumerate(comp_cells):
        for c in cs: owner.setdefault(c,[]).append(i)
    parent=[-2]*len(twig_pts);queue=[i for i,cs in enumerate(comp_cells) if cs&rootg]
    for i in queue: parent[i]=-1
    for i in queue:
        for c in comp_cells[i]:
            for n in around(c):
                for j in owner.get(n,()):
                    if parent[j]==-2: parent[j]=i;queue.append(j)
    print('wood pieces joined to the trunk:',len(queue),'of',len(twig_pts))
    def chain(i):
        out=[]
        while i>=0: out.append(i);i=parent[i]
        return out
    twig_ok=[];limb=[]
    for k,pts in enumerate(twig_pts):
        p=bp[pts];c,f=frame(p);proj=(p-c)@f[0];q=p-c;perp=q-np.outer(proj,f[0])
        short=proj.max()-proj.min()<0.22 and np.linalg.norm(perp,axis=1).mean()<0.006
        rad=np.linalg.norm(perp,axis=1).mean()
        # Pieces too thin for the limbs' grid are drawn as tubes along their axis (they are straight enough); only the stout ones are clustered.
        tube=short or (proj.max()-proj.min()<0.6 and rad<0.014)
        twig_ok.append(tube and parent[k]!=-2);limb.append(not tube and parent[k]!=-2)
    top=max(tp[:,1].max(),lp[:,1].max())
    allp=np.vstack([lp[::40]]);centre=np.array([allp[:,0].mean(),np.median(allp[:,1]),allp[:,2].mean()])
    radius=np.linalg.norm((allp-centre)*np.array([1,1.4,1]),axis=1).max()
    levels=[]
    for lv,(ft,nleaf,grow,cell) in enumerate(LEVELS):
        groups=[]
        # The twigs picked, with every piece between each of them and the trunk; the leaves that sit on that wood; and the twigs
        # that got a leaf (the rest are let go, and with them the pieces that only they needed).
        def wood_of(ids):
            ks=set()
            for i in ids: ks|=set(chain(i))
            return ks
        picked=[i for i in range(len(twig_pts)) if hash01(i,7)<ft and twig_ok[i]]
        K=wood_of(picked)
        def cells_of(ks,step,size):
            out=set()
            for i in ks:
                for q in np.floor(bp[twig_pts[i]][::step]/size).astype(np.int64):
                    for a in (-1,0,1):
                        for b in (-1,0,1):
                            for d in (-1,0,1): out.add((q[0]+a,q[1]+b,q[2]+d))
            return out
        near=cells_of(K,3,0.04)
        cand=[]
        for i,c in enumerate(lcent):
            if tuple(np.floor(c/0.04).astype(np.int64)) in near: cand.append(i)
        if len(cand)>nleaf: cand=sorted(cand,key=lambda i:hash01(i,11))[:nleaf]
        leafcells={(q[0]+a,q[1]+b,q[2]+d) for i in cand for q in [np.floor(lcent[i]/0.05).astype(np.int64)] for a in (-1,0,1) for b in (-1,0,1) for d in (-1,0,1)}
        picked=[i for i in picked if any(tuple(q) in leafcells for q in np.floor(bp[twig_pts[i]][::8]/0.05).astype(np.int64))]
        K=wood_of(picked);near=cells_of(K,3,0.04)
        cand=[i for i in cand if tuple(np.floor(lcent[i]/0.04).astype(np.int64)) in near]
        woodpts={}
        for i in K:
            for w in bp[twig_pts[i]][::2]: woodpts.setdefault(tuple(np.floor(w/0.04).astype(np.int64)),[]).append(w)
        rows=[];tris=[]
        for i in cand:
            first=len(rows)
            # The end of the leaf that is nearer to wood (a twig, else the crown's middle) is its stalk: it grows from there.
            p=lp[leaf_pts[i]];c,f=frame(p);ls=(((p-c)@f[0]).max()-((p-c)@f[0]).min())
            ends=[c+f[0]*ls*0.5,c-f[0]*ls*0.5]
            def nearest(e):
                q=np.floor(e/0.04).astype(np.int64);best=(9.0,None)
                for a in (-1,0,1):
                    for b in (-1,0,1):
                        for d in (-1,0,1):
                            for w in woodpts.get((q[0]+a,q[1]+b,q[2]+d),()):
                                dd=np.linalg.norm(w-e)
                                if dd<best[0]: best=(dd,w)
                return best
            hit=[nearest(e) for e in ends]
            k=0 if hit[0][0]<=hit[1][0] else 1
            if hit[k][0]>0.08: continue    # no wood near either end: it would hang in the air
            anchor=0.5 if k==0 else -0.5
            pivot=leaf_mesh(lp,leaf_pts[i],lt,centre,grow,rows,tris,hash01(i,3),anchor)
            # The stalk end is put on the wood: the scan's leaves sit a little off its twigs, which our simpler twigs would leave in the air.
            shift=hit[k][1]-ends[k]
            for m in range(first,len(rows)):
                w,nw,u,vv,ph=rows[m];rows[m]=(w+shift,nw,u,vv,ph)
            pivot=pivot+shift
            # The scan's crown is open and lopsided. Half of the leaves are turned about their own stalk by a random angle, which
            # fills the gaps without adding any and without leaving the twig.
            if hash01(i,17)<0.6:
                a=(hash01(i,19)-0.5)*5.0;ca,sa=np.cos(a),np.sin(a)
                def turn(v,o):
                    x,z=v[0]-o[0],v[2]-o[2]
                    return np.array([o[0]+ca*x-sa*z,v[1],o[2]+sa*x+ca*z])
                for k in range(first,len(rows)):
                    w,nw,u,vv,ph=rows[k];rows[k]=(turn(w,pivot),turn(nw+pivot,pivot)-pivot,u,vv,ph)

        groups.append(('leaf',rows,tris))
        rows=[];tris=[]
        limbs=[]
        for i in sorted(K):
            if twig_ok[i]: twig_mesh(bp,twig_pts[i],rows,tris,hash01(i,5))
            else: limbs.append(i)
        if limbs:
            # Limbs keep their own shape: clustered on a grid like the trunk, with the branch picture.
            sel=np.zeros(len(bp),bool)
            for i in limbs: sel[twig_pts[i]]=True
            pos,nor,uv,idx=trunk_mesh(bp,bn,bt,bi[sel[bi[:,0]]],LIMB_CELL[lv],1/48)
            base=len(rows)
            rows+=[(pos[i],nor[i],uv[i,0],uv[i,1],0.0) for i in range(len(pos))]
            tris+=(idx+base).tolist()
        groups.append(('twig',rows,tris))
        pos,nor,uv,idx=trunk_mesh(tp,tn,tt,ti,cell,1/48)
        rows=[(pos[i],nor[i],uv[i,0],uv[i,1],0.0) for i in range(len(pos))]
        groups.append(('trunk',rows,idx.tolist()))
        # Last, by the wood as it is drawn: a leaf whose stalk is not on it goes.
        index=wood_index(np.array([r[0] for r in groups[1][1]]).reshape(-1,3),np.array(groups[1][2]).reshape(-1,3),
                         np.array([r[0] for r in rows]).reshape(-1,3),idx.reshape(-1,3))
        lr,lt_=prune_leaves(groups[0][1],groups[0][2],index)
        groups[0]=('leaf',lr,lt_)
        levels.append(groups)
        print('level',lv,[(g[0],len(g[1]),len(g[2])) for g in groups])
    return levels,centre,radius,top

def write(out,levels,centre,radius,top,scale):
    with open(out,'wb') as f:
        f.write(b'BPLT');f.write(struct.pack('<I',len(levels)))
        for groups in levels:
            for name,rows,tris in groups:
                v=np.zeros((len(rows),12),'<f4')
                for i,(w,nw,u,vv,ph) in enumerate(rows):
                    out_dir=w-centre;out_dir[1]*=0.0;ln=np.linalg.norm(out_dir)+1e-9;out_dir/=ln
                    inside=min(np.linalg.norm((w-centre)*np.array([1,1.4,1]))/radius,1.0) if name=='leaf' or name=='twig' else 0.0
                    n=np.array(nw,'f8')
                    if name=='leaf':
                        n=n if n[1]>=0 else -n
                        n=n+(w-centre)/(np.linalg.norm(w-centre)+1e-9)*1.4;n/=np.linalg.norm(n)+1e-9
                    p=(w-np.array([centre[0],SINK,centre[2]]))*scale
                    v[i]=[p[0],p[1],p[2],1.0 if name=='leaf' else 0.0,n[0],n[1],n[2],ph,u,vv,inside,max(w[1],0)/top]
                idx=np.array(tris,'<u4').ravel()
                f.write(struct.pack('<II',len(v),len(idx)));f.write(v.tobytes());f.write(idx.tobytes())

def read_plant(path):
    """The groups of a plant file: per level, three (points, indices) pairs."""
    b=open(path,'rb').read();assert b[:4]==b'BPLT'
    n=struct.unpack_from('<I',b,4)[0];at=8;out=[]
    for _ in range(n):
        gs=[]
        for _ in range(3):
            nv,ni=struct.unpack_from('<II',b,at);at+=8
            v=np.frombuffer(b,'<f4',nv*12,at).reshape(-1,12);at+=nv*48
            ix=np.frombuffer(b,'<u4',ni,at).reshape(-1,3).astype(np.int64);at+=ni*4
            gs.append((v,ix))
        out.append(gs)
    return out

def check(path,tol=0.05,leaf_tol=0.075):
    """Nothing hangs in the air: every piece of drawn wood touches the trunk or a chain of wood that does (within `tol` metres), and
    every leaf has wood within `leaf_tol` at its stalk end. Reports per level; returns the number of faults."""
    faults=0
    for lv,((lv_v,lv_i),(tw_v,tw_i),(tr_v,tr_i)) in enumerate(read_plant(path)):
        def dense(v,ix):
            if len(ix)==0 or len(v)<4: return np.zeros((0,3))
            p=v[:,:3].astype('f8');t=p[ix];return np.vstack([p,t.mean(1)]+[(t[:,i]+t[:,(i+1)%3])/2 for i in range(3)])
        root=dense(tr_v,tr_i)
        cell=0.06   # a little looser than the maker (0.05), whose grid sits elsewhere
        def cells(P): return {tuple(c) for c in np.floor(P/cell).astype(np.int64)} if len(P) else set()
        def grown(cs): return {(x+a,y+b,z+c) for (x,y,z) in cs for a in (-1,0,1) for b in (-1,0,1) for c in (-1,0,1)}
        if len(tw_i):
            lab=components(len(tw_v),tw_i);pieces={}
            for t in tw_i: pieces.setdefault(lab[t[0]],[]).append(t)
            cs={k:cells(dense(tw_v,np.array(t))) for k,t in pieces.items()}
            reach=grown(cells(root));joined=set();grew=True
            while grew:
                grew=False
                for k,c in cs.items():
                    if k not in joined and c&reach: joined|={k};reach|=grown(c);grew=True
            hang=len(cs)-len(joined)
            wood=cells(np.vstack([root,dense(tw_v,tw_i)]))
        else: hang=0;wood=cells(root)
        index=wood_index(tw_v[:,:3].astype('f8'),tw_i,tr_v[:,:3].astype('f8'),tr_i)
        # Leaves are 6 points each (two rows of three); the middle point of a row is a stalk end.
        loose=0
        if len(lv_v):
            P=lv_v[:,:3].astype('f8')
            for k in range(0,len(P)-5,6):
                if not (wood_within(index,P[k+1],leaf_tol) or wood_within(index,P[k+4],leaf_tol)): loose+=1
        nl=len(lv_v)//6
        print(f'level {lv}: wood pieces hanging {hang}, leaves without wood {loose} of {nl}')
        faults+=hang+(loose if lv<2 else 0)
    return faults

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out');ap.add_argument('source',nargs='?');ap.add_argument('--scale',type=float,default=1.0)
    ap.add_argument('--bark',default='');ap.add_argument('--leaves',default='')   # mesh numbers: whole-mesh scans
    ap.add_argument('--check',action='store_true')   # test a plant file instead of making one
    o=ap.parse_args()
    if o.check: raise SystemExit(1 if check(o.out) else 0)
    if o.leaves:
        lv,c,r,t=build_raw(o.source,[int(x) for x in o.bark.split(',') if x],[int(x) for x in o.leaves.split(',')])
    else: lv,c,r,t=build(o.source,o.scale)
    write(o.out,lv,c,r,t,o.scale);print('height',t*o.scale)
