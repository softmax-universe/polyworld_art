# GotA Reborn wardrobe

Five original outfits fit the Polyworld Chargen humanoid. All 36 clothing,
hair and accessory modules use solid materials, modeled trim and groups of
smooth or hard normals. The only texture maps on the characters are Chargen
facial cutouts. All five characters share a 22-joint T-pose rig.

| Preset | Modules | Character triangles | Handheld triangles | Combined |
| --- | ---: | ---: | ---: | ---: |
| Iron Guardian | 6 | 15,904 | 800 | 16,704 |
| Venom Archer | 7 | 19,120 | 1,344 | 20,464 |
| Stormcaller | 8 | 19,862 | 1,084 | 20,946 |
| Frost Warden | 7 | 15,078 | 792 | 15,870 |
| Hexcaster | 8 | 13,992 | 2,020 | 16,012 |

Each character fits the 20,000 triangle budget. The separate handheld budget is 5,000 triangles. Counts exclude hidden parts.

## Swapping clothing

In GotA-Reborn-Wardrobe.blend, choose a hero in the scene selector.
Open a numbered garment collection in the Outliner, uncheck the current
piece and check another. Use one selection per slot. Bare restores the
skin for arms, legs, hands or feet. The scenes have independent clothing
selections. Editing a shared mesh or posing the armature affects every scene.
Use Material Preview for faces. Toggle the Guides collection and use
Numpad 1, 3 and Ctrl 1 to trace the front, right and back of each outfit.
Hide the Expression collection when tracing geometry in wireframe mode.

The Chargen pack contains a standalone manifest, rig, modules, portraits,
palettes and animation files. Each sidecar JSON names the meshes it supplies,
the underlying skin to hide, and any nodes that inherit skin color. Select by
category and item name. The Hand slot controls gloves and cuffs. Left hand and
Right hand control held props separately. The runtime presets keep the weapons
from the earlier roster. The tracing exports have empty hands to match the art.
The five portable GLBs open in a static A pose and include eleven game clips.
Use the wardrobe file or the Chargen modules for swaps.

The six common slots are Chest, Back, Belt, Hand, Leg and Foot. Hair,
Beard and Headgear add character-specific options. The clothes fit the shared
body. Wide layers can intersect when mixed, especially Stormcaller's trousers
under Iron Guardian's apron. Use slimmer trousers with that apron or adjust
its flare in Blender. During deep crouches the hair can cover the upper
crystal on Frost Warden or part of the lower drum bracket on Stormcaller.
Existing handheld props can intersect loose fabric during attack animations.

## Judge review

An independent reviewer compared all 15 orthographic views to the approved
turnarounds and inspected the visible-edge overlays, clothing swaps and
sampled movement in the game renderer. All five models passed the final
review. The updated Guardian apron clears his knees in the reviewed walk and
crouch. Stormcaller's drum frame follows his head as he bends forward.
Hexcaster's tails stay above the floor during the tested crouch.

Venom Archer has slightly fuller hair and a deeper dart belt than the drawing.
Frost Warden has a shorter collar and fuller hair. The common rig also affects
hand and chin positions. The gallery lets you compare the sheets directly.
The review covers sampled poses and combinations. The wide trousers and apron
are a known fit exception. Stormcaller's handheld lightning can cross his
trousers in spell and death poses. These props are optional.

## Source and review

The following paths are relative to characters/chargen/source/gota/reborn_outfits
in the Polyworld art repository. Each adjacent hero folder contains turnaround.png,
hero.blend, parts.json, preset.json and verification.json. The .blend files
keep the master rig and its hidden source shapes. The combined wardrobe is
the presentation file with the selected tinted faces and switchable layers.

The source scripts model new meshes in Blender against the project's approved
orthographic sheets. Each sheet used an original costume painting, the
Polyworld A-pose guide and existing project eye, brow and mouth references.
The built-in image generation tool produced the reference art. See
[the design prompts](concept_prompts.md) for the creation history. The
model renders and visible-edge overlays use the exported geometry itself.
The projection keeps a single scale and camera per sheet, so proportional
differences remain visible. It excludes the transparent facial carrier grids.

Iron Guardian's 08 Stern and 11 Toothy grin use new fitted projection grids
with the original sprites. Stormcaller pairs 07 Simple eyes with white 11 Bushy
brows to avoid doubled eyebrows. The other facial choices follow the approved
sheets. Venom Archer uses a new Chartreuse pupil palette entry.

## Reproduction

With Blender 5.2 and Python with Pillow, run the following from this folder.
The earlier reborn_kitbash folder is a historical recipe. Its hand selections
are reused here. Running its builder will restore the earlier costumes.

```sh
for hero in iron_guardian venom_archer stormcaller frost_warden hexcaster
do
  blender -b --factory-startup --python-exit-code 1 --python ../../scripts/gota_common.py -- "$hero"
  blender -b --factory-startup --python-exit-code 1 --python ../../scripts/finalize_gota.py -- "$hero"
done
python3 -B register.py
python3 -B verify_outfits.py
python3 -B ../../scripts/verify_clean.py
python3 -B ../../scripts/test_packs.py
```

Use absolute paths for POLYWORLD, RAW and OUT. POLYWORLD points to the Nim
checkout with the GotA character renderer. RAW and OUT are separate export
directories. Build the export helper from that checkout with its normal
compiler configuration. The same model geometry feeds the wardrobe, gallery,
turnarounds and portable downloads.

```sh
HERE="$PWD"
mkdir -p "$RAW" "$OUT"
cd "$POLYWORLD"
mkdir -p tmp
BUILD=$(mktemp -d tmp/gota-outfits.XXXXXXXX)
cp "$HERE/export_heroes.nim" "$BUILD/"
nim check --path:. --path:tools --path:experiments/chargen -d:nimNoLentIterators "$BUILD/export_heroes.nim"
nim c --path:. --path:tools --path:experiments/chargen -d:nimNoLentIterators --out:"$RAW/export_heroes" "$BUILD/export_heroes.nim"
cd "$HERE"
"$RAW/export_heroes" --empty-hands ../../.. "$RAW"
python3 -B portable.py "$RAW" "$OUT" --a-hold
python3 -B verify_outfits.py --zip "$OUT/GotA-Reborn-Chargen.zip"
blender -b --factory-startup --python-exit-code 1 --python render_turnarounds.py -- "$RAW" "$OUT"
blender -b --factory-startup --python-exit-code 1 --python build_workshop.py -- "$RAW" "$OUT/GotA-Reborn-Wardrobe.blend"
blender -b "$OUT/GotA-Reborn-Wardrobe.blend" --python-exit-code 1 --python verify_workshop.py -- "$RAW"
blender -b "$OUT/GotA-Reborn-Wardrobe.blend" --python-exit-code 1 --python lineup.py -- "$OUT/wardrobe.png"
python3 -B gallery.py "$OUT"
```

## Credits

Softmax / Polyworld contributors created the artwork and procedural models
from the project's original designs, Chargen humanoid and facial graphics.
Original art is CC0-1.0 under LICENSE. Authoring code uses LICENSE-CODE (MIT).
The existing Quaternius Universal Animation Library standard clips retain
their CC0 notice in animations/quaternius/universal_standard/README.txt
or Quaternius.txt in the Chargen export. No external game art was imported.
