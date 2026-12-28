"""Hand-set returns, approaches and landmarks in the two independent site frames."""
from math import pi,sin,cos
from pathlib import Path
import numpy as np
from lanes import dress
from kit import Workshop,wood,iron,zinc,china,teal,steel,mud,red,leaf,gold,blue

def surfaces(lod):
    s=Workshop(lod)
    P,R=s.panel,s.pipe
    for name,c,h in [('yardwall',zinc,2.1),('terrace',wood,2.85),('gardenwall',china,.56),('return',teal,1.85)]:
        s.start(name)
        P(c,0,h/2,0,2,h,.16)
        P(steel,0,.12,0,2,.24,.21)
        P(china,0,h,0,2,.09,.24)
        if lod<2:
            P(mud,-.94,h/2,.083,.042,h,.02)
            for j in range(int(h/.24)):
                P(iron,0,.23+j*.24,.084,1.97,.009,.007)
    for name,c in [('slab',zinc),('paver',wood),('walk',china)]:
        s.start(name)
        P(c,0,-.082,0,1.997,.164,1.99)
        if lod<2:
            for x in [-.51,0,.51]: P(steel,x,.001,0,.012,.003,1.97)
            for z in [-.62,0,.62]: P(mud,0,.002,z,1.97,.003,.012)
    s.start('rail')
    for x in (-.82,.82): R(teal,.039,(x,0,0),(x,.94,0))
    for y in (.47,.94): R(teal,.036,(-1,y,0),(1,y,0))
    s.start('trellis')
    for x in (-.88,.88): R(wood,.058,(x,0,0),(x,2.45,0))
    for y in (2.19,2.42): R(wood,.057,(-1,y,0),(1,y,0))
    for i in range(5):
        R(leaf,.019,(i*.35-.7,2.4,0),(i*.35-.75,1.73+i%3*.16,0))
        s.bush(i*.35-.7,2.16,0,.33)
    s.start('pipejoint')
    for level in (0,.6,1.1):
        s.pipe(steel,.177,(-.06,level,.36),(.06,level,.36))
        s.pipe(gold,.029,(0,level,.36),(0,level,.65))
    s.start('sump')
    P(iron,0,.005,0,.6,.012,.26)
    for j in range(8): P(zinc,j*.072-.25,.015,0,.025,.013,.25)
    return s.parts

class Place:
    def __init__(self,name,x,z,angle,length,width,use,seed,hotel=False):
        self.name,self.x,self.z,self.angle,self.length,self.width,self.hotel=name,x,z,angle,length,width,hotel
        self.items=[]
        self.boxes=[]
        self.seed=seed
        self.use=use
    def put(self,name,x,z,y=0,turn=0):
        self.items.append((name,x,y,z,turn))
    def wall(self,use,a,b,doors=()):
        for name,x,y,z in dress(use,b-a,self.width,doors,self.seed+int(a)):
            self.put(name,a+x,z,y)
    def paving(self,name):
        for i in range(1,self.length,2):
            for z in (1.12,3.12): self.put(name,i,z,.045)
    def point(self,x,z):
        return (self.x+x*cos(self.angle)-z*sin(self.angle),self.z+x*sin(self.angle)+z*cos(self.angle))
    def records(self):
        for name,x,y,z,turn in self.items:
            a,b=self.point(x,z)
            yield record(name,a,b,self.angle+turn,y+(.047 if .12<=z<4.12 and y==0 else 0),self.hotel)

def record(name,x,z,angle=0,y=0,hotel=False):
    if hotel:
        u,v,a=2.75,-48.58,.2216568
    else:
        x,z=x-57,z-39
        u,v,a=2681,-2329,-pi*5/12
    return (name,u+x*cos(a)-z*sin(a),v+x*sin(a)+z*cos(a),angle+a,y,0,0,1,0)

def places():
    yard=Place('service',82,-.17,pi,42,5,'hospital',18)
    yard.wall('hospital',0,18)
    yard.wall('hospital',18,42,[(3,6),(10,14)])
    yard.paving('slab')
    for i in range(1,42,2):
        if i not in (9,11,27,29,39):
            yard.put('yardwall',i,4.65)
            yard.put('ivy' if i%4==1 else 'vent',i,4.56,1.05,pi)
        if i%6==1: yard.put('channel',i,3.84,.055)
    for x in (21.6,22.1,22.6): yard.put('oxygen',x,.39,.05)
    yard.put('highvolt',27,.025,1.48)
    yard.put('crew',7,.02,2.71)
    yard.put('gas',22,.03,2.14)
    yard.put('dock',30,.78,.05)
    yard.put('delivery',30,.04,2.2)
    for x in (28.46,31.54): yard.put('bollard',x,1,.05)
    for x in (5,16,25,35): yard.put('lamp',x,.03,3.07)
    yard.put('bench',11,4.34,0,pi)
    yard.put('ashtray',12.2,4.29)
    lane=Place('shops',-48,-7.55,pi,22,5,'shop',37)
    lane.paving('paver')
    lane.wall('shop',0,10,[(3,6)])
    lane.wall('kitchen',10,16)
    lane.wall('flat',16,22)
    lane.put('shutter',4.5,.03,.05)
    lane.put('awning',4.5,.04,2.5)
    lane.put('shopfront',4.5,.81,2.48)
    lane.put('menu',5.98,.13,1.66)
    lane.put('hours',5.98,.14,1.29)
    lane.put('lamp',3.1,.025,2.33)
    lane.put('lamp',12,.025,2.8)
    lane.put('radio',5.02,.31,.05)
    for i in range(1,22,2):
        lane.put('return',i,4.6)
        lane.put(['poster','ivy','tiles','mural'][i//2%4],i,4.49,.94,pi)
        lane.put('bundle',i,.02,3.68)
    lane.put('street',9,.03,3.11)
    lane.put('number',3.01,.04,1.55)
    beco=Place('beco',43,209,pi,32,4.8,'flat',22)
    beco.paving('paver')
    for i in range(1,32,2):
        beco.put('terrace',i,-.1)
        beco.put('rail',i,4.14)
        if i%4==1: beco.put('flowers',i,4.12,.82)
        if i%8==1:
            beco.put('door',i,.02,.05)
            beco.put(['unit','n20','n22','n24'][i//8],i+.77,.02,1.5)
            beco.put('lamp',i,.02,2.39)
        elif i%8==3:
            beco.put('grille',i,.025,1.26)
            beco.put('windowbox',i,.21,1.02)
            beco.put('pot',i,.57,.05)
        elif i%8==5:
            beco.put('washing',i,.02,2.53)
            beco.put('chair',i,.6,.05)
        else:
            beco.put('downpipe',i,.02,.05)
            beco.put('drain',i,.61,.054)
            beco.put('tin',i-.54,.36,.05)
    beach=Place('beach',40.17,64,-pi/2,62,6,'beach',71,True)
    beach.paving('walk')
    beach.wall('beach',0,62)
    for i in range(1,62,2):
        beach.put('palm' if i%8==1 else 'gardenwall',i,4.86)
        if i%8==5: beach.put('bench',i,4.32,0,pi)
        if i%6==3: beach.put('channel',i,3.73,.055)
    for i in range(4,62,8): beach.put('lamp',i,.01,3.15)
    for i in range(2,62,4): beach.put('tiles',i,.01,.69)
    beach.put('shore',18,.01,3.25)
    garden=Place('garden',-8,84,0,18,6,'garden',8)
    garden.paving('walk')
    for i in range(1,18,2):
        if i not in (7,9):
            garden.put('gardenwall',i,0)
            garden.put('trellis',i,.13)
            if i%4==1: garden.put('lamp',i-.84,.17,1.77)
            garden.put('flowers',i,.16,2.39)
        garden.put('tree' if i%6==1 else 'hedge',i,4.63)
        if i%6==3: garden.put('bench',i,.68,.05)
        if i%6==5: garden.put('pot',i,.63,.05)
    garden.put('trellis',8,.14)
    garden.put('lamp',8,.16,2.16)
    garden.put('bowl',5.63,.57,.05)
    garden.put('garden',3,.21,1.98)
    for z in (-1,-3,-5,5,7,9):
        garden.put('walk',8,z,.05)
    from wear import weather
    for site in [yard,lane,beco,beach,garden]: weather(site)
    return [yard,lane,beco,beach,garden]

def details():
    from wear import traces
    for z in range(-5,18,3):
        yield record('pipejoint',36,z,pi/2,-2.06)
        yield record('sump',33.35,z,pi/2,-3.31)
    for i,row in enumerate(open("assets/world/grounds.txt")):
        if row.startswith("car ") or row.startswith("thing bus_shelter "):
            car=row.startswith("car ")
            fields=row.split()
            x,z=map(float,fields[1 if car else 2].split(","))
            t=float(fields[2 if car else 4])*pi/180
            for mark,u,y,v,turn in traces("car" if car else "bus",i):
                yield record(mark,x+u*cos(t)-v*sin(t),z+u*sin(t)+v*cos(t),t+turn,y)
    for site in places(): yield from site.records()
    for x,name in [(17,'wait'),(51.72,'entry'),(97,'coffee')]:
        yield record(name,x,78.23,0,2.97)
    for x in range(2,114,3):
        if min(abs(x-d) for d in (17,51.72,62.28,97))<3: continue
        yield record('pot' if x%2 else 'fern',x,78.77)
        yield record('tiles' if x%2 else 'lamp',x,78.17,0,.58 if x%2 else 2.61)
