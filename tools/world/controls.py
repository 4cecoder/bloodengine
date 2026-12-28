"""Match existing commuter paths to the PBF at RIO1 precision. © OpenStreetMap contributors, ODbL 1.0."""
from collections import Counter
import struct
from network import graph,city


def update(data):
    g=graph()
    point=[(round(x*4),round(z*4)) for x,z in g.xy]
    signals=set()
    for n,t in g.signs.items():
        if n in g.nodes and (t.get("highway")=="traffic_signals" or t.get("crossing")=="traffic_signals"):
            signals.add(point[g.nodes[n]])
    directed={}
    for (key,t,_),p,s in zip(g.rows,g.paths,g.sections):
        if s.kind in ("trail","cycle") or t.get("access") in ("private","no"):
            continue
        for a,b in zip(p,p[1:]):
            for u,v,count in ((a,b,s.forward),(b,a,s.backward)):
                if count:
                    pair=point[u],point[v]
                    info=min(count,6),max(1,s.speed)
                    if pair in directed and directed[pair]!=info:
                        directed[pair]=None
                    else:
                        directed[pair]=info
    n,m=struct.unpack_from("<II",data,4)
    coords=[(x-32768,z-32768) for x,z in struct.iter_unpack("<HH",data[20:20+4*n])]
    out=bytearray(data)
    stats=Counter()
    for pos in range(20+4*n,20+4*n+7*m,7):
        a,b,count,speed,flags=struct.unpack_from("<HHBBB",data,pos)
        info=directed.get((coords[a],coords[b]))
        if info:
            count,speed=info
            flags|=16
            stats["matched"]+=1
        if coords[b] in signals:
            flags|=12
            stats["signal approaches"]+=1
        out[pos+4:pos+7]=bytes((count,speed,flags))
    print(stats,"of",m)
    return out


if __name__=="__main__":
    import sys
    from pathlib import Path
    path=Path(sys.argv[1]) if len(sys.argv)>1 else city.WORLD/"traffic.bin"
    path.write_bytes(update(path.read_bytes()))
