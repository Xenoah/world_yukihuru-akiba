"""Verify the isolated dressing against original boxes, art and walk polylines.

Run python -B tools/verify_shop_scene.py [--city art/city.json].
When district7.json exists beside the city, compare the saved overlay and
Unity mesh assets too. No file changes, physics simulation or Editor needed.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import numpy as np
import shapely as sh
import shop_scene
from mesh import D, ROOT, streams, rect


def check_anchors(d, data):
    """Check fascia and stock centres against the actual base print surfaces."""
    panels = []
    for m in d['meshes']:
        if m['material'] != 'print' or m['name'].startswith('Market7'):
            continue
        start = m['offset']//48
        panels.append(data[start:start + m['count']].reshape(-1,6,12))
    panels = np.concatenate(panels).astype(float)
    errors = []
    for tile, count, anchors in [('H',16,shop_scene._JUNK + shop_scene._CHUO),
                                  ('S',8,shop_scene._SHELVES)]:
        origins = [rect(tile, i)[:2] for i in range(count)]
        valid = np.any([np.isclose(panels[:,0,6:8], uv).all(axis=1) for uv in origins], axis=0)
        centres = panels[valid,:,:2].mean(axis=1)
        normals = panels[valid,0,3:5]
        for x, y, angle, *_ in anchors:
            distances = np.linalg.norm(centres - (x,y), axis=1)
            i = distances.argmin()
            errors.append(distances[i])
            assert distances[i] < .008 and np.dot(normals[i],
                   (np.sin(np.radians(angle)), -np.cos(np.radians(angle)))) > .999999, (x,y)
    return dict(n=len(errors), max_offset_m=round(float(max(errors)),6))


def check_unity(asset, a):
    """Read actual Unity index and vertex bytes. Restore source winding and axes."""
    text = asset.read_text()
    def field(k):
        return bytes.fromhex(text.split(k+': ',1)[1].splitlines()[0])
    ix = np.frombuffer(field('m_IndexBuffer'),dtype='<u2').reshape(-1,3)
    v = np.frombuffer(field('_typelessdata'),dtype='<f4').reshape(-1,12)
    src = v[ix[:,[0,2,1]].ravel()][:,[0,2,1,3,5,4,6,7,8,9,10,11]]
    assert np.array_equal(src,a), asset.name


def verify(city, walk):
    city = city.resolve()
    d = json.loads(city.read_bytes())
    baseline = deepcopy(D)
    assert not streams
    shop_scene.build()
    assert D == baseline
    counts, low, heights = {}, [], []
    saved = {m['name']: m for m in d['meshes'] if m['name'].startswith('Market7')}
    data = np.memmap(city.with_suffix('.bin'), '<f4', 'r').reshape(-1,12)
    anchors = check_anchors(d,data)
    overlay = city.with_name('district7.json')
    unity = city.parents[1]/'Unity/Assets/Winter7/Meshes'
    compare_unity = not saved and overlay.is_file()
    if compare_unity:
        saved = {m['name']:m for m in json.loads(overlay.read_bytes())['meshes']
                 if m['name'].startswith('Market7')}
        data = np.memmap(overlay.with_suffix('.bin'), '<f4', 'r').reshape(-1,12)
    if compare_unity or saved:
        assert len(saved) == len(streams)
    for (name, mat), values in streams.items():
        key = name + '_' + mat
        assert name.startswith('Market7') and mat in ('print','solid')
        a = np.frombuffer(values, dtype='<f4').reshape(-1,12)
        if saved:
            m = saved[key]
            j = m['offset']//48
            if compare_unity:
                assert m['stride']==12
                check_unity(unity/(key+'.asset'),a)
            assert m['material'] == mat and np.array_equal(a, data[j:j+m['count']])
        assert np.isfinite(a).all() and a[:,6:11].min() >= 0 and a[:,6:11].max() <= 1
        t = a[:,:3].reshape(-1,3,3).astype(float)
        n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
        assert np.all(np.linalg.norm(n, axis=1) > 1e-6)
        n /= np.linalg.norm(n, axis=1)[:,None]
        assert (n*a[::3,3:6]).sum(axis=1).min() > .999
        counts[key] = len(t)
        bottom = t[:,:,2].min(axis=1)
        low.append(t[bottom < 2.5])
        if (bottom >= 2.5).any():
            heights.append(float(bottom[bottom >= 2.5].min()))
    assert sum(counts.values()) <= 11000 and len(counts) <= 12
    t = np.concatenate(low)
    remaining = t
    # All three corners must fit in a single oriented (convex) collider.
    for b in d['boxes']:
        dx, dy, dz = (remaining - b['center']).transpose(2,0,1)
        a = np.radians(b['angle'])
        c, s = np.cos(a), np.sin(a)
        local = np.stack([dx*c+dy*s, dy*c-dx*s, dz], axis=2)
        contained = np.all(abs(local) <= np.asarray(b['size'])/2 + 1e-5, axis=(1,2))
        remaining = remaining[~contained]
        if not len(remaining):
            break
    assert not len(remaining), (len(remaining),remaining[0])
    # Convex hull also handles vertically edge-on triangles.
    tree = sh.STRtree(sh.convex_hull(sh.multipoints(t[:,:,:2])))
    routes = json.loads(walk.read_bytes())
    assert routes['passed'] and len(routes['paths']['junk']) == 39
    groups = {k:[sh.LineString(leg['path']) for leg in legs]
              for k,legs in routes['paths'].items()}
    groups['legacy_npc'] = [sh.LineString([w['start'][:2],w['end'][:2]]) for w in d['walkers']]
    groups['shop_doors'] = [sh.Point(v['entrance'][:2]) for v in d['venues']]
    groups['spawn_points'] = [sh.Point(p[:2]) for p in d['spawns']]
    distances = {}
    for key, lines in groups.items():
        _, dist = tree.query_nearest(lines,return_distance=True)
        assert dist.min() >= .5, (key,dist.min())
        distances[key] = dict(n=len(lines), minimum_m=round(float(dist.min()),4))
    return dict(checked_anchors=anchors,saved_meshes_compared=len(saved),
                unity_meshes_compared=len(saved) if compare_unity else 0,triangles=sum(counts.values()),
                streams=counts,inside_existing_boxes=len(t),overhead_minimum_z=round(min(heights),4),
                low_geometry_clearance=distances)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city',type=Path,default=ROOT/'art/city.json')
    parser.add_argument('--walk',type=Path,default=ROOT/'checks/walk.json')
    args = parser.parse_args()
    print(json.dumps(verify(args.city,args.walk),indent=2))
