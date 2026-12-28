"""Rio street defaults. Sidewalk inference adapted from osm2streets, Apache 2.0, osm2lanes/src/algorithm.rs."""
import csv
from pathlib import Path
from typing import NamedTuple

RULES={r["class"]:{k:float(v) for k,v in r.items() if k!="class"}
       for r in csv.DictReader(Path(__file__).with_name("streets.csv").read_text().splitlines())}
EARTH={"unpaved","dirt","earth","ground","gravel","fine_gravel","compacted","sand","mud"}
FOOT={"path","steps","footway","pedestrian","bridleway"}


class Section(NamedTuple):
    kind:str
    forward:int
    backward:int
    centre:int
    width:float
    left:float
    right:float
    speed:int
    surface:str
    one:bool


def number(value,default=0):
    try:
        n=float(str(value).split(" ")[0].replace(",","."))
        if 0<n<200:
            return n
    except ValueError:
        pass
    return default


def section(t,hill=False):
    hw=t["highway"]
    link=hw.endswith("_link")
    base=hw.removesuffix("_link")
    kind=("trail" if hw in FOOT else "cycle" if hw=="cycleway" else
          "collector" if link else "motorway" if base=="motorway" else
          "avenue" if base in ("trunk","primary","busway") else
          "collector" if base in ("secondary","tertiary") else
          "lane" if hw in ("service","track","living_street") else "hill" if hill else "local")
    rule=RULES[kind]
    direction=t.get("oneway","yes" if hw in ("motorway","motorway_link") or t.get("junction")=="roundabout" else "no")
    one=direction in ("yes","1","true","-1")
    f,b=[int(number(t.get("lanes:"+d))) for d in ("forward","backward")]
    turns=t.get("turn:lanes","")
    default=1 if link or one and kind!="motorway" else rule["lanes"]
    n=int(number(t.get("lanes"),f+b or (turns.count("|")+1 if turns else default)))
    centre=int(not one and n==3 and not (f or b))
    if one:
        f,b=(0,n) if direction=="-1" else (n,0)
    else:
        f=f or max(1,(n-centre-b if b else (n-centre+1)//2))
        b=b or max(1,n-centre-f)
    surface=t.get("surface","ground" if hw in ("track","path","bridleway") or hill and hw=="footway" else "asphalt")
    width=number(t.get("width"),n*rule["lane"])
    if kind=="trail":
        width=max(.4,min(1.5,width)) if surface in EARTH else min(5,number(t.get("width"),1.6))
    else:
        width=max(1.1,min(32,width))
    infer=kind not in ("trail","cycle","motorway","lane") and not link and t.get("foot")!="no" and t.get("junction")!="roundabout"
    walk=t.get("sidewalk",("right" if one else "both") if infer else "no")
    def side(k):
        v=t.get("sidewalk:"+k,"yes" if walk in ("both","yes",k) else "no")
        return (rule["walk"] or 1.5) if surface not in EARTH and v=="yes" else 0
    speed=int(number(t.get("maxspeed"),rule["speed"]))
    return Section(kind,f,b,centre,width,side("left"),side("right"),min(speed,20) if surface in EARTH else speed,surface,one)
