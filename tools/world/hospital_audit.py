"""Compare two hospital plans by room. Usage: python hospital_audit.py OLD NEW > rooms.csv"""
import collections
import csv
import sys
from hospital_fit import EXEMPT


def inventory(path):
    rooms = {}
    contents = collections.defaultdict(collections.Counter)
    with open(path) as source:
        for line in source:
            w = line.split()
            if not w: continue
            if w[0] == 'level': floor = []
            if w[0] == 'room':
                x,z = map(float,w[2].split(','))
                u,v = map(float,w[4].split(','))
                rooms[w[1]] = w[6][5:], (u-x)*(v-z)
                floor.append((x,z,u,v,w[1]))
            if w[0] == 'thing':
                a,b = map(float,w[3][3:].split(','))
                # The smaller nested bathroom is listed after its parent.
                for x,z,u,v,name in reversed(floor):
                    if x<a<u and z<b<v:
                        contents[name][w[2][5:]] += 1
                        break
    return rooms,contents


def report(old,new):
    rooms,before = inventory(old)
    current,after = inventory(new)
    assert rooms.keys()==current.keys()
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['kind','room','before','old count','new count','now'])
    for name in sorted(rooms,key=lambda n:(rooms[n][0],n)):
        kind,area = rooms[name]
        things = before[name]
        state = 'equipped'
        if kind in EXEMPT: state = 'structural/outdoor'
        elif not things: state = 'bare'
        elif sum(things.values())<max(2,area/18) or len(things)<2 or (kind=='cafe' and not things['chair']):
            state = 'thin'
        writer.writerow([kind,name,state,sum(things.values()),sum(after[name].values()),
                         ' '.join(f'{k}={n}' for k,n in sorted(after[name].items()))])


if __name__=='__main__': report(*sys.argv[1:])
