"""Metres, local front +z. Profiles use diameter, panels use centre and full size."""
import math
import numpy as np
from math import sin,cos,tau

iron,steel,zinc,china,blue,teal,red,gold,wood,leaf,lime,pink,mud,glass,light = range(15)
palette = '292932 656771 9fa8a6 ede2c8 285283 137771 b7422d ecac40 a46940 365831 829842 d54472 584537 416271 ffe690'.split()

class Workshop:
    def __init__(self,lod):
        self.lod=lod
        self.parts={}
        self.n=(12,8,5)[lod]

    def start(self,name):
        self.mesh=self.parts[name]=[]

    def skin(self,rings,c):
        n=len(rings[0])
        for a,b in zip(rings,rings[1:]):
            for i in range(n):
                self.mesh.extend([(a[i-1],a[i],b[i],c),(a[i-1],b[i],b[i-1],c)])
        for a in (rings[0][::-1],rings[-1]):
            for i in range(2,n):
                self.mesh.append((a[0],a[i-1],a[i],c))

    def panel(self,c,x,y,z,w,h,d):
        r=min(.023,min(w,d)*.16)
        a,b=w/2,d/2
        ring=[(-a+r,b),(a-r,b),(a,b-r),(a,-b+r),(a-r,-b),(-a+r,-b),(-a,-b+r),(-a,b-r)]
        if self.lod==1: ring=ring[:3]+ring[4:7]
        if self.lod==2: ring=ring[::2]
        self.skin([[(x+i,y+k*h,z+j) for i,j in ring] for k in (-.5,.5)],c)

    def lathe(self,c,x,y,z,*profile):
        self.skin([[(x+r*.5*cos(i*tau/self.n),y+h,z-r*.5*sin(i*tau/self.n))
                    for i in range(self.n)] for h,r in profile],c)

    def pipe(self,c,r,*points):
        for p,q in zip(points,points[1:]):
            v=np.subtract(q,p)
            u=np.cross(v,[0,1,0] if abs(v[1])<.9*np.linalg.norm(v) else [1,0,0])
            u=u/np.linalg.norm(u)
            w=np.cross(v,u)/np.linalg.norm(v)
            n=(8,5,3)[self.lod]
            ring=np.array([r*(u*cos(tau*i/n)+w*sin(tau*i/n)) for i in range(n)])
            self.skin([ring+p,ring+q],c)

    def bush(self,x,y,z,r,c=leaf):
        for i in range((11,7,4)[self.lod]):
            a=i*2.4
            h=r*(.5+i%4*.23)
            self.pipe(c if i%3 else lime,r*.105,(x,y,z),(x+r*.45*cos(a),y+h,z+r*.45*sin(a)),
                      (x+r*cos(a),y+h*.73,z+r*sin(a)))

def models(lod):
    s=Workshop(lod)
    start,P,L,R,B=s.start,s.panel,s.lathe,s.pipe,s.bush
    close=lod<2
    for name,h,r,c in [('bottle',.52,.32,blue),('oxygen',1.45,.24,teal),('tank',1.2,1.5,blue),
                       ('keg',.59,.4,zinc),('bucket',.32,.31,red),('bowl',.08,.21,china),
                       ('tin',.25,.24,zinc),('pot',.42,.43,wood),('bollard',.83,.15,iron),
                       ('ashtray',.92,.18,steel),('sack',.58,.53,iron),('fuel',1.6,1.1,red)]:
        start(name)
        open_top=name in ('bucket','bowl','tin','pot','ashtray')
        top=1 if open_top else .66
        L(c,0,0,0,(0,r*.75),(.15*h,r*.9),(.7*h,r),(.92*h,r*top))
        L(zinc if not open_top else c,0,0,0,(h*.92,r*top*1.07),(h,r*top*1.07))
        if open_top: L(mud,0,h,0,(0,r*.94),(.003,r*.94))
        if name in ('pot','tin'): B(0,h,0,r*.92)
        if name in ('oxygen','bottle','fuel'):
            L(gold,0,h,0,(0,.045),(.08,.045),(.095,.1))
            L(china,0,h*.56,0,(0,r),(.08,r*1.02))
        if name=='sack': L(iron,0,h,0,(0,.07),(.08,.18))
        if name=='bollard': L(gold,0,.55,0,(0,.155),(.11,.155))
        if close and name in ('keg','tank','tin','fuel'):
            for y in (.22,.48,.72): L(c,0,h*y,0,(0,r*1.02),(.025,r*1.02))
    start('ball')
    L(china,0,0,0,*[(.11+.11*sin(i*.37),.22*cos(i*.37)) for i in range(-4,5)])
    for i in range(5): R(iron,.031,(0,.11,0),(.107*cos(i*1.257),.11,.107*sin(i*1.257)))
    for name,c,w,h,d in [('bin',teal,.6,1,.65),('clinical',gold,.55,.9,.6),('crate',red,.55,.32,.38),
                         ('carton',wood,.48,.41,.4),('generator',blue,2,1.35,.9),('dock',steel,2.5,.8,1.2)]:
        start(name)
        wheels=name in ('bin','clinical')
        P(c,0,h*.5+.04,0,w,h-.08,d)
        P(iron if wheels else c,0,h,0,w*1.05,.065,d*1.05)
        if wheels:
            for x in (-w*.48,w*.48): R(iron,.1,(x-.04,.10,-.17),(x+.04,.1,-.17))
            P(china,0,h*.65,d*.505,.23,.16,.015)
            P(red if name=='clinical' else lime,0,h*.65,d*.53,.105,.06,.02)
        elif name=='carton': P(gold,0,h+.035,0,.08,.009,d)
        else:
            for i in range(7 if close else 3):
                P(gold if name=='dock' else iron,w*(i/(6 if close else 2)-.5)*.8,h*.6,d*.5,w*.085,h*.29,.025)
    for name in ('bench','chair','table','pallet','rack','step'):
        start(name)
        w,h,d,c={'bench':(1.8,.46,.53,wood),'chair':(.48,.44,.48,china),'table':(.85,.75,.8,red),
                 'pallet':(1.2,.14,.8,wood),'rack':(1.3,.75,.45,steel),'step':(1.2,.16,.4,zinc)}[name]
        for x in (-w*.42,w*.42):
            for z in (-d*.4,d*.4):
                R(iron if c==wood else c,.037,(x,.0,z),(x*.91,h-.02,z*.9))
            if name in ('chair','bench'): R(c,.03,(x*.91,h-.03,-d*.36),(x*.91,h+.44,-d*.56))
        n=6 if name in ('bench','pallet') else 1
        for i in range(n): P(c,0,h,d*((i+.5)/n-.5),w,.055,d*.94/n)
        if name in ('bench','chair'):
            for i in range(3): P(c,0,h+.17+i*.117,-d*(.44+i*.05),w,.095,.05)
        if name=='rack':
            for x in (-.32,0,.32): R(steel,.025,(x,0,.18),(x,h,.18),(x,h,-.18),(x,0,-.18))
    for name in ('broom','mop','spade'):
        start(name)
        R(wood,.018,(0,.1,.22),(.22,1.48,0))
        P(wood,0,.15,.22,.35,.05,.09)
        for i in range(9 if close else 3):
            x=(i/(8 if close else 2)-.5)*.28
            R({'broom':gold,'mop':china,'spade':steel}[name],.024,(x,.15,.22),(x*1.2,.01,.26))
    for name in ('bike','motorcycle'):
        start(name)
        for x in (-.53,.53):
            n=(18,10,6)[lod]
            rim=[(x+.32*cos(i*tau/n),.35+.32*sin(i*tau/n),.07*cos(i*tau/n)) for i in range(n+1)]
            R(iron,.032 if name=='bike' else .09,*rim)
            if close:
                for p in rim[::2]: R(zinc,.005,p,(x,.35,0))
        R(red,.025,(-.53,.35,0),(-.23,.8,0),(0,.31,0),(.38,.82,0),(-.23,.8,0))
        R(steel,.024,(-.53,.35,0),(0,.31,0))
        R(iron,.028,(.53,.35,0),(.32,1,0),(.32,1,.23))
        P(iron,-.23,.84,0,.21,.065,.15)
        if name=='motorcycle':
            L(steel,0,0,0,(.23,1.8),(.75,1.46),(1.15,.78))
            P(steel,.32,1.13,0,.74,.21,.66)
    for name,h,r,c in [('downpipe',3.55,.052,zinc),('flue',4,.15,steel),('conduit',3,.021,iron),('hose',1.8,.018,china)]:
        start(name)
        R(c,r,(0,h,0),(0,h,r+.045),(0,.17,r+.045),(0,.08,r+.22))
        for y in (.36,h*.84): P(iron,0,y,r+.03,r*2.5,.04,r*2+.08)
        if name=='flue': L(zinc,0,h,.2,(0,.48),(.13,.18))
        if name=='downpipe': P(zinc,0,h,0,2.2,.115,.16)
    for name,w,d in [('gutter',2.1,.18),('channel',1.8,.16),('drain',.52,.44),('manhole',.68,.68)]:
        start(name)
        if name=='manhole': L(iron,0,0,0,(0,w),(.022,w))
        else: P(iron,0,.012,0,w,.024,d)
        n=(14,8,4)[lod]
        for i in range(n): P(steel,w*((i+.5)/n-.5)*.86,.026,0,w*.42/n,.012,d*(.5 if name=='manhole' else .94))
    for name,w,h,d,c in [('meter',.3,.46,.18,zinc),('junction',.42,.35,.2,steel),('ac',.92,.62,.39,china),
                         ('vent',.66,.38,.07,steel),('shutter',2.3,2.3,.09,teal),('grille',1.25,1.1,.11,iron),
                         ('phone',.44,.67,.32,blue),('post',.42,.53,.22,red),('board',1.4,.85,.08,wood),
                         ('door',1,2.13,.09,teal),('staff',1.2,2.23,.12,blue),('cabinet',.82,1.3,.42,zinc),
                         ('signal',.56,.95,.31,steel),('radio',.28,.19,.14,red),('lamp',.26,.28,.23,iron)]:
        start(name)
        P(c,0,h/2,d/2,w,h,d)
        P(steel,0,h,d/2,w+.045,.034,d+.045)
        if name in ('meter','ac','radio','lamp'):
            R(light if name=='lamp' else glass,w*.26,(-w*.1,h*.51,d),(-w*.1,h*.51,d+.034))
            if name=='ac':
                for i in range(8 if close else 3): P(zinc,-.09,.115+i*.055,d+.04,.43,.012,.015)
                R(china,.016,(.44,.1,.18),(.51,-.1,.09),(.51,-1.87,.07),(.48,-2,.17))
                for i in range(4): P(mud,.34+i*.035,-.44,.006,.029,.91+i*.21,.012)
            if name=='meter': R(steel,.021,(0,h,.07),(0,2.87,.07),(0,2.87,0))
        elif name in ('door','staff'):
            P(glass,0,1.53,d,w*.63,.65,.04)
            R(zinc,.023,(.35,.94,d),(.35,.94,d+.09),(.18,.94,d+.09))
            P(steel,0,.16,d,w*.89,.24,.015)
            P(zinc,0,.07,d+.19,w+.16,.14,.38)
        elif name=='board':
            for i in range(4): P([china,gold,china,pink][i],i*.31-.47,.47-i%2*.09,d,.27,.42,.018)
        else:
            n=(18,10,5)[lod] if name in ('vent','shutter','grille') else 2
            for i in range(n):
                if name=='grille': P(zinc,w*((i+.5)/n-.5),h/2,d,.023,h,.035)
                else: P(iron,0,h*(i+.5)/n,d,w*.92,.023,.018)
            if name=='phone': R(iron,.035,(-.13,.52,d),(-.13,.52,d+.12),(-.13,.19,d+.12),(-.13,.19,d))
    for name in ('sign','poster','tiles','mural','notice'):
        start(name)
        P(teal if name=='sign' else china,0,0,.01,1.04,.62,.02)
        if name=='sign':
            # Painted SOL
            for i,line in enumerate(['20100001021222','00102022210100','020022']):
                pts=[(-.43+i*.315+int(x)*.11,-.17+int(y)*.17,.028) for x,y in zip(line[::2],line[1::2])]
                R(light,.022,*pts)
        elif name in ('tiles','mural'):
            for i in range(5):
                x=i*.2-.4
                for y in [-.15,.15]:
                    R(blue if name=='tiles' else [pink,gold,red][i%3],.032,(x-.08,y,.027),(x,y+.11,.027),(x+.08,y,.027),(x,y-.11,.027),(x-.08,y,.027))
        else:
            for i in range(7):
                P(red if name=='poster' else blue,i*.13-.4,.05,.025,.128,.45-i%3*.075,.009)
            for i in range(3): P(china,0,.19-i*.076,.034,.59-i*.12,.032,.008)
    for name in ('awning','washing','bundle','wires'):
        start(name)
        for x in [-1.2,1.2]: R(steel,.027,(x,0,0),(x,.23,.72))
        for j in range(4 if name in ('bundle','wires') else 1):
            n=(12,8,4)[lod]
            R(iron,.014,*[(-1.2+2.4*i/n,.23-(.16+j*.08)*sin(i*math.pi/n),.72-j*.06) for i in range(n+1)])
        for i in range(6):
            x=i*.4-1
            if name=='washing': P([blue,china,pink,gold][i%4],x,-.22+.14*abs(x),.72,.36,.62,.025)
            if name=='awning':
                P(teal if i%2 else china,x,.24,.37,.4,.055,.76)
                P(teal if i%2 else china,x,.145,.75,.4,.19,.04)
    for name in ('tree','ivy','weed','moss','flowers','windowbox','puddle','fern','palm','hedge'):
        start(name)
        if name in ('tree','palm'):
            P(mud,0,.014,0,1.1,.03,1.1)
            R(wood,.116,(0,0,0),(.06,2.2,0),(-.15,3,0))
            for i in range(5):
                p=(.65*cos(i*2.4),2.72+i*.18,.65*sin(i*2.4))
                R(wood,.046,(.06,2.2,0),p)
                B(*p,1.08 if name=='tree' else 1.48)
        elif name in ('moss','puddle'):
            L(leaf if name=='moss' else glass,0,0,0,(0,.71),(.008,.67))
        elif name in ('weed','fern'): B(0,0,0,.15 if name=='weed' else .5)
        else:
            if name=='windowbox': P(wood,0,.11,0,1.2,.22,.3)
            for i in range(6):
                y=.2 if name=='windowbox' else (.12*i if name=='ivy' else 0)
                B(i*.19-.47,y,0,.26 if name!='hedge' else .61,pink if name=='flowers' else leaf)
    for name in ('hydrant','sprinkler','tap'):
        start(name)
        h={'hydrant':.78,'sprinkler':.23,'tap':.48}[name]
        L(red,0,0,0,(0,h*.32),(.08,h*.24),(h*.85,h*.24),(h,h*.12))
        R(steel,.046,(0,h*.7,0),(0,h*.7,.18),(0,h*.58,.18))
        if name=='hydrant': R(red,.07,(-.19,.5,0),(.19,.5,0))
    for name in ('cctv','dish','aerial','hanger','hoop'):
        start(name)
        R(steel,.023,(0,0,0),(0,0,.38),(0,.35,.38))
        if name=='cctv':
            P(china,0,.39,.42,.15,.14,.34)
            R(iron,.044,(0,.39,.58),(0,.39,.63))
        if name in ('dish','hoop'):
            n=s.n
            R(iron,.018,*[(.32*cos(i*tau/n),.67+.32*sin(i*tau/n),.38) for i in range(n+1)])
            if name=='dish': R(zinc,.32,(0,.67,.35),(0,.67,.4))
        if name=='aerial':
            R(steel,.018,(0,.35,.38),(0,1.5,.38))
            for i in range(5): R(zinc,.01,(-.4,1+i*.11,.38),(.4,1+i*.11,.38))
        if name=='hanger': R(wood,.017,(-.23,.14,.38),(0,.31,.38),(.23,.14,.38),(-.23,.14,.38))
    return s.parts

levels=[models(i) for i in range(3)]
def extent(name):
    p=np.concatenate([np.array([t[:3] for t in m[name]]).reshape(-1,3) for m in levels])
    return np.array([p.min(0),p.max(0)])
bounds={k:extent(k) for k in levels[0]}
