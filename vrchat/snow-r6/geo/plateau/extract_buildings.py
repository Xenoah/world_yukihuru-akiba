"""Project PLATEAU, Chiyoda 2025, EPSG:6697. Python 3.10+, lxml, shapely 2.x.
Only LOD1 geometry, height, numeric creation date and source ID are read.
No appearance images, addresses, names, uses, marks, or other entities exported.
"""
import argparse, collections, datetime as dt, gzip, hashlib, json, pathlib, shutil, urllib.request
from lxml import etree as et
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely import make_valid

DATASET="https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025"
CATALOG="https://api.plateauview.mlit.go.jp/datacatalog/citygml/r:139.76865,35.69685,139.77425,35.70146"
ROOT="https://assets.cms.plateau.reearth.io/assets/5d/dc07c5-ace7-465a-9c99-53f6d78f6164/13101_chiyoda-ku_pref_2025_citygml_1_op/udx/bldg/"
ORIGIN=(139.7712,35.6983); SCALE=(90490,110950)
CODES=('53394631','53394641')
BBOX=(-230,-160,275,350)
NS={'b':'http://www.opengis.net/citygml/building/2.0','g':'http://www.opengis.net/gml','c':'http://www.opengis.net/citygml/2.0'}
def triples(node):
    raw=list(map(float,node.text.split()))
    return [(round((lon-ORIGIN[0])*SCALE[0],3),round((lat-ORIGIN[1])*SCALE[1],3),z)
            for lat,lon,z in zip(raw[::3],raw[1::3],raw[2::3])]
def ensure_file(temp,code):
    path=temp/(code+'.gml');url=ROOT+code+'_bldg_6697_op.gml'
    if not path.exists():
        req=urllib.request.Request(url,headers={'Accept-Encoding':'gzip'})
        part=path.with_suffix('.partial')
        with urllib.request.urlopen(req,timeout=150) as r,part.open('wb') as dst:
            src=gzip.GzipFile(fileobj=r) if r.headers.get('Content-Encoding')=='gzip' else r
            shutil.copyfileobj(src,dst)
        part.replace(path)
    return path,{'code':code,'url':url,'uncompressed_bytes':path.stat().st_size,'download_finished_utc':dt.datetime.fromtimestamp(path.stat().st_mtime,dt.timezone.utc).isoformat(),'sha256_uncompressed':hashlib.sha256(path.read_bytes()).hexdigest()}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cache',type=pathlib.Path,required=True);parser.add_argument('--out',type=pathlib.Path,required=True)
    args=parser.parse_args();args.cache.mkdir(exist_ok=True,parents=True);args.out.mkdir(exist_ok=True,parents=True)
    envelope=box(*BBOX);files=[];buildings=[];counts=collections.Counter();dates=collections.Counter();provenance={}
    for code in CODES:
        path,rec=ensure_file(args.cache,code);files.append(rec)
        for _,elem in et.iterparse(str(path),events=('end',),tag='{'+NS['b']+'}Building'):
            counts['source_buildings_inspected']+=1
            gml_id=elem.get('{'+NS['g']+'}id')
            date=elem.findtext('c:creationDate','',NS)
            h=elem.findtext('b:measuredHeight',None,NS)
            exterior=elem.findall('b:lod1Solid//g:Polygon/g:exterior/g:LinearRing/g:posList',NS)
            rings=[triples(e) for e in exterior]
            elem.clear()
            while elem.getprevious() is not None: del elem.getparent()[0]
            if not rings:counts['source_without_lod1']+=1;continue
            low=min(p[2] for ring in rings for p in ring);high=max(p[2] for ring in rings for p in ring)
            bases=[r for r in rings if all(abs(p[2]-low)<.01 for p in r)]
            if not bases:counts['source_without_flat_base']+=1;continue
            for base in bases:
                geom=Polygon([(x,y) for x,y,_ in base])
                if not geom.intersects(envelope):continue
                if not geom.is_valid:geom=make_valid(geom);counts['repairs']+=1
                for poly in getattr(geom,'geoms',[geom]):
                    if poly.geom_type!='Polygon' or poly.area<.01 or not poly.intersects(envelope): continue
                    valid=h is not None and 0<float(h)<500
                    height=float(h) if valid else round(high-low,3)
                    if height<=0:counts['excluded_zero_height']+=1;continue
                    key=len(buildings)+1
                    counts['height_measuredHeight' if valid else 'height_lod1_zrange']+=1
                    counts['from_'+code]+=1;dates[date]+=1
                    buildings.append({'id':key,'ring':list(orient(poly,sign=1).exterior.coords)[:-1],'height':height})
                    provenance[key]=[code,gml_id,date,round(low,3),round(high,3),'measuredHeight' if valid else 'lod1_zrange']
    checks={'dataset':DATASET,'year':2025,'spec':'5.0','catalog':CATALOG,'bbox_intersects_m_EN':BBOX,
            'bbox_lon_lat':[ORIGIN[i%2]+p/SCALE[i%2] for i,p in enumerate(BBOX)],'origin_lon_lat':ORIGIN,'metres_per_degree_lon_lat':SCALE,'source_crs':'EPSG:6697',
            'source_files':files,'counts':dict(counts),'creationDates_of_extracted':dict(dates),'buildings':len(buildings)}
    for filename,data in [('buildings.json',buildings),('provenance.json',provenance),('source.json',checks)]:
        (args.out/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2 if filename=='source.json' else None)+'\n',encoding='utf8')
    print(json.dumps(checks,indent=2))
if __name__=='__main__':main()
