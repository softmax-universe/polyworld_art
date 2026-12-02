# LvD catapult game asset

This catapult variant is original Polyworld project artwork created on
2026-12-02. The artwork is dedicated under CC0-1.0, as documented in the
repository's root `LICENSE`. Its procedural authoring code is covered by
the repository's MIT `LICENSE-CODE`.

The model derives from the approved project catapult and original mechanical
animation, covered by `vehicles/source/catapult/license.md` and
`vehicles/source/catapult/animation-license.md`. The painted building atlas
retains the notices in `terrain/lvd_buildings/license.md` and root `LICENSE`.

The game variant adds original gameplay clips and an explicit handoff to the
game's projectile. A neutral cloth texture is generated deterministically
from the existing atlas by setting each pixel's RGB channels to its maximum
original RGB value. That derivative is assigned only to the cloth surfaces
for runtime faction tinting. No third-party asset or motion is imported.

The approved standalone catapult assets and shared atlas remain unchanged.
`provenance.json` records the exact dependencies, texture transformation,
animation metadata, authoring recipe and output digests.
