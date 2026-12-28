"""Makes the street's scanned things from Poly Haven's models (CC0), for `be.render.ScanTree`:  things.py FOLDER_OF_GLTFS

FOLDER holds one folder a model with its 1k glTF. Out come `assets/scans/things/NAME.plant`, three levels each, and three pictures that all
of them share (`things.pic`, `things_n.pic`, `things_r.pic`), one square a material, so that a street full of things changes no texture.
A level is the scan with corners taken out where they change its shape least (meshoptimizer, MIT); corners keep their own place in the
picture, so nothing is baked anew. Leaves (materials with a cut-out) go in the plant file's leaf group, and all else in its trunk group."""
import json,math,struct,sys
from pathlib import Path
import meshoptimizer as mo
import numpy as np
from PIL import Image
from picture import spread
from plant import read_plant

CELL,PAD,COLS=512,6,6
# name: model, words that leave a part out, words one of which a part must have, turn in degrees, size, 'floor' or 'wall' (its back at z = 0)
THINGS={
    'hydrant':('fire_hydrant',['aged'],[],0,1.0,'floor'),'hydrant_old':('fire_hydrant',[],['aged'],0,1.0,'floor'),
    'cabinet':('utility_box_02',[],[],0,1.0,'wall'),'signal':('utility_box_01',[],[],0,1.0,'wall'),
    'manhole':('water_manhole_cover',[],[],0,0.92,'ground'),'ac':('exterior_aircon_unit',[],['rusted'],0,1.0,'wall'),
    'chair':('plastic_monobloc_chair_01',[],[],0,1.0,'floor'),'crate':('plastic_crate_02',[],[],0,1.0,'floor'),
    'carton':('cardboard_box_01',[],[],0,1.0,'floor'),'bin':('metal_trash_can',['rust'],[],0,1.0,'floor'),
    'sack':('trashbag',[],[],0,1.0,'floor'),'bench':('painted_wooden_bench',[],[],0,1.35,'floor'),
    'pot_low':('potted_plant_02',[],[],0,1.0,'floor'),'pot_small':('potted_plant_04',[],[],0,1.6,'floor'),'pot_clay':('planter_pot_clay',[],[],0,1.2,'floor'),
    'ball':('football',['deflated'],[],0,1.0,'floor'),'bottle':('small_lpg_tank',[],[],0,1.0,'floor'),
    'cctv':('security_camera_01',[],[],0,1.0,'floor'),'table':('outdoor_table_chair_set_01',['chair_0'],[],0,1.0,'floor'),
    'shutter':('rollershutter_door',['graffiti'],[],0,1.0,'wall'),'shutter_tagged':('rollershutter_door',[],['graffiti'],0,1.0,'wall'),
    'covered_car':('covered_car',[],[],0,1.0,'floor'),'barrier':('concrete_road_barrier_02',[],[],0,1.0,'floor'),
    'cement':('cement_bag',[],[],0,1.0,'floor'),'old_tyre':('old_tyre',[],[],0,1.0,'flat'),'ladder':('wooden_ladder',[],[],0,1.0,'floor'),
}
LEVELS=((3600,0.0012),(900,0.02),(220,0.08))

def turned(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def parts(folder,model,without,need):
    base=folder/model;g=json.loads((base/(model+'.gltf')).read_text());blob={}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];b=v['buffer']
        if b not in blob: blob[b]=(base/g['buffers'][b]['uri']).read_bytes()
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']];t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        return np.frombuffer(blob[b],t,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
    up={c:i for i,n in enumerate(g['nodes']) for c in n.get('children',[])}
    for i,n in enumerate(g['nodes']):
        name=n.get('name','')
        if 'mesh' not in n or any(w in name for w in without) or need and not any(w in name for w in need): continue
        for p in g['meshes'][n['mesh']]['primitives']:
            P,N=(acc(p['attributes'][k]).astype('f8') for k in ('POSITION','NORMAL'));at=i
            while at is not None:
                q=g['nodes'][at];R=turned(q.get('rotation',(0,0,0,1)))
                P=(P*np.array(q.get('scale',(1,1,1))))@R.T+np.array(q.get('translation',(0,0,0)));N=N@R.T;at=up.get(at)
            m=g['materials'][p['material']];pic=lambda r:base/g['images'][g['textures'][r['index']]['source']]['uri']
            pbr=m['pbrMetallicRoughness']
            yield P,N,acc(p['attributes']['TEXCOORD_0']).astype('f8'),acc(p['indices']).ravel().astype('<u4'),(pic(pbr['baseColorTexture']),pic(m['normalTexture']),pic(pbr['metallicRoughnessTexture']),m.get('alphaMode') in ('MASK','BLEND'))

def fewer(V,I,most,error):
    """At most `most` triangles, or as near as the shape allows."""
    if len(I)<=most*3: return I
    out=np.zeros(len(I),'<u4');P=V[:,:3].astype('<f4').copy(order='C')
    for e in (error,error*3,error*10):
        n=mo.simplify(out,I,P,target_index_count=most*3,target_error=e)
        if n<=most*3.6: break
    # Many small separate pieces can't lose corners that way: the coarser method lets go of what they're joined to.
    if n>most*4.5: n=mo.simplify_sloppy(out,I,P,target_index_count=most*3,target_error=1.0)
    return out[:n].copy()

def compact(V,I):
    used,ix=np.unique(I,return_inverse=True)
    return V[used],ix.astype('<u4')

def main(folder):
    folder=Path(folder);out=Path('assets/scans/things');out.mkdir(exist_ok=True)
    cells=[];report=[]
    for name,(model,without,need,turn,size,stand) in THINGS.items():
        got=list(parts(folder,model,without,need));assert got,name
        P=np.vstack([p[0] for p in got])*size
        a=math.radians(turn);R=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
        if stand=='flat': R=np.array([[1,0,0],[0,0,1],[0,-1,0]])
        P=P@R.T;lo,hi=P.min(0),P.max(0);mid=(lo+hi)/2
        shift=np.array([mid[0],-0.012 if stand=="ground" else lo[1],lo[2] if stand=='wall' else mid[2]])
        groups={'leaf':[],'trunk':[]}
        for p,n,uv,ix,mat in got:
            if mat not in cells: cells.append(mat)
            k=cells.index(mat);assert uv.min()>-0.02 and uv.max()<1.02,(name,uv.min(),uv.max())
            uv=np.clip(uv,0,1);p=p*size@R.T-shift;n=n@R.T
            groups['leaf' if mat[3] else 'trunk'].append((np.hstack([p,n,uv]),ix,k))
        levels=[]
        for most,error in LEVELS:
            level=[]
            for g in ('leaf','trunk'):
                all_=sum(len(ix) for _,ix,_ in groups[g]) or 1;V=[];I=[];at=0
                share=most*(0.6 if g=='leaf' and groups['trunk'] else 1.0 if not groups['leaf'] else 0.4)
                for v,ix,k in groups[g]:
                    v,ix=compact(*(v,fewer(v,ix,max(int(share*len(ix)/all_),12),error)))
                    if len(ix)==0: continue
                    V.append(np.hstack([v,np.full((len(v),1),k)]));I.append(ix+at);at+=len(v)
                level.append((np.vstack(V),np.concatenate(I)) if V else (np.zeros((0,9)),np.zeros(0,'<u4')))
            levels.append(level)
        report.append((name,(hi-lo).round(2).tolist(),[sum(len(i) for _,i in l)//3 for l in levels]))
        groups['levels']=levels;THINGS[name]=levels
    rows=math.ceil(len(cells)/COLS);W,H=COLS*CELL,rows*CELL
    for name,levels in THINGS.items():
        with (out/(name+'.plant')).open('wb') as f:
            f.write(b'BPLT'+struct.pack('<I',len(levels)))
            for leaf,trunk in levels:
                for kind,(v,ix) in (('leaf',leaf),('twig',(np.zeros((0,9)),np.zeros(0,'<u4'))),('trunk',trunk)):
                    o=np.zeros((len(v),12),'<f4');k=v[:,8].astype(int) if len(v) else np.zeros(0,int)
                    o[:,:3]=v[:,:3];o[:,4:7]=v[:,3:6];o[:,3]=0.25 if kind=='leaf' else 0.0;o[:,10]=1.0
                    o[:,8]=((k%COLS)*CELL+PAD+v[:,6]*(CELL-2*PAD))/W;o[:,9]=((k//COLS)*CELL+PAD+v[:,7]*(CELL-2*PAD))/H
                    f.write(struct.pack('<II',len(o),len(ix)));f.write(o.tobytes());f.write(ix.tobytes())
        assert len(read_plant(out/(name+'.plant')))==3
    for which,(file,cell) in enumerate((('things.pic',CELL),('things_n.pic',CELL//2),('things_r.pic',CELL//2))):
        pad=PAD*cell//CELL;big=np.zeros((rows*cell,COLS*cell,4),'u1');big[...,3]=255
        for k,mat in enumerate(cells):
            im=Image.open(mat[which]);inner=cell-2*pad
            rgb=np.asarray(im.convert('RGB').resize((inner,inner),Image.LANCZOS));alpha=np.full((inner,inner),255,'u1')
            if mat[3]:
                has=Image.open(mat[0])
                if 'A' in has.mode:
                    alpha=np.asarray(has.getchannel('A').resize((inner,inner),Image.LANCZOS));rgb=spread(rgb,alpha)
            t=np.pad(np.dstack([rgb,alpha]),((pad,pad),(pad,pad),(0,0)),'edge')
            y,x=k//COLS*cell,k%COLS*cell;big[y:y+cell,x:x+cell]=t
        (out/file).write_bytes(b'BPIC'+struct.pack('<III',COLS*cell,rows*cell,1 if which==0 else 0)+big.tobytes())
    for r in report: print(*r)
    print(len(cells),'materials',W,H)

if __name__=='__main__': main(sys.argv[1])
