"""ODbL street records for bridge, movement and water consumers."""
import csv
from pathlib import Path
import numpy as np
from sections import EARTH
from network import city


def write(g,xy,y,destination=city.WORLD):
    with (destination/"street-spans.csv").open("w") as f, (destination/"trails.csv").open("w") as t, (destination/"street-puddles.csv").open("w") as w:
        spans,paths,pools=(csv.writer(file,lineterminator="\n") for file in (f,t,w))
        spans.writerow("way kind layer width x y z".split())
        paths.writerow("way kind width surface name route sac_scale visibility incline bicycle handrail invented points".split())
        pools.writerow("way x z radius".split())
        for (key,tag,_),p,s in zip(g.rows,g.paths,g.sections):
            if tag.get("bridge","no")!="no" or tag.get("tunnel","no")!="no":
                for i in p:
                    spans.writerow([key,"deck" if "bridge" in tag else "bore",tag.get("layer",""),round(s.width,2),*np.round([xy[i,0],y[i],xy[i,1]],3)])
            if tag["highway"] in ("path","steps","track","bridleway") or "route_names" in tag:
                coords=" ".join(f"{x:.2f},{z:.2f}" for x,z in xy[p])
                paths.writerow([key,tag["highway"],s.width,s.surface,tag.get("name",""),"|".join(tag.get("route_names",[])),
                                *(tag.get(k,"") for k in ("sac_scale","trail_visibility","incline","bicycle","handrail","invented")),coords])
            if s.surface in EARTH:
                for a,i,b in zip(p,p[1:],p[2:]):
                    if y[i]+.02<min(y[a],y[b]):
                        pools.writerow([key,*np.round(xy[i],2),min(.6,s.width*.3)])
