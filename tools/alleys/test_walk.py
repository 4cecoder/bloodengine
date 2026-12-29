"""Projected bare lengths between visible features, measured along each straight leg."""
from pathlib import Path
from math import sin,cos,pi
import re,struct,unittest

def baked():
    b=Path('assets/world/alleys.bin').read_bytes()
    count,n=struct.unpack_from('<II',b)
    i=53
    names=[]
    for _ in range(count):
        names.append(b[i:i+16].strip(b'\0').decode())
        i+=16
        for _ in range(3): i+=4+19*struct.unpack_from('<I',b,i)[0]
    assert len(b)==i+36*n
    for k,x,z,a,y,parent,key,length,rise in struct.iter_unpack('<IiiiiIIii',b[i:]):
        x,z=x/100,z/100
        hotel=abs(x-27)<40 and abs(z+118)<40
        if hotel: u,v,dx,dz,t=12.16,-140.75,0,0,.1937315
        elif abs(x-2681)<300 and abs(z+2329)<300: u,v,dx,dz,t=2681,-2329,57,39,-pi*5/12
        else: continue
        yield hotel,names[k],dx+(x-u)*cos(t)+(z-v)*sin(t),dz-(x-u)*sin(t)+(z-v)*cos(t),y/1000

def floor(hotel):
    rows=Path('assets/world/'+('windsor' if hotel else 'hospital')+'.txt').read_text().split('\nlevel '+('0 ' if hotel else '1 '))[1].split('\nlevel '+('1 ' if hotel else '2 '))[0]
    for l in rows.splitlines():
        if l.startswith('window '):
            x,z=map(float,l.split()[1].split(','))
            yield 'wall',x,z,float(l.split()[2].split('=')[1])
        if l.startswith('door '):
            x,z=map(float,l.split('hinge=')[1].split()[0].split(','))
            w=float(l.split('width=')[1].split()[0])
            yield 'wall',x+w/2,z,w
        if l.startswith('thing '):
            x,z=map(float,l.split('at=')[1].split()[0].split(','))
            yield 'ground',x,z,.45

def worst(a,b,features):
    end=a
    gaps=[]
    for x,w in sorted(features):
        if x+w/2<a or x-w/2>b: continue
        gaps.append((x-w/2-end,end))
        end=max(end,x+w/2)
    return max(gaps+[(b-end,end)])

class Walk(unittest.TestCase):
    def test_gaps(self):
        self.assertEqual(worst(1,10,[]),(9,1))
        self.assertEqual(worst(1,10,[(5,2)]),(4,6))
    def test_route(self):
        rows=Path('assets/scripts/walk.txt').read_text().splitlines()
        shots=set()
        legs={}
        for row in rows:
            if row.startswith('# '):
                name=row[2:]
                legs[name]=[]
            if row.startswith('at '): legs[name].append(tuple(map(float,row.split()[1:])))
            if row.startswith('shot '): shots.add(row)
        self.assertEqual(len(shots),40)
        self.assertEqual(sum(map(len,legs.values())),40)
        data=list(baked())
        for name,points in legs.items():
            hotel=name=='beach'
            vertical=name=='storm'
            axis=2 if vertical else 0
            a,b=sorted((points[0][axis],points[-1][axis]))
            mid=points[0][2-axis]
            features={'wall':[],'ground':[]}
            if name in ('waiting','cafe','service','beach'):
                for kind,x,z,w in floor(hotel):
                    if abs((x if vertical else z)-mid)<2.8:
                        if name in ('service','beach') and kind=='ground': continue
                        features[kind].append((z if vertical else x,w))
            if name not in ('waiting','cafe'):
                for site,k,x,z,h in data:
                    # The pipe centre is 36 cm out from its wall mount.
                    side=(x-.36 if k=='pipejoint' else x) if vertical else z
                    if hotel!=site or abs(side-mid)>2.75: continue
                    if (h< -1)!=(name=='storm'): continue
                    u=z if vertical else x
                    if k in ('slab','walk','paver','return','yardwall','terrace','gardenwall'): continue
                    if h<.18 and k!="pipejoint" and k not in ('bundle','grille','shutter','ivy','lamp','vent'):
                        features['ground'].append((u,.1))
                    if (h>.22 and abs((x if vertical else z)-mid)>1) or k in ('downpipe','door','shutter','trellis','flue','staff','conduit','grille','rail','pipejoint'):
                        features['wall'].append((u,.1))
            for kind,limit in [('wall',4),('ground',6)]:
                gap,at=worst(a,b,features[kind])
                print(f'{name} {kind} {gap:.2f} m at {at:.2f}')
                with self.subTest(place=name,kind=kind): self.assertLessEqual(gap,limit)
