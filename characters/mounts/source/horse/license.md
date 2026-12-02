# LvD horse model

This horse is original Polyworld project artwork created on 2026-12-01.
The artwork is dedicated under CC0-1.0, as documented in the repository's
root `LICENSE`. The procedural Blender authoring code is covered by the
repository's MIT `LICENSE-CODE`.

The modeling reference is the project's generated mounted-knight turnaround.
It was created with the built-in imagegen tool from a written description of
the existing Vanguard Knight style and a chestnut horse. The saved reference
and exact prompt are `concept.png` and `concept-prompt.txt`. The reference's
rider is not part of the exported horse geometry.

The horse geometry and removable tack were authored procedurally with the
Blender Python API. The diffuse atlas was generated specifically for the
horse and its tack with built-in imagegen. Its exact prompt is preserved in
`horse-atlas-prompt.txt`, and the texture is `../../textures/horse-atlas.png`.
No third-party meshes, rigs, animations or textures were imported.

`provenance.json` records the authoring inputs, outputs and file digests.
The editable Blender file and exported GLBs retain the same project license.
The source scene preserves the reference and editable modeling operations;
the runtime models contain only the horse and the selected tack.
