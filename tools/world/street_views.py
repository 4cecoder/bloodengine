"""North-up inspection sheets. See docs/game/LAND.md for relief and OSM notices."""
from PIL import Image,ImageDraw
from network import survey,city,np,sh,Counter

WINDOWS=[
    ("Interchange",-4500,-4180),("Americas / Senna",-4520,-1260),
    ("Condominium",-2600,-950),("Grid",1300,-430),("Hillside",3800,-4550),
    ("Hillside lanes",5280,-1730),("Lagoon",1810,-690),("Coast",-2000,-115),
    ("Windsor Tower",0,0),("BarraShopping",-3800,-1450),("Hospital approach",2380,-2620)]


def sheet(rows,name,colors=None):
    h,wet,_=city.terrain()
    z,x=np.gradient(h)
    shade=np.clip(165+18*(x+z)+h*.07,70,230).astype('B')
    rgb=np.stack([shade-25,shade,shade-32],axis=-1)
    rgb[wet]=[74,126,154]
    relief=Image.fromarray(rgb)
    lines=[sh.LineString([(x,z) for _,x,z in p]) for _,t,p in rows]
    index=sh.STRtree(lines)
    def view(x,z,size,n):
        bounds=np.array([x,z,x,z])+np.array([-1,-1,1,1])*size/2
        im=relief.resize((n,n),box=tuple(bounds/4.5+1333.5))
        d=ImageDraw.Draw(im)
        for i in sorted(index.query(sh.box(*bounds))):
            t=rows[i][1]
            k=t["highway"].removesuffix("_link")
            color=("#ffd060" if k in ("motorway","primary","trunk") else
                   "#922657" if k in ("path","track","steps","footway") else "#fcfcfa")
            if "bridge" in t: color="#ff4626"
            if "tunnel" in t: color="#523d87"
            if colors is not None: color=colors[i]
            d.line(((np.asarray(lines[i].coords)-bounds[:2])*n/size).ravel().tolist(),color,1 if size>500 else 2)
        return im
    page=Image.new("RGB",(960,720),"#14202c")
    d=ImageDraw.Draw(page)
    for j,(label,x,z) in enumerate(WINDOWS):
        u,v=j%4*240,j//4*240
        page.paste(view(x,z,500,238),(u,v))
        d.rectangle((u,v,u+148,v+16),"#14202c")
        d.text((u+4,v+2),label)
    d.text((733,553),name+"  /  500 m\n© OpenStreetMap contributors\nRelief Copernicus GLO-30")
    page.save("docs/game/pictures/"+name+".png")
    if name=="survey":
        view(0,0,11997,900).save("docs/game/pictures/rio-network.png")


if __name__=="__main__":
    rows,signs=survey()
    print(Counter(k for _,t,p in rows for k in t).most_common(45))
    print(Counter(t.get('highway') for t in signs.values()))
    sheet(rows,"survey")
    from network import graph
    g=graph()
    sheet(g.rows,"network",["#ffcf40" if i in g.pairs else "#802747" if s.kind=="trail" else "white"
                            for i,s in enumerate(g.sections)])


def baked():
    from streets_test import tiles
    from city_test import records
    roads=list(tiles(True))
    lots=[sh.Polygon(p) for _,_,_,p,_ in records()]
    tree=sh.STRtree(lots)
    page=Image.new("RGB",(1000,6*250),"#182331")
    raw=Image.open("docs/game/pictures/survey.png")
    palette=["#41454a","#b4ae9e","#946d48","#835a37","#ffd337","#fffcf6","#684632","#738248"]
    for j,(name,x,z) in enumerate(WINDOWS):
        im=Image.new("RGB",(1500,1500),"#859d76")
        d=ImageDraw.Draw(im)
        low=np.array([x-250,z-250])
        for k in tree.query(sh.box(*low,*(low+500))):
            d.polygon(((np.asarray(lots[k].exterior.coords)-low)*3).ravel().tolist(),"#dacbb7")
        for u,v,r,tri,kinds in roads:
            if not (x-506<u<x+250 and z-506<v<z+250):
                continue
            for p,k in zip(((tri-low)*3).reshape(-1,6).tolist(),kinds):
                d.polygon(p,palette[k])
        u,v=j%2*500,j//2*250
        a,b=j%4*240,j//4*240
        page.paste(raw.crop((a,b,a+238,b+238)),(u,v))
        page.paste(im.resize((238,238),Image.Resampling.LANCZOS),(u+240,v))
    ImageDraw.Draw(page).text((520,1340),"Survey  /  baked surfaces    500 m\n© OpenStreetMap contributors\nRelief Copernicus GLO-30")
    page.save("docs/game/pictures/paving.png")


if __name__=="__main__":
    baked()
