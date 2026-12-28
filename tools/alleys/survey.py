"""Subset of © OpenStreetMap contributors, ODbL 1.0."""
import json, math, sys, osmium
from collections import Counter

def streets(tags):
    if tags.get('tunnel','no')=='no':
        return {'residential':3.8,'tertiary':4.4,'secondary':5.4,'living_street':3,'unclassified':3.8}.get(tags.get('highway'))

def survey(source):
    for e in osmium.FileProcessor(source).with_locations():
        if e.is_relation(): continue
        t=e.tags
        width=streets(t) if e.is_way() else None
        kind=t.get('power') or t.get('man_made')
        if kind not in 'line minor_line tower pole substation transformer mast water_tower street_cabinet storage_tank pipeline'.split():
            if 'telecom' in t: kind='telecom'
            elif width: kind='road'
            else: continue
        coords=[e.location] if e.is_node() else [n.location for n in e.nodes]
        pts=[(round((p.lon+43.3219)*102446,2),round(-(p.lat+23.0116)*110770,2)) for p in coords if p.valid()]
        if pts and any(max(abs(x),abs(z))<5990 for x,z in pts):
            yield kind,width,pts

if __name__=='__main__':
    data=list(survey(sys.argv[1]))
    print(Counter(k for k,w,p in data))
    json.dump(data,open(sys.argv[2],'w'))
