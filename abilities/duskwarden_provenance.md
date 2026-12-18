# Duskwarden ability icons

Historical initial grayscale generation record. The runtime artwork was
replaced with full-color illustrations; see [current provenance](reborn_color_provenance.md).

Original artwork created for Polyworld on 2026-12-17 by OpenAI image generation,
with prompts and art direction by the Polyworld coding assistant. No external
image, model, texture or franchise-art inputs were used. Original project art
is dedicated under CC0-1.0; see ../LICENSE.

Four separate built-in imagegen calls requested one original icon each.
Common prompt: Use case stylized-concept; fantasy strategy game tintable ability
icon; minimal rounded white 3D clay sculpture; broad smooth forms; very slight
pale gray shading; no textures; readable at 32 pixels; one centered object,
near-front view, square canvas, generous padding and truly transparent
background. No text, letters, border, badge, floor, cast shadow, watermark,
tiny decoration or franchise-specific design. Only white and neutral light
gray on alpha.

Individual subjects:

- Grave Coil: one broad curling ribbon of energy cradling a simple heart-shaped
  center, three large smooth shapes.
- Umbral Shell: one broad rounded shield enclosed by two separated curved shell
  halves, three large smooth shapes.
- Winterbrand: one short broad sword blade with a simple three-pronged frost
  crystal at its tip, four major smooth shape groups.
- Reclaimed Time: one simple rounded hourglass with a single broad curved
  returning arrow beside it, three major smooth shape groups.

Finishing used skills/scripts/generating_icons/finish_icon.sh --grayscale to
trim, scale and compose 128x128 RGBA files. center_icons.nim translated visible
content without resampling; verify_icons.sh --grayscale passed all four files.
Each icon has a matching reusable Markdown description. The game consumes the
abilities/ paths. No downloaded reference-game art is included.
