# GotA Reborn: five existing-part hero assemblies

These are five new runtime presets, assembled exclusively from the current
Polyworld modular library. No new mesh, texture, purchased asset or reference
map artwork is used. Existing skeletons, part weights and animations are retained.
The original ten GotA presets and both god presets are unchanged.

| Preset | Main reused components |
| --- | --- |
| Iron Guardian | Death Knight cuirass/cape, Vanguard legs/boots, Berserker crest/belt and one axe |
| Venom Archer | Ranger hood/bow/quiver, Demon Hunter harness/legs/boots, Druid belt |
| Stormcaller | Arcanist robe, Zeus hair/beard/crown/belt and lightning equipment |
| Frost Warden | Lich robe/legs/boots/staff/orb, Arcanist hair/circlet/belt |
| Hexcaster | Warlock robe, purple pointed gnome hat, Druid staff, Hades soul, Lich belt |

Regenerate only these five presets and the review input:

```
python3 characters/chargen/source/gota/reborn_kitbash/build_presets.py
```

From the Polyworld game repository, render front/back/walk evidence with
`experiments/chargen/render_cta.nim review_roster.json <output>` and generate
transparent portraits with `tools/profile_glb.nim <manifest.json>:<preset>`.
Use `-d:nimNoLentIterators` with the current Nim compiler for the portrait tool.
The game-side `export_kitbash_heroes.nim` exports the runtime assemblies to GLB.

Visible triangle counts: Iron Guardian 18,264; Venom Archer 19,092;
Stormcaller 17,171; Frost Warden 19,142; Hexcaster 18,350. All are below 20,000.
Front/back/walk renders were inspected. The game character checks pass for
all fifteen heroes, including grounding, height, animation poses and weapon tips.
The existing character test was updated to recognize the already-melee Grove
Sentinel's staff alongside blades and axes. This changes no gameplay.

The assembled artwork and portraits retain the existing library's CC0-1.0
terms. The rigged parts, generated faces, clothing and equipment are project art;
the Quaternius Standard animations retain their existing CC0 notice. Preserve
`characters/chargen/license.md` and the animation source notices. Authoring code
uses the repository MIT code license. Review GLBs and sheets are local artifacts,
not new runtime dependencies. No independent judge agent was used.
