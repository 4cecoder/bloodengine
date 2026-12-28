"""Accumulation in the source's own frame. Sweeping resets the clock."""
from random import Random
from math import sin,cos,tau
from kit import Workshop,iron,red,wood,gold,china,zinc,leaf,pink,mud,steel,glass

litter='cup can cap receipt butt straw film gum print'
causes={'tree':'fallen twig','palm':'fallen twig','flowers':'petal','trellis':'petal fallen',
        'drain':'grit sand ring','channel':'grit sand','bench':litter,'bus':litter,'bar':litter,
        'bin':litter,'yardwall':'gravel chip','car':'tyre oil','wires':'whitewash',
        'span':'whitewash','downpipe':'rust','gardenwall':'lichen','joint':'grass',
        'windowbox':'dust','puddle':'ring','dock':'print tyre','keg':'cap butt'}

def traces(source,seed=1,*,sun=.23,wind=.6,flow=.3,traffic=1,people=1,age=3,swept=False,storm=False):
    if swept or age<=0: return []
    rng=Random(seed)
    result=[]
    for mark in causes.get(source,'').split():
        if mark=='twig' and not storm: continue
        if mark=='lichen' and sun>.55: continue
        if mark in ('sand','grit','ring') and not 0<flow<.6: continue
        if source=='car' and not traffic: continue
        if (source in ('bus','bar','bench','bin','keg') or mark=='print') and not people: continue
        density=traffic if source=='car' else people if source in ('bench','bin','bus','bar') else 1
        count=max(1,int(age*density*(2 if mark in ('petal','fallen','gravel','grit') else .4)))
        for _ in range(min(count,18)):
            x,z=rng.uniform(-.54,.54),rng.uniform(.34,.83)
            y,turn=.006+rng.random()*.003,rng.random()*tau
            if mark in ('fallen','petal','twig'):
                x+=wind*.74
                z=min(.92,z+.3*wind)
            if mark in ('gravel','chip','grass','lichen'): z=rng.uniform(.13,.26)
            if mark in ('grit','sand','ring'): x,z=x*.52,z*.26
            if mark=='rust': x,y,z,turn=.072,.06,.006,0
            if mark=='dust': y,z=.223,.12
            if mark=='oil': x,z=0,.03
            if mark=='tyre': x,z,turn=.69,1.38,0
            result.append((mark,x,y,z,turn))
    return result

def debris(lod):
    s=Workshop(lod)
    for name,r,c in [('fallen',.08,wood),('petal',.042,pink),('gum',.022,china),('print',.126,mud),
                     ('film',.16,zinc),('oil',.34,iron),('whitewash',.065,china),('grit',.052,mud),
                     ('sand',.13,gold),('lichen',.27,leaf),('receipt',.087,china),('dust',.11,steel)]:
        s.start(name)
        n=s.n
        for i in range(n):
            def edge(j):
                angle=j*tau/n
                return (r*cos(angle)*.53,.002,r*sin(angle)*(1+.14*cos(angle*3)))
            s.mesh.append(((0,.003 if name in ('fallen','film') else .002,0),edge(i+1),edge(i),c))
    for name,h,r,c in [('cup',.12,.082,china),('can',.13,.063,red),('cap',.012,.032,gold),
                       ('chip',.031,.09,china),('gravel',.035,.048,steel)]:
        s.start(name)
        s.lathe(c,0,0,0,(0,.73*r),(.72*h,r),(h,r*.79))
        if name in ('cup','can'): s.lathe(zinc,0,h,0,(0,r*.87),(.005,r*.87))
    for name,r,length,c in [('butt',.005,.048,china),('straw',.004,.18,red),('twig',.008,.24,wood)]:
        s.start(name)
        s.pipe(c,r,(0,r,0),(0,r,length*.69),(.022,r,length))
        if name=='butt': s.pipe(wood,.006,(0,r,0),(0,r,.02))
    s.start('ring')
    s.pipe(glass,.004,*[(.2*cos(i*tau/s.n),.004,.2*sin(i*tau/s.n)) for i in range(s.n+1)])
    s.start('rust')
    for i in range(3): s.panel(wood,i*.025,.09,0,.019,.16+.07*i,.006)
    s.start('tyre')
    for i in range(9): s.panel(steel,0,0,.062*i,.15,.004,.043)
    s.start('grass')
    s.bush(0,0,0,.087)
    return s.parts

def weather(site):
    for i,(name,x,y,z,t) in enumerate(site.items.copy()):
        source='joint' if name in ('slab','paver','walk') and i%4==0 else name
        for mark,dx,dy,dz,turn in traces(source,i+site.seed,storm=True,age=2):
            u=x+dx*cos(t)-dz*sin(t)
            v=z+dx*sin(t)+dz*cos(t)
            if source=='joint': v=z+.987
            if not 0<u<site.length or not .01<v<site.width: continue
            level=y if mark in ('rust','dust') else (.045 if .125<v<4.11 else 0)
            site.put(mark,u,v,level+dy,t+turn)
