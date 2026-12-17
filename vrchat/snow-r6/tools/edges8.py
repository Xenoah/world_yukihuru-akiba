"""Locate individual elevations inside existing r6.1 static batches, without a spatial guess."""
from collections import defaultdict
from math import cos,sin,hypot,dist
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
import shapely as sh
import mesh,blocks,north_facades
from mesh import G,ROOT

class Recorder:
    """The offsets are per material, in triangle vertices. Interior streams use other names."""
    def __init__(self):
        self.edges={}
        self.bottom=defaultdict(list)
        self.current=None
        self.bodies={}

    @staticmethod
    def cursor(name,mat='solid'):
        return len(mesh.streams.get((name,mat),()))//12

    def lower(self,i,f,w):
        self.bottom[i].append((f,w,self.cursor(f.name)))

    def slab(self,i,p,g):
        start=self.cursor(g.name)
        for n,(k,*_) in enumerate(north_facades._edges(p)):
            self.bodies[i,k]=(g.name,'solid',start+6*n,6)

    def edge(self,i,k,f,w,h,colour,shop,width):
        self.close()
        name=f.name
        cuts=[]
        if (i,k) in self.bodies:
            cuts.append(self.bodies[i,k])
        else:
            # Ground returns were emitted after the cuts for working shop entrances.
            for base,length,offset in self.bottom[i]:
                u=(base.x-f.x)*f.c+(base.y-f.y)*f.s
                v=(base.y-f.y)*f.c-(base.x-f.x)*f.s
                if abs(v)<.0001 and cos(base.a-f.a)>.99999999 and abs(u)+length/2<w/2+.0002:
                    cuts.append((name,'solid',offset,6))
        portal=None
        if shop is not None:
            u=(shop.x-f.x)*f.c+(shop.y-f.y)*f.s
            v=(shop.y-f.y)*f.c-(shop.x-f.x)*f.s
            if abs(v)<.25 and cos(shop.a-f.a)>.999 and abs(u)+width/2<w/2+.15:
                portal=(u-width/2,u+width/2)
        data=dict(i=i,k=k,f=f,width=w,height=h,colour=colour,door=portal,cuts=cuts)
        self.edges[i,k]=data
        self.current=(name,cuts,{mat:self.cursor(name,mat) for mat in ('solid','snowbank','print','glass','halo')})

    def close(self):
        if self.current:
            name,cuts,at=self.current
            for mat,off in at.items():
                n=self.cursor(name,mat)-off
                if n:cuts.append((name,mat,off,n))
            self.current=None

def inventory():
    if mesh.streams:raise ValueError('Start a fresh generator before replaying the buildings')
    recorder=Recorder()
    (ROOT/'checks').mkdir(exist_ok=True)
    blocks.buildings(recorder)
    recorder.close()
    return recorder.edges

def locate(edges,keys,data,raw):
    """Return old stream ranges only after matching every replayed byte of each affected legacy batch."""
    lookup={m['name']:n for n,m in enumerate(data['meshes'])}
    cuts=defaultdict(list)
    for key in keys:
        for group,mat,start,n in edges[key]['cuts']:
            index=lookup[group+'_'+mat]
            if not cuts[index]:
                entry=data['meshes'][index]
                buf=memoryview(mesh.streams[group,mat]).cast('B')
                assert entry['count']*48==len(buf) and buf==raw[entry['offset']:entry['offset']+len(buf)],group
            cuts[index].append((start,start+n))
    merged={}
    for m,spans in sorted(cuts.items()):
        few=[]
        for a,b in sorted(spans):
            assert 0<=a<b<=data['meshes'][m]['count'] and a%3==b%3==0
            if few and a==few[-1][1]:few[-1][1]=b
            else:
                assert not few or few[-1][1]<a
                few.append([a,b])
        merged[m]=few
    return merged

def trimmed(raw,spans):
    start=0;pieces=[]
    for a,b in spans:
        pieces.append(raw[start:a]);start=b
    pieces.append(raw[start:])
    return np.concatenate(pieces,axis=0)

if __name__=='__main__':
    edges=inventory()
    city=json.loads((ROOT/'art/city.json').read_bytes())
    buf=memoryview((ROOT/'art/city.bin').read_bytes())
    cuts=locate(edges,edges,city,buf)
    print(len(edges),'surveyed walls',len(cuts),'streams matched and indexed')
    for k,e in edges.items():
        if e['door']:print(k,e['door'])
