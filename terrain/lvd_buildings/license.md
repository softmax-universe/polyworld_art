# LvD building assets

The owner confirmed the original nine models are AI-generated project assets
and CC0 on 2026-09-22. They are covered by the repository's root CC0 dedication.
Completed and construction models share `textures/buildings-atlas.png`.
Stone Circle also uses the existing `../rockgen/rock-trim-atlas.png`.
`manifest.json` records the completed exports. Construction models are
listed in `construction-manifest.json` with their placement offsets.

Both factions share the models in `models/`. `gold_mine.glb` is the timber
entrance, cart, and rails. The game attaches it to a pile of generated
RockGen boulders. Construction uses the foundation and wall models in
`models/construction/`; rubble uses generated rocks. These project assets
are covered by the same root CC0 dedication, with no models from the former
village or tower defense packs.

On 2026-11-30, the lumber mill was rebuilt procedurally in Blender as a
roofless lumber yard with exposed timber posts, a visible sawbench, and
stacked logs and boards. The completed model, matching construction stages,
and rendered portraits reuse the existing project-generated CC0 atlas and
faction trims. No external models or textures were added. The editable
recipe is `skills/scripts/modeling_buildings/buildings/build_scene.py`;
construction is derived by the adjacent `build_construction.py`.

On 2026-12-01, two procedural tower forms were added from approved project
concept sheets: an open timber observation platform with an exterior ladder,
and a roofless stone cannon tower with a crenellated crown. The observation
platform includes matching foundation and wall stages. The cannon reuses the
existing tower's lower masonry; the original `tower.glb` and its portraits
are retained for the archer tower. All new models and portraits reuse the
existing project CC0 atlas and faction trims, with no external model or
texture inputs. The recipe is
`skills/scripts/modeling_buildings/buildings/build_towers.py`; adjacent
workflow provenance records the approved concept hashes and authoring source.

On 2026-12-04, a compact Stone Circle was added from the approved project
concept. It contains one gray stone arch, four perimeter stones, an empty
paved center and a plain team banner draped over the lintel. The finished
model and its foundation and standing-stone construction stages use original
Polyworld RockGen geometry and the unchanged shared project CC0 rock trim.
Its cloth and vegetation reuse the LvD atlas. The cloth has a separate material for faction
color changes. Editable Blender source, references and provenance are in
`source/stone_circle/`; the recipe is
`skills/scripts/modeling_buildings/props/build_stone_circle.py`.
The subsequent ground revision removes the circular backing and curb, using
separate shallow flagstones with terrain visible between them. No ground disk
is exported in any construction stage. The paving refinement adds varied
widths, depths, rotations and offsets, with wider uneven gaps and chipped
corners and edge notches; the standing stones and banner remain unchanged.
The Sanctum (Stone Circle model) replaces the Church / Temple in Light vs Dark without
changing its simulation role or balance. Its base and eight faction portraits
are native renders of the game assembly; the RockGen stone keeps its original
atlas while the cloth uses the owning faction trim. Generation records are
in `source/stone_circle/portrait-render.json`.

The images in `portraits/` are rendered from the game's building
assemblies by `polyworld/tools/gen_lvd_buildings.nim`. The gold mine portrait
includes the generated rock pile. These derived project images are CC0 too.

The eight project-generated CC0 trim variants in `textures/factions/` keep
the same UV layout. Their manifest records each faction's color and theme.
The game applies one assigned faction trim to completed buildings and both
construction stages, and keeps the original atlas on neutral gold mines.
Faction portraits in `portraits/<faction>/` use those same trims and are
generated with `gen_lvd_buildings.nim --factions`.

On 2026-12-04, a rounded Lizard Den paddock was modeled from the approved
project concept, with a shallow muddy surface, rustic fence, overhead gate
beam, small hollow hut and feed trough. Finished and construction exports
reuse the unchanged shared project CC0 building trim and dirt terrain tile.
The existing bare lizard
is a separate preview inhabitant and is not included in the building mesh.
Editable source and provenance are in `source/lizard_den/`. The model now replaces the old stables visual in Light vs Dark, retaining
the existing gameplay role and adding a separate decorative baby lizard.
Native base and eight faction portrait records are in
`source/lizard_den/portrait-render.json`.

The Lizard Den hut roof uses the standard team-colored shingle trim.
