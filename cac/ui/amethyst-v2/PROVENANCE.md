# Artwork and font provenance

The approved native 1448×1086 reference is copied unchanged from `exec-f873fe31-fb27-4248-b32c-275722719d6a.png` to `reference/approved.png`.

The production PNG frames retain its actual painted RGB edge artwork. The exporter applies a geometric extraction mask and removes a dark matte into straight alpha. It does not draw replacement border geometry. The separate face layer is a low-alpha amethyst/lavender tint requested by the user; it is not a fake opaque glass texture or baked star field. Glyphs are extracted from the same reference, with near-white highlights retained and isolated star specks rejected. They are not redesigned in a font icon set or SVG.

The image-generation attempts to cut out the entire sheet produced artifacts. Those outputs are rejected and absent from the release.

`preview/assembled.png` is composed by the included renderer from actual exported control/glyph PNGs, with freshly typeset functional labels. The top palette/title strip and bottom explanatory footer are copied from the approved sheet as **review chrome only**, not production assets. The background is an unobstructed crop of an existing CaC deck-screen capture, preserved separately for preview reproducibility. The runtime should keep its existing animated sky.

Gelasio was obtained from the official Google Fonts repository:

- https://github.com/google/fonts/tree/main/ofl/gelasio
- Variable source: `Gelasio[wght].ttf`, preserved here as `fonts/Gelasio-Variable.ttf`.
- Static 400/700 instances were exported with FontTools for the existing Pixie renderer. The included OFL notice applies to both.
- Original license: `fonts/Gelasio-OFL.txt`.

The Rubik helper font and OFL notice are copied unchanged from the project's existing artwork. Existing card fonts and binder materials are untouched. No central asset-license registry or runtime shader was edited.

## Thread 3 hint panel

The approved hint-panel concept is `exec-39bfb12a-8104-4156-a8fb-5aa271d88714.png`. Its text-free transparent rim was generated as `exec-7e21e26f-0954-4663-b4a3-f6322400ea3c.png`. `tools/stage_hint_panel.py` isolates the connected painted border, removes negligible alpha speckle and exports `frames/match-hint.png` plus an independent `faces/match-hint.png`.

`hint-panel.json` records body bounds, fixed corner caps, the 0.25 raster scale and the single 65% opaque dark amethyst face. Only quiet middle strips stretch. Both compact status messages and expanded action prompts use this same scoped match material; all labels are rendered fresh with the existing Gelasio/Rubik fonts. The concept, generated source, exporter and metadata are not production preload assets.

The production hint layers retain each native corner pixel without rescaling, while storing only a 16-pixel sample of each quiet stretch strip. This reduces each layer from 1840×371 to 200×200 and avoids browser atlas exhaustion. Rendered corner radius, rim thickness, face alpha and widget layout are unchanged. `tools/check_web_atlas.cjs` runs the actual production Wasm and its preload through complete atlas creation, stopping before WebGL; a native atlas check alone does not cover the browser's packing.

Match card-mechanic hints reuse these same production layers. Mechanic names retain their lavender color and Gelasio type, followed inline by ivory Rubik descriptions at reduced sizes. Both runs share a baseline and wrap as one paragraph. The panel fits the match viewport, moving beside the preview on short screens and fitting extra mechanics gained during play. The binder's default card-reading path retains its original styles and fonts.

Deck/discard hover labels also reuse the hint rim and single 65% face. Their width fits the full card count; the final panel is clamped inside the match viewport and checked against the card inspector after placement. Existing pile hover detection and inspector suppression are retained. No additional production assets are needed for these labels.

## Thread 3 player panels

The user approved `exec-e0974fb1-d96e-4e11-a7ec-23cee7d76c36.png`. Its text-free single-bevel border is `exec-1a957db2-43ce-4b7a-aca1-2c3c3fe771ac.png`. `tools/stage_player_panel.py` exports separate painted frame and 65% face layers, with the original corner pixels retained and only quiet stretch strips compacted. `player-panel.json` records the fixed caps and 0.16 raster scale. Only the two production PNG layers are added to the preload.

The match player panels use a 680×140 reference layout, uniformly reduced by 15% to a 578×119 footprint following user feedback. Frame caps, light, text and icons all share that reduction. Class/name, a centered life heart, and energy are separate groups; opponent panels mirror the groups and keep their outer screen margins. The heart's 88×88 reference box was then enlarged by 15% to 101.2×101.2 while keeping its center and the smaller life text unchanged. The accepted thick HD class glyphs and existing semantic life/energy artwork are reused. Active-turn rim light is generated separately from the painted border, with no second face. Inactive players retain full label/face opacity; dead players retain the existing dimmed state. These changes use scoped match keys and leave the shared HUD sprites, binder paths and fonts intact.

Enlarged stat symbols are rasterized densely from their existing SVGs under `amethyst/match-stat/*`, without changing `hud/*`. Life, the energy orb and ready pips retain their source artwork/colors. Match-only spent pips use lavender-gray and future-capacity pips use hollow lavender rings for clearer separation on the stronger face. The already shipped SVGs are reused; no additional source-image files are preloaded for these variants.

## Thread 3 result B — ceremonial seal

The user selected B from `exec-c37dd289-59a5-420b-836e-6d04172b7eac.png` and explicitly preferred the thicker cutout `exec-eb404490-9d1a-49c0-a62c-3046ad2bf979.png`. The subsequent thin revision `exec-c1b07a08-8163-4038-a87b-8964122d117d.png` is rejected. The separate painted divider is `exec-86620346-1ba7-473e-82c4-ba4b54b9970e.png`.

`tools/stage_result_panel.py` preserves the fixed medallion, gold shoulders and native corners. Five horizontal bands allow only the two quiet rails beside the crest to stretch; three vertical bands retain native corner thickness. The frame and divider are split into trimmed native paint regions with two-pixel sampling gutters to prevent seams. Atlas checks reassemble their pixels and verify exact equality with the full source cutouts. The full assembled source PNGs are retained for QA but excluded from the production preload. The flat union face is 80% opaque following the user's in-game reviews for clearer text. It has quarter-density pixels, independently mapped to the same geometry; painted frame and divider pixels are not resampled. The class emblem is the existing HD glyph and all labels are fresh Gelasio/Rubik text.

The accepted turn seal's quiet horizontal rail is also compacted to 64 source pixels to make room in the existing atlas. Its complete seal, junction and right-cap pixels are checked unchanged; the accepted layout, native cap scale and face alpha remain intact. No shared binder assets or fonts are replaced.

The live result remains gated by game over and settled presentation. Human players see Victory/Defeat; spectators see the winner's name. Details include class and turn without repeating the victory sentence. The existing Main menu/Leave match action remains in its established place. Normal builds contain no result override. A separate `-d:cacUiReview` build supports `?players=2&seed=42&hud-result=victory`, `defeat` or `spectator` to display a simulated result over the running game without mutating its state.
