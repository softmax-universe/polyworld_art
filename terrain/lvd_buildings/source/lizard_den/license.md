# Lizard Den

Original Polyworld project artwork, dedicated under CC0-1.0 in the repository
LICENSE. Procedurally modeled in Blender on 2026-12-04 from the user-approved
imagegen concept. The subsequent four-view reference was generated with the
built-in imagegen tool; the approved concept remains authoritative.

The model reuses the unchanged project CC0 buildings-atlas.png for its painted
wood, cloth and vegetation. The broad ground cover reuses the unchanged
project dirt-road-1.rgb.png terrain tile. No external inputs were used.
The source keeps separately editable fence, gate, hut and trough components;
the exports have a common ground-level pivot and matching construction stages.
The hut roof uses the standard team roof shingle region of the shared atlas,
with timber edges and underside. Roof material and UVs were revised at the
user request; geometry and construction stage exports are unchanged.

The Lizard Den now replaces the old stables model in Light vs Dark. Its
existing StablesBuilding simulation role, costs, training, research, hit points
and footprint are retained. The neutral and eight faction portraits use the
native game assembly; generation records are in `portrait-render.json`.

The Lizard Den now replaces the old stables model in Light vs Dark. Its
existing StablesBuilding simulation role, costs, training, research, hit points
and footprint are retained. The neutral and eight faction portraits use the
native game assembly; generation records are in `portrait-render.json`.

The existing CC0 bare animated lizard is rendered separately at baby scale.
Its game wandering is presentation-only and does not alter the simulation.
It is not modified or included in the static building meshes. The existing
creature's own notice is characters/mounts/source/lizard/license.md.

The recipe is skills/scripts/modeling_buildings/props/build_lizard_den.py.
Authoring and validation code use the repository LICENSE-CODE (MIT).
Exact inputs, hashes and review records are recorded in provenance.json.
