"""Assemble five GotA outfits solely from existing rigged library parts."""
import copy
import json
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[3]
RECIPES = [
    ('Iron Guardian', 'Death Knight', dict(skin=17, hairColor='Chestnut', pupilColor='Amber'), {
        'Headgear': 'Gota Berserker gold crest',
        'Leg': 'Vanguard Knight legs', 'Foot': 'Vanguard Knight boots',
        'Belt': 'Gota Berserker hexagon belt',
        'Right hand': 'Berserker axe', 'Left hand': 'None'}),
    ('Venom Archer', 'Ranger', dict(hairColor='Jet black', pupilColor='Green'), {
        'Hair': 'None', 'Chest': 'Gota Demon Hunter harness',
        'Leg': 'Gota Demon Hunter leggings', 'Foot': 'Gota Demon Hunter boots',
        'Belt': 'Gota Druid Warden hexagon belt', 'Eyes': '14 Angular'}),
    ('Stormcaller', 'Arcanist', dict(skin=17, hairColor='White', pupilColor='Blue'), {
        'Hair': 'Zeus hair', 'Beard': 'Zeus beard', 'Headgear': 'Zeus laurel crown',
        'Belt': 'Zeus belt', 'Right hand': 'Zeus lightning bolt',
        'Left hand': 'Zeus lightning orb'}),
    ('Frost Warden', 'Lich', dict(skin=20, hairColor='White', pupilColor='Blue'), {
        'Headgear': 'Gota Arcanist circlet', 'Hair': '12 Wolf cut',
        'Eyes': '04 Calm', 'Brow': '01 Soft arch',
        'Belt': 'Gota Arcanist amethyst belt'}),
    ('Hexcaster', 'Warlock', dict(skin=20, hairColor='Soft black', pupilColor='Green', hatColor='Purple'), {
        'Headgear': 'Gnome pointed', 'Left hand': 'Hades soul',
        'Right hand': 'Druid staff', 'Belt': 'Gota Lich diamond belt'}),
]


def build():
    path = LIBRARY / 'manifest.json'
    manifest = json.loads(path.read_text())
    originals = {p['name']: p for p in manifest['presets']}
    names = {r[0] for r in RECIPES}
    presets = []
    for name, donor, colors, replacements in RECIPES:
        preset = copy.deepcopy(originals[donor])
        preset.update(name=name, group='Gota Reborn', **colors)
        preset.pop('skinRgb', None)
        choices = {p['category']: p for p in preset['parts']}
        for category, item in replacements.items():
            choices[category] = dict(category=category, item=item)
        preset['parts'] = list(choices.values())
        presets.append(preset)
    manifest['presets'] = [p for p in manifest['presets'] if p['name'] not in names] + presets
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    review = {'entries': [], 'heroes': [dict(slug=p['name'].lower().replace(' ', '_'),
        family='Gota Reborn', rank=0, scale=1.75, skinRgb=[],
        weapons='Existing equipment', preset=p) for p in presets]}
    (Path(__file__).parent / 'review_roster.json').write_text(json.dumps(review, indent=2) + '\n')
    print('Registered:', ', '.join(p['name'] for p in presets))


if __name__ == '__main__':
    build()
