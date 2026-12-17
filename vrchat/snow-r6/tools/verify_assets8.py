"""Read back the r8 Unity overlay and compare it with the two WebGL buffers.

Use --base for a pristine generated r6.1 project outside this checkout. This
validator reads serialized files directly and never imports the geometry code.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'art'
PATCH = ROOT / 'Unity/Assets/Winter8'


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def load_yaml(source):
    return yaml.load(source, Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))


def guid(path):
    meta = path.with_name(path.name + '.meta')
    match = re.search(r'^guid: ([a-f0-9]{32})$', meta.read_text('utf8'), re.M)
    check(match and path.exists(), f'Missing asset or GUID for {path.name}')
    if path.suffix == '.asset' and path.parent.name == 'Meshes':
        key = f'sc2026/Assets/{path.parent.parent.name}/Meshes/{path.name}'
        check(match[1] == hashlib.sha256(key.encode()).hexdigest()[:32], f'Unexpected mesh GUID on {path.name}')
    return match[1]


def payload(path):
    check(re.fullmatch(r'Assets/Winter8/Meshes/[^/\\]+\.asset', path), f'Unexpected mesh path {path}')
    return PATCH / 'Meshes' / Path(path).name


def web(layer):
    table = read(ART / f'{layer}.json')
    buffer = np.memmap(ART / f'{layer}.bin', mode='r', dtype='<f4')
    cursor = 0
    rows = []
    for meta in table['meshes']:
        n = meta['count'] * 12
        check(meta['count'] % 3 == 0 and meta['offset'] == cursor * 4, meta['name'])
        rows.append(buffer[cursor:cursor+n].reshape(-1, 12))
        cursor += n
    check(cursor == len(buffer), f'{layer} stream length')
    return table, rows


def unity(path, wet=False):
    """Expand Unity's indexed mesh, undo the handedness change and restore ENU."""
    text = path.read_text('utf8')
    head, _, rest = text.partition('  m_IndexBuffer: ')
    hex_indices, _, data = rest.partition('\n')
    attrs, _, tail = data.partition('    _typelessdata: ')
    hex_vertices, _, footer = tail.partition('\n')
    check(hex_indices and hex_vertices, f'Empty geometry in {path.name}')
    mesh = load_yaml((head + attrs + footer).split('\n', 3)[3])['Mesh']
    check(mesh['m_Name'] == path.stem and len(mesh['m_SubMeshes']) == 1, path.name)
    sub = mesh['m_SubMeshes'][0]
    check(sub['topology'] == sub['firstByte'] == sub['baseVertex'] == 0, path.name)
    vertex = mesh['m_VertexData']
    expected = [3, 3, 0, 0, 2, 4, 4 if wet else 0] + [0]*7
    channels = vertex['m_Channels']
    check([c['dimension'] for c in channels] == expected, f'Unexpected channels in {path.name}')
    for i, channel in enumerate(channels):
        if expected[i]:
            check(channel['format'] == channel['stream'] == 0 and
                  channel['offset'] == sum(expected[:i])*4, f'Invalid layout in {path.name}')
    index = np.frombuffer(bytes.fromhex(hex_indices), dtype=('<u2', '<u4')[mesh['m_IndexFormat']])
    values = np.frombuffer(bytes.fromhex(hex_vertices), dtype='<f4').reshape(-1, sum(expected))
    check(values.nbytes == vertex['m_DataSize'] and np.isfinite(values).all(), path.name)
    check(len(values) == vertex['m_VertexCount'] == sub['vertexCount'], path.name)
    check(len(index) == sub['indexCount'] and len(index) % 3 == 0 and index.max() < len(values), path.name)
    box = mesh['m_LocalAABB']
    check(box == sub['localAABB'], f'Bounds mismatch in {path.name}')
    center, radius = (np.array([box[k][axis] for axis in 'xyz']) for k in ('m_Center', 'm_Extent'))
    check(np.all(radius > 0) and np.max(np.abs(values[:, :3]-center)-radius) < .001, path.name)
    if wet:
        # The projected street point lies between the panel and the observer.
        for axis in (0, 2):
            check(center[axis]-radius[axis] <= values[:, axis].min()-57.99 and
                  center[axis]+radius[axis] >= values[:, axis].max()+57.99, path.name)
        check(center[1]-radius[1] <= -.029, f'Projection misses street level in {path.name}')
    result = values[index.reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)]
    result[:, [1, 2, 4, 5]] = result[:, [2, 1, 5, 4]]
    return result


def identical(got, expected, label):
    # Include signed zeros in the comparison. No quantisation tolerance.
    check(got.shape == expected.shape and np.array_equal(got.view('<u4'), expected.view('<u4')),
          f'Corner data or winding mismatch in {label}')


def reflections(path, streams):
    triangles = np.vstack(streams).reshape(-1, 3, 12)
    xyz = triangles[:, :, :3]
    sides = xyz[:, 1:] - xyz[:, :1]
    cross = np.cross(sides[:, 0], sides[:, 1])
    double_area = np.sqrt(np.sum(cross*cross, axis=1))
    permitted = (double_area > 1.04) & (triangles[:, 0, 11] > .48) & (xyz[:, :, 2].max(axis=1) < 24)
    panels = triangles[permitted]
    decoded = unity(path, wet=True)
    identical(decoded[:, :12], panels.reshape(-1, 12), path.name)
    uv = panels[:, :, 6:8]
    bounds = np.column_stack((uv.min(axis=1), uv.max(axis=1)))
    identical(decoded[:, 12:], np.repeat(bounds, 3, axis=0), path.name + ' UV clip limits')
    return len(panels)


def wet_sources(new, layers, retained, prints):
    """Hide the superseded art only in the wet pass. Do not alter direct geometry."""
    allowed = {
        810: ('Salvage_05_print', [[144, 150]]),
        883: ('MarqueeChuo_print', [[0, 6], [12, 24]]),
        886: ('MarqueeCross_print', [[48, 54]]),
        892: ('MarqueeJunk_print', [[0, 6]]),
    }
    masks = {int(i): spans for i, spans in new.get('coveredWet', {}).items()}
    if masks or new['stats'].get('fittings', {}).get('marquee'):
        check(masks == {i: value[1] for i, value in allowed.items()},
              'Unexpected or incomplete reflection-only mask')
    result = []
    removed = 0
    for i in prints:
        row = retained[i]
        if i in masks:
            check(layers[i]['name'] == allowed[i][0], f'Wrong surface for reflection mask {i}')
            keep = np.ones(len(row), dtype=bool)
            for start, end in masks[i]:
                check(end <= len(row), f'Reflection range outside stream {i}')
                keep[start:end] = False
                removed += (end-start)//3
            row = row[keep]
        result.append(row)
    check(masks.keys() <= set(prints), 'Reflection mask on a non-print surface')
    return result, removed


def check_scene(city, replacements, patch_guids):
    """Resolve actual MeshFilter and renderer references, including inactive users."""
    scene = city / 'Scenes/City.unity'
    source = scene.read_text('utf8')
    sections = re.findall(r'^--- !u!\d+ &(-?\d+)\n(.*?)(?=^--- !u!|\Z)', source, re.M | re.S)
    docs = {int(key): load_yaml(body) for key, body in sections}
    kinds = Counter(next(iter(item)) for item in docs.values())
    names = [d['GameObject']['m_Name'] for d in docs.values() if 'GameObject' in d]
    check({'WinterJump', 'NightTrain', 'WinterSound'} <= set(names), 'Missing City anchors')
    check('[Winter R8] Street frontages' not in names, 'Use the unpatched City scene')
    spawns = [d['MonoBehaviour']['spawns'] for d in docs.values() if 'spawns' in d.get('MonoBehaviour', {})]
    check(len(spawns) == 1 and len(spawns[0]) == 4 and
          all('Transform' in docs[p['fileID']] for p in spawns[0]), 'Invalid spawns')
    users = {}
    for d in docs.values():
        if 'MeshFilter' in d:
            f = d['MeshFilter']
            users.setdefault(f['m_Mesh']['guid'], []).append(f['m_GameObject']['fileID'])
    check(not patch_guids.intersection(users), 'R8 mesh references already in City')
    for name in replacements:
        uid = guid(city / 'Meshes' / f'{name}.asset')
        check(len(users.get(uid, [])) == 1, f'Expected exactly one source filter for {name}')
        obj = docs[users[uid][0]]['GameObject']
        check(obj['m_Name'] == name and obj['m_IsActive'] and not obj['m_PrefabInstance']['fileID'], name)
        parts = {k: v for c in obj['m_Component'] for k, v in docs[c['component']['fileID']].items()}
        t = parts['Transform']
        check(not t['m_Father']['fileID'] and t['m_LocalPosition'] == dict(x=0, y=0, z=0) and
              t['m_LocalScale'] == dict(x=1, y=1, z=1) and
              t['m_LocalRotation'] == dict(x=0, y=0, z=0, w=1), f'Moved source {name}')
        renderer = parts['MeshRenderer']
        mat = 'reflection' if name == 'ReflectedPrint' else name.rsplit('_', 1)[1]
        mat_id = guid(city / 'Materials' / f'{mat}.mat')
        check(renderer['m_Enabled'] and not renderer['m_StaticBatchInfo']['subMeshCount'] and
              [m['guid'] for m in renderer['m_Materials']] == [mat_id], f'Material mismatch in {name}')
    return dict(sha256=sha(scene), spawns=len(spawns[0]), components=kinds, resolvedSwaps=len(replacements))


def check_plan(city, plan):
    guids = set()
    for file in [PATCH, *PATCH.rglob('*')]:
        if file.suffix == '.meta':
            continue
        check(file.suffix != '.unity', 'Scene included in overlay')
        uid = guid(file)
        check(uid not in guids, f'Duplicate asset GUID on {file.name}')
        guids.add(uid)
    for meta in city.rglob('*.meta'):
        check(guid(meta.with_suffix('')) not in guids, f'City GUID collision on {meta.name}')
    swaps, additions = {}, {}
    items = plan['replace'] + plan['add']
    paths = {payload(r['mesh']) for r in items}
    check(paths == set((PATCH / 'Meshes').rglob('*.asset')) and len(paths) == len(items),
          'Missing, duplicate or unassigned R8 mesh')
    for row in plan['replace']:
        name = Path(row['original']).stem
        check(row['original'] == f'Assets/City/Meshes/{name}.asset' and name not in swaps, name)
        swaps[name] = payload(row['mesh'])
    for row in plan['add']:
        path = payload(row['mesh'])
        if path.stem == 'FrontWet8':
            expected = 'Winter8/Materials/FrontWet.mat'
        else:
            mode = path.stem.rsplit('_', 1)[1]
            expected = 'Winter8/Materials/Front.mat' if mode == 'front' else f'City/Materials/{mode}.mat'
        check(row['material'] == 'Assets/' + expected, f'Unmatched material on {path.stem}')
        if expected.startswith('City/'):
            guid(city / 'Materials' / Path(expected).name)
        additions[path.stem] = path
    for mat, refs in (
        ('Front', ['Shaders/City.shader', 'Lighting/Spill.png', 'Lighting/Upper.png']),
        ('FrontWet', ['Shaders/WetPrint.shader', 'Textures/Asphalt.png']),
    ):
        text = (PATCH / 'Materials' / f'{mat}.mat').read_text('utf8')
        expected = {guid(city / p) for p in refs} | {guid(PATCH / 'Textures/Front.png')}
        check(set(re.findall(r'guid: ([a-f0-9]{32})', text)) == expected, f'Invalid dependencies on {mat}')
    return swaps, additions, check_scene(city, swaps, guids)


def check_supports(root):
    """R8 print skins need the R7 hardware to be present in the scene."""
    package = root / 'Unity/Assets/Winter7'
    names = {'Market7Gate_solid'}
    for zone in ('Arcade', 'ChuoNorth', 'ChuoSouth', 'JunkNorth', 'JunkSouth'):
        names.update(f'Market7{zone}_{mode}' for mode in ('print', 'solid'))
    names.update(f'Crowd7_{i:02}' for i in range(9))
    meshes = list((package / 'Meshes').glob('*.asset'))
    check({p.stem for p in meshes} == names and len({guid(p) for p in meshes}) == len(names),
          'Generate the R7 overlay before running this verification, or use --r7-base.')
    for rel in ('Editor/InstallDistrict.cs', 'Runtime/CrowdObserver.asset', 'Runtime/CrowdObserver.cs',
                'Materials/Crowd.mat', 'Shaders/Crowd.shader'):
        guid(package / rel)
    return len(names)


def verify(base, r7_base=ROOT):
    city = base / 'Unity/Assets/City'
    if not (city / 'Scenes/City.unity').exists():
        raise FileNotFoundError('Generate City first or pass --base pointing to a generated r6.1 project containing Unity/')
    plan_file = PATCH / 'plan.json'
    plan = read(plan_file)
    swaps, additions, scene = check_plan(city, plan)
    book = read(ROOT / 'Unity/Verification/assembly.json')
    old, source = web('city')
    new, extra = web('front8')
    fittings = new['stats'].get('fittings', {})
    if fittings.get('blade') or fittings.get('stock'):
        check(plan.get('requiresR7') is True, 'Missing R7 support dependency in plan.json')
    support_count = check_supports(r7_base) if plan.get('requiresR7') else 0
    check(sha(ART/'city.bin') == book['stats']['sourceSHA256'] == new['base'] and
          sha(ART/'city.json') == book['stats']['cityJSONSHA256'] and
          sha(ART/'front8.bin') == new['sha'], 'Inconsistent source or patch digest')
    layers = old['meshes']
    plus = {m['name']: row for m, row in zip(new['meshes'], extra)}
    check(len(plus) == len(extra), 'Duplicate additional stream')
    materials = {m['name']: m['material'] for m in new['meshes']}
    check(all(k.endswith('_' + mat) for k, mat in materials.items()), 'Inconsistent stream material')
    # Early exports used a single stream to refill an otherwise empty mesh.
    # A batch can now keep its own triangles and append ordered new streams.
    relocated = {}
    for name, value in new['relocated'].items():
        streams = [value] if isinstance(value, str) else value
        check(isinstance(streams, list) and all(isinstance(k, str) for k in streams),
              f'Expected a list of stream names for {name}')
        if streams:
            relocated[name] = streams
    cuts = {int(i): spans for i, spans in new['cuts'].items()}
    retained = list(source)
    removed = 0
    for i, spans in cuts.items():
        check(0 <= i < len(layers) and layers[i]['name'].startswith(('Zone', 'FacadeNorth')),
              f'Unexpected edit to source stream {i}')
        keep = np.ones(len(source[i]), dtype=bool)
        for start, end in spans:
            check(0 <= start < end <= len(keep) and start % 3 == end % 3 == 0 and keep[start:end].all(),
                  f'Overlapping or invalid triangle range in {i}')
            keep[start:end] = False
            removed += (end-start)//3
        retained[i] = source[i][keep]

    checked, touched = set(), set()
    old_total = reused = merged = 0
    for group in book['groups']:
        name = group['name']
        if not name.startswith('District_'):
            continue  # The 11 articulated commuter meshes use a different joint layout.
        ids = group['sourceIndices']
        decoded = unity(city / 'Meshes' / f'{name}.asset')
        identical(decoded, np.vstack([source[i] for i in ids]), name)
        old_total += len(decoded)//3
        checked.add(name)
        if name in relocated or not cuts.keys().isdisjoint(ids):
            material = group['material']
            check(name.endswith('_' + material) and all(layers[i]['material'] == material for i in ids),
                  f'Inconsistent original material on {name}')
            parts = [retained[i] for i in ids]
            reused += sum(len(row)//3 for row in parts)
            for key in relocated.get(name, []):
                check(key in plus, f'Missing or already consumed stream {key}')
                check(materials[key] == material, f'Wrong material for {key} in {name}')
                parts.append(plus.pop(key))
                merged += len(parts[-1])//3
            check(name in swaps, f'Missing replacement for {name}')
            identical(unity(swaps[name]), np.vstack(parts), name + ' replacement')
            touched.add(name)

    check(relocated.keys() <= touched, 'Unknown destination for relocated streams')
    check(set(swaps) == touched | {'ReflectedPrint'}, 'Unexpected substitution')
    check(set(additions) == set(plus) | {'FrontWet8'}, 'Unaccounted addition')
    for name, expected in plus.items():
        identical(unity(additions[name]), expected, name)
    prints = [i for i, m in enumerate(layers) if m['material'] == 'print']
    old_wet = reflections(city / 'Meshes/ReflectedPrint.asset', [source[i] for i in prints])
    added_prints = [v for m, v in zip(new['meshes'], extra) if m['material'] == 'print']
    added_fronts = [v for m, v in zip(new['meshes'], extra) if m['material'] == 'front']
    wet, hidden = wet_sources(new, layers, retained, prints)
    refit = reflections(swaps['ReflectedPrint'], wet + added_prints)
    front = reflections(additions['FrontWet8'], added_fronts)
    added = sum(len(v)//3 for v in extra)
    check(added == merged + sum(len(v)//3 for v in plus.values()), 'Missing or repeated stream')
    check(removed == new['stats']['removed'] and added == new['stats']['added'] and
          old_wet == book['stats']['reflectionTriangles'], 'Triangle totals disagree')
    unchanged = {key: sum(m['count']//3 for m in layers if m['name'].startswith(key))
                 for key in ('Shop', 'Platform', 'Guide', 'Marquee', 'Train')}
    return dict(
        passed=True, method='Decoded Unity scene references and indexed geometry against ENU web streams. '
        'Bitwise positions, normals, UVs, tint, triangle order and reflection UV limits. '
        'Excludes commuter rigs. No Unity Editor, rendering or play test.',
        requiresR7=bool(support_count), verifiedR7PackageMeshes=support_count,
        planSha256=sha(plan_file), sourceSha256=new['base'], webSha256=new['sha'], scene=scene,
        originalDistrictMeshes=len(checked), originalDistrictTriangles=old_total,
        removedTriangles=removed, unchangedDistrictTriangles=old_total-removed,
        unchangedTrianglesInReplacements=reused, protectedTrianglesByPrefix=unchanged,
        mergedStreams=len(extra)-len(plus), mergedTriangles=merged, mergeDestinations=len(relocated),
        addedGeometryTriangles=added, oldReflectionTriangles=old_wet,
        coveredWetInputTriangles=hidden, refittedPrintReflectionTriangles=refit,
        newAtlasReflectionTriangles=front,
        checkedReplacementMeshes=len(swaps), checkedAdditionalMeshes=len(additions),
        totalDeltaTriangles=added-removed+refit+front-old_wet,
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=ROOT, help='Generated r6.1 root containing Unity/Assets/City')
    parser.add_argument('--r7-base', type=Path, default=ROOT, help='Generated R7 root containing Unity/Assets/Winter7')
    parser.add_argument('--output', type=Path, help='Optional copy of the JSON report')
    args = parser.parse_args()
    report = json.dumps(verify(args.base, args.r7_base), indent=2) + '\n'
    if args.output:
        args.output.write_text(report, encoding='utf8')
    print(report, end='')
