"""Offline layout in metres. All footprints face +x before rotation.
Sources and exceptions are in docs/game/HOSPITAL.md.
"""
from math import hypot
from collections import deque

# Conservative bounds of the complete assemblies, including loose items.
SIZE = dict(waste_bin=(.46,.46), wall_clock=(.09,.48), ward_directory=(.08,1.18),
            belongings=(.71,2.22), welcome=(1.14,3.68), supply_cart=(.57,1.03), plant=(.96,.96), bed=(2.18, 1.0), chair=(.54, .55), desk=(.78, 1.52), shelf=(.43, 1.25),
            seat=(.7, .72), sink=(.61, .66), toilet=(.8, .43), basins=(.5, 1.21),
            operating_table=(2.04, 1.6), trolley=(.55, .83), cabinet=(.56, .84),
            scanner=(3.44, 2.14), couch=(1.9, .72), monitor=(.47, .48), drip=(.57, .57),
            dining=(2.34, 1.57), breakfast=(2.34, 1.57), servery=(.94, 2.72),
            hotplate=(.79, 1.88), lab_bench=(.79, 1.88), dispensary=(.79, 1.88),
            chiller=(.88, 1.3), air_handler=(1.36, 2.12), rehab=(2.04, .91),
            ward_locker=(.55, 1.34), linen=(.65, 1.24), service=(.15, .76), board=(.06, .84),
            wayfinder=(.12, 1.02), scrub=(.79, 1.88), visitor=(.71, 2.22), compact_sink=(.45,.52))
BEDS = {'patient','icu','treatment','recovery','prep','oncall'}
EXEMPT = {'shaft','void','lift','stairs','street','terrace','ambulance_bay'}
THEATRE = {'theatre','trauma','cath'}
SCAN = {'ct','mri','xray'}
OFFICE = {'consult','office','staff','control','reception','station'}
LOUNGE = {'waiting','lobby','lounge','chapel','ambulance_hall'}
STOCK = {'store','supplies','shop','clean','medicines','dirty'}
RECIPES = {'kitchen':('hotplate','sink','chiller','servery'), 'lab':('lab_bench','sink','shelf'),
           'pharmacy':('dispensary','shelf','cabinet'), 'plant':('air_handler','cabinet'),
           'laundry':('linen','sink','chiller'), 'changing':('ward_locker','bench'),
           'closet':('ward_locker',), 'gym':('rehab','bench'), 'toilet':('basins',)}
SIZE['bench'] = (.55,1.83)


def box(t):
    k,x,z,h = t
    if k == 'stall':
        return (x-.735,z-1.21,x+.735,z+.42)
    a,b = SIZE[k]
    if h%180: a,b = b,a
    return x-a/2,z-b/2,x+a/2,z+b/2


def inflate(b,r):
    return b[0]-r,b[1]-r,b[2]+r,b[3]+r


def touches(a,b):
    return min(a[2],b[2]) > max(a[0],b[0])+1e-6 and min(a[3],b[3]) > max(a[1],b[1])+1e-6


def distance(b,x,z):
    return hypot(max(0,b[0]-x,x-b[2]), max(0,b[1]-z,z-b[3]))


def span(a,b,pitch):
    n = int((b-a)/pitch)+1
    for i in range(max(0,n)):
        yield (a+b)/2 + pitch*(i-(n-1)/2)


class Room:
    def __init__(self, level, name, plan, seed):
        walls, doors, windows, links = plan
        self.name = name
        self.kind,x,z,u,v = level.rooms[name]
        self.bounds = x,z,u,v
        self.child = level.rooms.get(name+'_bath', (None,))[1:]
        self.wide = set()
        self.items, self.keep, self.entries, self.faces = [], [], [], []
        self.turn = None
        self.seed = (seed+sum((i+1)*ord(c) for i,c in enumerate(name)))%997
        self.skip = set()
        for a,b,axis,q,lo,w in doors + [(a,b,axis,q,c-.45,.9) for a,b,axis,q,c in links]:
            if name not in (a,b): continue
            vertical = axis=='x'
            c = lo+w/2
            # Entries to a nested bathroom are on an internal boundary.
            start,end = (x,u) if vertical else (z,v)
            sign = 1 if abs(q-start)<.01 else -1
            if start+.01<q<end-.01:
                sign = -1 if abs(q-self.child[0 if vertical else 1])<.01 else 1
            else:
                self.skip.add((0 if sign>0 else 180) if vertical else (90 if sign>0 else 270))
            depth = 1.22 if self.kind=='bath' else 1.525
            i,j = sorted([q,q+sign*depth])
            margin = .08 if self.kind=='bath' else .18
            left,right = lo-margin,lo+w+(.455 if w<=1.2 and self.kind!='bath' else margin)
            self.keep.append((i,left,j,right) if vertical else (left,i,right,j))
            self.entries.append((q+sign*.52,c) if vertical else (c,q+sign*.52))
            assert x < self.entries[-1][0] < u and z < self.entries[-1][1] < v, (name,self.entries[-1])
        # Only mount accessories on real wall spans, subtracting glazing.
        for axis,q,lo,hi,height,thick in walls:
            if height<2.2: continue
            vertical = axis=='x'
            start,end,a,b = (x,u,z,v) if vertical else (z,v,x,u)
            if q not in (start,end): continue
            lo,hi = max(a,lo),min(b,hi)
            if hi-lo<.98: continue
            h = (0 if vertical else 90) + (180 if q==end else 0)
            for c in span(lo+.49,hi-.49,1.16):
                if any(ax==axis and p==q and abs(c-wc)<.61+width/2 for ax,p,wc,width,_,_ in windows): continue
                self.faces.append((vertical,q,c,h,thick/2))
                if min(c-lo,hi-c)>=.6: self.wide.add(self.faces[-1])
        self.obstacles = [inflate(self.child,.105)] if self.child else []

    def free(self,t):
        b = box(t)
        x,z,u,v = self.bounds
        edge = .105 if self.kind=='bath' else .18
        if t[0] in ('board','service','wall_clock','ward_directory','compact_sink','basins'): edge = .07
        if min(b[0]-x,b[1]-z,u-b[2],v-b[3]) < edge-1e-5: return False
        if any(touches(b,o) for o in self.keep+self.obstacles): return False
        if self.turn and distance(b,*self.turn)<.763: return False
        return True

    def put(self,k,x,z,h=0):
        t = k,round(x,2),round(z,2),h
        if not self.free(t): return False
        self.items.append(t)
        self.obstacles.append(inflate(box(t),.025))
        return True

    def reserve_turn(self):
        x,z,u,v = self.bounds
        options = [(min(u-.9,max(x+.9,a)),min(v-.9,max(z+.9,b))) for a,b in self.entries]
        options += [((x+u)/2,(z+v)/2)]
        options += [(i,j) for i in (x+.9,u-.9) for j in (z+.9,v-.9)]
        for a,b in options:
            if min(a-x,b-z,u-a,v-b)>=.86 and all(distance(box(t),a,b)>.763 for t in self.items) and (not self.child or distance(self.child,a,b)>.87):
                self.turn = a,b
                return
        raise AssertionError(('turn',self.name,self.items))

    def edge(self,k,limit=1):
        x,z,u,v = self.bounds
        a,b = SIZE[k]
        sides = (90,270,0,180) if self.seed%2 or k not in ('chair','trolley','cabinet') else (270,90,180,0)
        for h in sides:
            for c in span((x if h%180 else z)+b/2+.24,(u if h%180 else v)-b/2-.24,b+.22):
                # A counter with a mirror over it stands against the wall.
                gap = .07 if k=='basins' else .21
                q = {0:x+a/2+gap,180:u-a/2-gap,90:z+a/2+gap,270:v-a/2-gap}[h]
                px,pz = (c,q) if h%180 else (q,c)
                if self.put(k,px,pz,h):
                    limit -= 1
                    if limit==0: return

    def mount(self,k):
        for vertical,q,c,h,wall in self.faces:
            p = q+(1 if h<180 else -1)*(wall+SIZE[k][0]/2+.009)
            px,pz = (p,c) if vertical else (c,p)
            if self.put(k,px,pz,h): return

    def visitor_route(self):
        x,z,u,v = self.bounds
        k = self.kind
        if k=='lobby':
            # Two clear approaches to the lift passages flank the information island.
            self.put('welcome',57,67,90)
            for a in (54.6,59.4):
                self.put('plant',a,67)
                self.put('plant',a,75.4)
            for a in (36,41,73,78):
                for b in (64,69,74):
                    self.put('belongings' if b==69 else 'visitor',a,b,90 if b!=74 else 270)
                self.put('plant',a+1.6,69)
            for a in (49,65): self.put('waste_bin',a,76)
        if k not in ('corridor','waiting','lobby','cafe','toilet','ambulance_hall','reception'): return
        long_x = u-x>=v-z
        start,end = (x,u) if long_x else (z,v)
        length = end-start
        if k!='toilet':
            for j in range(max(1,round(length/9))):
                target = start+length*(j+.5)/max(1,round(length/9))
                item = ('wall_clock','board','ward_directory','board')[j%4]
                def delta(face):
                    vertical,q,c,h,wall = face
                    return abs((q if vertical==long_x else c)-target)
                for face in sorted(self.faces,key=delta):
                    if delta(face)>5 and j: break
                    if item=='ward_directory' and face not in self.wide: continue
                    vertical,q,c,h,wall = face
                    p = q+(1 if h<180 else -1)*(wall+SIZE[item][0]/2+.009)
                    px,pz = (p,c) if vertical else (c,p)
                    if self.put(item,px,pz,h): break
        if k=='corridor' and min(u-x,v-z)>=2.5 and length>12:
            for j,a in enumerate(span(start+4,end-4,14)):
                for offset in (0,1,-1,2,-2,3,-3):
                    pos = a+offset
                    kind = 'waste_bin' if j%3==0 else 'supply_cart'
                    px,pz = (pos,z+.52) if long_x else (x+.52,pos)
                    if self.put(kind,px,pz,90 if long_x else 0): break
        if not any(t[0]=='waste_bin' for t in self.items): self.edge('waste_bin')
        if k in ('cafe','waiting','lobby','reception'): self.edge('supply_cart')

    def furnish(self):
        k = self.kind
        x,z,u,v = self.bounds
        cx,cz = (x+u)/2,(z+v)/2
        if k in BEDS:
            if self.child:
                flip = self.child[0]==x
                assert self.put('bed',u-1.31 if flip else x+1.31,z+2 if self.child[1]>z else v-2,180 if flip else 0)
            else:
                choices = [(cx,z+1.31,90),(cx,v-1.31,270),(x+1.31,cz,0),(u-1.31,cz,180)]
                choices += [(a,b,h) for a in (x+1.56,u-1.56) for b,h in ((z+1.31,90),(v-1.31,270))]
                assert any(self.put('bed',a,b,h) for a,b,h in choices if h not in self.skip), self.name
            a,b,c,d = box(self.items[0])
            # Keep the long sides clear of fixed cupboards and chairs.
            self.obstacles.append((a,b-1.3,c,d+1.3) if self.items[0][3]%180==0 else (a-1.3,b,c+1.3,d))
        if k in THEATRE: assert self.put('operating_table',cx,cz),self.name
        if k in SCAN: assert self.put('scanner',cx,cz,90),self.name
        if k=='bath':
            left = 0 not in self.skip
            a = x+.375 if left else u-.375
            assert self.put('toilet',a,z+.525,90),self.name
            # The mirror's back is 217 mm behind the middle: it sits on the tiles.
            assert self.put('compact_sink',a,v-.31,270),self.name
        self.reserve_turn()
        if k in BEDS:
            self.edge('chair')
            if self.child: self.edge('cabinet')
        elif k in THEATRE or k in SCAN:
            for item in ('cabinet','trolley','monitor','scrub'): self.edge(item)
            if k in THEATRE:
                self.put('monitor',cx-1.7,cz-1.06)
                self.put('trolley',cx+1.78,cz+.97)
        elif k=='cafe':
            for i in span(x+2,u-2,2.94): self.put('servery',i,z+.81,90)
            for side in (x+.8,u-.8):
                for row in (z+2.9,cz,v-1.2): self.put('plant',side,row)
            for i,a in enumerate(span(x+1.68,u-1.68,3.5)):
                for j,b in enumerate(span(z+3.45,v-1.45,2.95)):
                    self.put('breakfast' if (self.seed+i*3+j)%5<2 else 'dining',a,b)
        elif k in OFFICE:
            for a in span(x+1.25,u-1.25,3.02):
                for b in span(z+1.56,v-1.56,3.46):
                    if self.put('desk',a,b-.48,90): self.put('chair',a,b+.45,270)
            if not self.items: self.edge('desk')
            self.edge('cabinet',2)
        elif k in ('triage','exam','ultrasound'):
            for a,b in ((x+.63,cz),(u-.63,cz),(x+.63,z+1.3),(x+.63,v-1.3)):
                if self.put('couch',a,b,90): break
            for item in ('desk','sink','chair'): self.edge(item)
        elif k in LOUNGE:
            for row,a in enumerate(span(x+1.63,u-1.63,3.47)):
                for col,b in enumerate(span(z+1.52,v-1.52,2.54)):
                    if k=='lobby' and 33<a<81: continue
                    if k=='waiting' and (row*3+col+self.seed)%8==0:
                        self.put('plant',a,b)
                    else:
                        self.put('belongings' if (row+3*col+self.seed)%5==0 else 'visitor',a,b,90 if a<cx else 270)
            if not self.items: self.edge('seat',3)
            self.edge('desk')
        elif k in STOCK:
            self.edge('shelf',max(2,int((u-x)/1.45)))
            self.edge('trolley')
        elif k=='toilet':
            for a in span(x+.96,u-.96,1.56): self.put('stall',a,v-.63,270)
            self.edge('basins',3)
        elif k in RECIPES:
            for item in RECIPES[k]: self.edge(item,2)
            if k in ('plant','gym','kitchen','lab','pharmacy','changing'):
                for j,a in enumerate(span(x+1.8,u-1.8,3.6)):
                    for b in span(z+2.05,v-2.05,3.85):
                        stations = ('scrub','trolley','hotplate','servery','hotplate')
                        item = stations[j%len(stations)] if k=='kitchen' else RECIPES[k][0]
                        self.put(item,a,b,90)
        elif k=='corridor':
            self.put('wayfinder',cx,cz,90 if u-x>v-z else 0)
        else: assert k=='bath',k
        if k!='bath':
            self.mount('service')
            if k not in BEDS: self.mount('board')
        self.visitor_route()
        if k=='corridor' and not self.items:
            self.edge('wayfinder')
        self.validate()

    def validate(self):
        assert self.items, ('empty',self.name)
        assert self.kind=='corridor' or any(t[0] not in ('service','board') for t in self.items),self.name
        assert self.turn
        for i,t in enumerate(self.items):
            b = box(t)
            assert distance(b,*self.turn)>=.763,(self.name,t,self.turn)
            assert not any(touches(b,r) for r in self.keep), (self.name,t)
            assert not any(touches(b,box(o)) for o in self.items[:i]),(self.name,t)
        if self.kind in BEDS: assert self.items[0][0]=='bed'
        if self.kind=='toilet': assert {'stall','basins'} <= {t[0] for t in self.items},self.name


def fit(level,plan,seed):
    level.layouts = []
    for name, (kind,*_) in level.rooms.items():
        if kind in EXEMPT: continue
        r = Room(level,name,plan,seed)
        r.furnish()
        assert connected(r), ("blocked path", name)
        level.layouts.append(r)
        for t in r.items:
            level.things.append(t)
            if t[0]=='operating_table': level.thing('surgical_light',*t[1:])
            if t[0]=='stall': level.thing('toilet',*t[1:])
        if kind=='bath':
            # A level-access shower takes no floor: it hangs on the side wall, between the toilet and the basin.
            x,z,u,v = r.bounds
            left = 0 not in r.skip
            level.thing('wet_shower', x+.09 if left else u-.09, v-1.1, 0 if left else 180)


def connected(room):
    """Flood a 20 cm lattice from the clear circle to every door and open connection.
    Inflate furniture by a walker's radius plus a sampling margin.
    """
    x,z,u,v = room.bounds
    nx,nz = round((u-x)*5),round((v-z)*5)
    dx,dz = (u-x)/nx,(v-z)/nz
    def cell(a,b):
        return min(nx-1,max(0,int((a-x)/dx))) + nx*min(nz-1,max(0,int((b-z)/dz)))
    grid = bytearray(nx*nz)
    obstacles = [box(t) for t in room.items if t[0]!='wayfinder']
    if room.child: obstacles.append(inflate(room.child,.09))
    for a,b,c,d in [inflate(o,.26) for o in obstacles]:
        for j in range(max(0,int((b-z)/dz)),min(nz,int((d-z)/dz)+1)):
            for i in range(max(0,int((a-x)/dx)),min(nx,int((c-x)/dx)+1)):
                if a<x+(i+.5)*dx<c and b<z+(j+.5)*dz<d: grid[j*nx+i]=1
    todo = deque([cell(*room.turn)])
    targets = {cell(*p) for p in room.entries}
    while todo and targets:
        k = todo.popleft()
        if grid[k]: continue
        grid[k]=2
        targets.discard(k)
        i,j = k%nx,k//nx
        if i>2: todo.append(k-1)
        if i<nx-3: todo.append(k+1)
        if j>2: todo.append(k-nx)
        if j<nz-3: todo.append(k+nx)
    return not targets
