"""Ordered cross-section components shared by the section chart and survey tools."""
from typing import NamedTuple
from sections import section,EARTH


class Strip(NamedTuple):
    role:str
    width:float
    direction:int=0


def profile(tags,hill=False):
    s=section(tags,hill)
    if s.kind=="trail":
        return [Strip("earth" if s.surface in EARTH else "walk",s.width)]
    if s.kind=="cycle":
        return [Strip("cycle",s.width)]
    def edge(side,width):
        a=[]
        if width:
            a.extend([Strip("walk",width),Strip("kerb",.15),Strip("gutter",.3)])
        if s.kind=="motorway":
            a.append(Strip("shoulder",2.5 if side=="right" else 1))
        cycle=tags.get("cycleway:"+side,tags.get("cycleway"))
        if cycle in ("lane","track","opposite_lane"):
            a.append(Strip("cycle",1.8))
        park=tags.get("parking:"+side,tags.get("parking:both",tags.get("parking:lane:both")))
        if park in ("lane","street_side","parallel","diagonal","perpendicular"):
            a.append(Strip("parking",4.8 if park in ("diagonal","perpendicular") else 2.25))
        if tags.get("busway:"+side,tags.get("busway"))=="lane":
            a.append(Strip("bus",3.5))
        return a
    a=edge("left",s.left)
    if s.surface in EARTH:
        a.append(Strip("earth",s.width))
    elif s.kind=="lane" and s.width<5 and not s.one:
        a.append(Strip("shared",s.width))
    else:
        flows=[-1]*s.backward+[0]*s.centre+[1]*s.forward
        for direction in flows:
            role="bus" if tags["highway"]=="busway" else "turn" if direction==0 else "lane"
            a.append(Strip(role,s.width/len(flows),direction))
    return a+edge("right",s.right)[::-1]


def catalogue():
    def lanes(n,hw="trunk"):
        return profile(dict(highway=hw,lanes=str(n),oneway="yes",sidewalk="no"))
    def divided(a,median):
        return [s._replace(direction=-s.direction) for s in reversed(a)]+median+a
    yield "Alley",profile(dict(highway="service",width="2.8"))
    yield "Hillside path",profile(dict(highway="path"))
    for n in range(1,4):
        yield f"One way  /  {n}",lanes(n,"residential")
    for n in range(2,5):
        yield f"Two way  /  {n}",profile(dict(highway="residential",lanes=str(n)))
    for n in (2,3,4):
        yield f"Divided  /  {2*n}",divided(lanes(n),[Strip("median",3)])
    half=lanes(1,"busway")+[Strip("median",1.5)]+lanes(3)+[Strip("median",3)]+lanes(2,"secondary")
    yield "Américas  /  BRT",divided(half,[Strip("platform",5)])
    for n in range(2,6):
        yield f"Motorway  /  {n} each",divided(lanes(n,"motorway"),[Strip("barrier",.6)])
    for n in (1,2):
        yield f"Ramp  /  {n}",lanes(n,"motorway_link")
    yield "Coast",lanes(2)+[Strip("cycle",3),Strip("mosaic",5)]
    yield "Mountain",profile(dict(highway="residential"),True)
    yield "Dirt track",profile(dict(highway="track"))
    yield "Paralelepípedo",[Strip("stone",6)]
    yield "Shared street",profile(dict(highway="living_street"))
    yield "Service",profile(dict(highway="service",oneway="yes"))
    yield "Parking aisle",profile(dict(highway="service",service="parking_aisle",**{"parking:both":"perpendicular"}))


def draw():
    from PIL import Image,ImageDraw
    rows=list(catalogue())
    im=Image.new("RGB",(1110,len(rows)*66+84),"#19232b")
    d=ImageDraw.Draw(im)
    colors=dict(lane="#555e64",shared="#787e82",bus="#ab5a48",walk="#c9c3b5",median="#588159",
                shoulder="#838990",cycle="#318c96",earth="#96714d",turn="#817359",parking="#737c86",
                stone="#958c81",mosaic="#d1cec5",platform="#c7995a")
    d.text((18,14),"RIO    /    street components      ·      concept sections at a shared scale",fill="white")
    d.text((205,38),"Cross-section    /    height exaggerated",fill="#adc6cd")
    d.text((670,38),"Plan    /    bus in terracotta, cycle in teal",fill="#adc6cd")
    for j,(name,parts) in enumerate(rows):
        y=80+66*j
        d.text((18,y),name,fill="white")
        x=424-sum(s.width for s in parts)*3.3
        for s in parts:
            w=6.6*s.width
            color=colors.get(s.role,"#c6cbce")
            h=24 if s.role=="barrier" else 10 if s.role in ("walk","median","platform","kerb") else 4
            d.rectangle((x,y-h,x+w,y+5),color)
            d.rectangle((x+460,y-15,x+460+w,y+22),color)
            if s.direction:
                u=x+460+w/2
                d.line((u,y-5,u,y+12),fill="white")
                v=y+3+s.direction*9
                d.line((u-3,v-s.direction*4,u,v,u+3,v-s.direction*4),fill="white")
            if s.role=="earth" and w>16:
                for k in (-5,5):
                    u=x+460+w/2+k
                    d.line((u,y-15,u,y+22),fill="#69482d",width=3)
            x+=w
        d.line((16,y+32,1090,y+32),fill="#344650")
    im.save("docs/game/pictures/sections.png")


if __name__=="__main__":
    draw()
