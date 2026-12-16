"""Companion exterior geometry, untextured, same IDs/axes as buildings.json."""
from extract_buildings import CODES, ensure_file, NS, argparse, pathlib, json, et, triples, collections
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=pathlib.Path,required=True)
    parser.add_argument('--out',type=pathlib.Path,required=True)
    args=parser.parse_args()
    provenance=json.loads((args.out/'provenance.json').read_text(encoding='utf8'))
    ids={info[1]:int(key) for key,info in provenance.items()}
    model={};counts=collections.Counter();holes={}
    for code in CODES:
        path,source=ensure_file(args.cache,code)
        for _,v in et.iterparse(str(path),events=('end',),tag='{'+NS['b']+'}Building'):
            key=v.get('{'+NS['g']+'}id')
            if key in ids:
                index=ids[key];layers={'roof':[],'wall':[],'ground':[]}
                for kind in layers:
                    for p in v.findall('b:boundedBy/b:'+kind.capitalize()+'Surface/b:lod2MultiSurface//g:Polygon',NS):
                        assert p.find('g:interior',NS) is None
                        xyz=triples(p.find('g:exterior/g:LinearRing/g:posList',NS))
                        assert xyz[0]==xyz[-1] and len(xyz)>=4
                        layers[kind].append(xyz[:-1]);counts[kind]+=1
                if layers['ground']:
                    z0=min(z for ring in layers['ground'] for x,y,z in ring)
                    model[index]={'base':z0}
                    for kind,faces in layers.items():
                        model[index][kind]=[[[x,y,round(z-z0,3)] for x,y,z in r] for r in faces]
                low=provenance[str(index)][3]
                for n in v.findall('b:lod1Solid//g:Polygon/g:interior/g:LinearRing/g:posList',NS):
                    ring=triples(n)
                    if all(abs(z-low)<.01 for x,y,z in ring):
                        holes.setdefault(index,[]).append([[x,y] for x,y,_ in ring[:-1]])
            v.clear()
    print(len(model),dict(counts),'courtyards',len(holes),sorted(holes.keys()))
    for filename,data in [('lod2.json',model),('courtyards.json',holes)]:
        (args.out/filename).write_text(json.dumps(data,separators=(',',':'))+'\n', encoding='utf8')
if __name__=='__main__':main()
