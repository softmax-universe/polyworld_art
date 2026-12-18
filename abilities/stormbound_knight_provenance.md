# Stormbound Knight ability icons

Historical initial grayscale generation record. The runtime artwork was
replaced with full-color illustrations; see [current provenance](reborn_color_provenance.md).

Original artwork created for Polyworld on 2026-12-17 by OpenAI image generation,
with prompts and art direction by the Polyworld coding assistant. No external
reference images, franchise images, models, or textures were used. Dedicated
under CC0-1.0 as original project-generated artwork; see ../LICENSE.

Four separate built-in imagegen calls were used, each requesting a transparent
square fantasy strategy ability icon. Common prompt: minimal rounded white 3D
clay sculpture; broad smooth forms; very slight pale gray shading; no textures;
readable at 32 pixels; one centered object, near-front view, generous padding;
truly transparent background; no text, letters, border, badge, floor, cast
shadow, watermark, tiny decoration, or franchise-specific design; only white
and neutral light gray on alpha.

Individual subjects:

- Thunderbrand: compact rounded throwing hammer with one broad lightning
  zigzag wrapping its head.
- Sweeping Edge: one broad rounded sword blade sweeping through a single thick
  crescent arc; three major shape groups.
- Rallying Cry: one simple rounded war horn with a wide bell and two broad
  short curved sound waves; three major shape groups.
- Titan's Might: one chunky clenched armored fist with one broad upward energy
  wedge behind it; strong silhouette; three major shape groups.

Finishing: skills/scripts/generating_icons/finish_icon.sh --grayscale trimmed
and scaled each output to a 128x128 RGBA canvas. center_icons.nim translated
visible content without resampling. verify_icons.sh --grayscale verified all
four files. Descriptions document their visible subjects and reusable uses.
The game uses the abilities/ paths; these are original tintable icons rather
than copies of any reference game's ability art.
