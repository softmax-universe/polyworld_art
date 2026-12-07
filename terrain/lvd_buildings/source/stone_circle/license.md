# Stone Circle

Original Polyworld project artwork, dedicated under the repository's CC0-1.0
license in `../../../../LICENSE`. Created on 2026-12-04 with Codex procedural
Blender modeling from the user-approved project imagegen concept.

The revised stone geometry comes from Polyworld's own RockGen API, retaining
its flat polygonal planes, chipped-edge UV bands, sparse cracks and vertex
shading. Stone uses the unchanged project CC0 rock trim at
`../../../rockgen/rock-trim-atlas.png`. The plain team banner and small
vegetation details reuse `../../textures/buildings-atlas.png`. No third-party
models or textures were used. The original concept references were generated
with the built-in imagegen tool; this revision required no new image generation.

The editable source retains separate stone and cloth geometry. Finished and
construction exports share a ground-level footprint-center origin. The banner
has a separate material so team color can change without recoloring the stone.
The circular backing disk and curb have been removed. Twenty-one shallow,
separate flagstones now rest directly on terrain, with wider, uneven open
ground between them. Their sizes, rotations and offsets vary, and their
perimeters have clipped corners and angular edge notches. The approved upper stone and banner geometry is preserved and lowered
onto the ground as one assembly. No terrain surface is included in the asset.
The Sanctum (Stone Circle model) now replaces the Church / Temple in Light vs Dark. The
existing ChurchBuilding simulation identifier, construction, caster training,
research, costs and hit points are retained. The base and eight faction
portraits are native game renders, recorded in `portrait-render.json`.

The rebuild scripts are
`skills/scripts/modeling_buildings/props/export_stone_circle_rocks.nim` and
`skills/scripts/modeling_buildings/props/build_stone_circle.py` in the art
repository. The saved component JSON includes exact generator recipes and
seeds, so Blender can rebuild from the recorded geometry. Authoring and
validation code is covered by `LICENSE-CODE` (MIT). Exact inputs, dependencies,
generator source hashes and export records are in `provenance.json`.
