"""Audit selected modules and optionally package an independent Chargen library."""
import argparse
import math
import shutil
import sys
import tempfile
from pathlib import Path

from register import HERE, LIBRARY, HEROES, PROPS, read

sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
import glbs
from pack import inventory, packLibrary
from verify_gota import audit, values


def check_mesh(path):
    doc, blob = glbs.read(path)
    skin, = doc['skins']
    assert len(skin['joints']) == 22, path
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            attrs = primitive['attributes']
            assert 'WEIGHTS_1' not in attrs, path
            for n in values(doc, blob, attrs['NORMAL']):
                assert abs(math.hypot(*n) - 1) < .001, path
            pos = values(doc, blob, attrs['POSITION'])
            indices = iter(i[0] for i in values(doc, blob, primitive['indices']))
            for i, j, k in zip(indices, indices, indices):
                x, y, z = [a - b for a, b in zip(pos[j], pos[i])]
                u, v, w = [a - b for a, b in zip(pos[k], pos[i])]
                assert math.hypot(y*w-z*v, z*u-x*w, x*v-y*u) > 1e-12, path


def verify():
    live = read(LIBRARY / 'manifest.json')
    source = read(LIBRARY / 'source/manifest.json')
    choices = {(key, part['name']): part for key, _, part in inventory(LIBRARY, live).values()}
    ids, new = set(), set()
    for slug in HEROES:
        folder = HERE.parent / slug
        hero = read(folder / 'preset.json')
        preset, = [p for p in live['presets'] if p['name'] == hero['name']]
        assert preset in source['presets']
        equipped = {p['category']: p['item'] for p in preset['parts']}
        for part in hero['parts']:
            key = part['category']
            if key not in PROPS:
                assert equipped[key] == part['item']
        modules = read(folder / 'parts.json')
        slots = set()
        for part in modules:
            key = part.pop('category')
            assert key not in slots and part['id'] not in new
            assert part == choices[key, equipped[key]]
            assert part in next(c['items'] for c in source['categories'] if c['key'] == key)
            assert set(part.get('skinNodes', [])) <= set(part['nodes'])
            assert part['files'] == [part['id'] + '.glb']
            check_mesh(LIBRARY / part['files'][0])
            new.add(part['id'])
            slots.add(key)
        assert {'Chest', 'Hand', 'Belt', 'Foot', 'Leg', 'Back'} <= slots
        visible, hidden, props = set(live['base']), set(), set()
        counts = {}
        for slot, name in equipped.items():
            if name in ('', 'None'):
                continue
            item = choices[slot, name]
            ids.add(item['id'])
            visible.update(item['nodes'])
            hidden.update(item.get('hides', []))
            if slot in PROPS:
                props.update(item['nodes'])
            for file in item['files']:
                counts.update(audit(LIBRARY / file, item['id'] in new or slot in PROPS))
        visible -= hidden
        verification = read(folder / 'verification.json')
        assert 'GotaSkinLower' not in visible
        assert {n: counts[n] for n in visible - props} == verification['nodes']
        total = sum(counts[n] for n in visible - props)
        gear = sum(counts[n] for n in visible & props)
        assert total == verification['triangles'] < 20000 and gear < 5000
        print(slug, len(slots), 'modules,', total, 'character triangles,', gear, 'prop triangles')
    assert len(new) == 36
    return sorted(ids)


def package(ids, output):
    """Use project packing rules, retaining the individual face cutouts and masks."""
    art = LIBRARY.parents[1]
    with tempfile.TemporaryDirectory(dir=output.parent) as stage:
        root = Path(stage) / 'GotA-Reborn-Chargen'
        report = packLibrary(LIBRARY, root, ids, atlas=False)
        # The minimal built-in Base preset also qualifies for an empty selection.
        roster = [p for p in read(root / 'manifest.json')['presets'] if p.get('group') == 'Gota Reborn']
        assert {p['name'] for p in roster} == {read(HERE.parent / h / 'preset.json')['name'] for h in HEROES}
        for slug in HEROES:
            portrait = slug + '.profile.png'
            (root / 'portraits').mkdir(exist_ok=True)
            shutil.copy(LIBRARY / 'portraits' / portrait, root / 'portraits' / portrait)
        shutil.copy(art / 'LICENSE', root)
        shutil.copy(art / 'animations/quaternius/universal_standard/README.txt',
                    root / 'Quaternius.txt')
        shutil.copy(HERE / 'README.md', root)
        print(report)
        shutil.make_archive(str(output.with_suffix('')), 'zip', stage, root.name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--zip', type=Path)
    args = cli.parse_args()
    selected = verify()
    if args.zip:
        assert args.zip.suffix == '.zip'
        package(selected, args.zip)
