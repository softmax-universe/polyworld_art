"""Install the five outfits in both live inventories. Keep gameplay weapons."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIBRARY = HERE.parents[2]
HEROES = ('iron_guardian', 'venom_archer', 'stormcaller', 'frost_warden', 'hexcaster')
PROPS = ('Left hand', 'Right hand')


def read(path):
    return json.loads(path.read_text())


def replace(items, entry):
    """Preserve the existing order, including the in-game lineup."""
    indices = [i for i, item in enumerate(items) if item['name'] == entry['name']]
    if not indices:
        items.append(entry)
        return
    index, = indices
    for key in ('group', 'id'):
        assert entry.get(key) == items[index].get(key), entry['name']
    items[index] = entry


def main():
    runtime = LIBRARY / 'manifest.json'
    authoring = LIBRARY / 'source/manifest.json'
    game, source = read(runtime), read(authoring)
    slots = {c['key']: c['items'] for c in source['categories']}
    previous = read(HERE.parent / 'reborn_kitbash/review_roster.json')
    weapons = {h['slug']: {p['category']: p['item'] for p in h['preset']['parts']
                           if p['category'] in PROPS} for h in previous['heroes']}
    for hero in HEROES:
        folder = HERE.parent / hero
        preset = read(folder / 'preset.json')
        for choice in preset['parts']:
            if choice['category'] in PROPS:
                choice['item'] = weapons[hero][choice['category']]
            if hero == 'iron_guardian' and choice['category'] in ('Brow', 'Mouth'):
                slot = choice['category']
                directory = {'Brow': 'eyebrows', 'Mouth': 'mouths'}[slot]
                variant = read(LIBRARY / directory / ('gota_iron_guardian_' + slot.lower() + '.json'))
                assert choice['item'] == variant['name']
                replace(slots[slot], variant)
        for part in read(folder / 'parts.json'):
            category = part.pop('category')
            assert part == read(LIBRARY / (part['id'] + '.json'))
            replace(slots[category], part)
        for inventory in (game, source):
            replace(inventory['presets'], preset)
    for path, inventory in ((runtime, game), (authoring, source)):
        data = json.dumps(inventory, indent=2) + '\n'
        if data != path.read_text():
            path.write_text(data)
            print('Updated', path)


if __name__ == '__main__':
    main()
