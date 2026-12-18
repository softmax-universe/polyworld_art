# GotA Reborn inventory props

Polyworld contributors used built-in OpenAI image generation on 2026-12-18.
All inputs are CC0 project art in `items/` at revision `453aa10`. The 25 shop
paintings originated at `882f6ea`. Each item used its own reference image and
one prompt with transparent output enabled. The original shared art for the
last four references remains available under its original filename.

These are 2D PNG sprites. The generated alpha was kept during trimming and
resizing with `skills/scripts/generating_icons/finish_icon.sh --content 114`.
The project center_icons.nim tool centers the visible pixels on a 128 × 128 transparent canvas.
The resulting artwork is dedicated under CC0-1.0 under the repository license.

## Shared prompt

Redesign this game item as an isolated stylized 3D inventory prop for a colorful low-poly fantasy RPG. Use the provided artwork only for item identity and palette. Replace the entire setting with actual transparent alpha, including all negative spaces. Show ONLY the tangible equipment. Three-quarter perspective, chunky simplified hand-crafted mesh, convincing thickness, large clean beveled facets, rich saturated enamel, tactile contrasting materials, sculpted ambient occlusion in crevices, soft upper-left studio light, highlights confined to surfaces. Make a strong readable silhouette at 32px. Whole object centered and filling most of the square with a little clear margin, no clipping. Remove ALL environmental color, ground, drop shadows, bloom, glows, sparks, radiance, streaks, smoke and magical effects. No sticker outline, people, text, borders, scenery, UI or backdrop. Subject:

## Per-item inputs and subject prompts

- **gale_spurs** from `gale_spurs.png` — One brown leather travel boot, gold spiral spur, small folded mint ribbons attached to its cuff, burgundy strap.
- **spark_grip** from `spark_grip.png` — One chunky clenched amber bracer glove with blue crystal knuckle plates and bronze cuff. No lightning.
- **ember_sash** from `ember_sash.png` — One rolled red belt with a brass ram head buckle.
- **leafstep** from `leafstep.png` — One bright green slipper made from overlapping sculpted leaves and vine laces.
- **inkwing** from `inkwing.png` — One rich violet hooded shoulder mantle with folded cloth and amethyst feather clasp. Hollow dark hood, no body.
- **prism_striders** from `prism_striders.png` — One heavy golden armored boot with red, green and blue gems down the shin.
- **tidewalkers** from `tidewalkers.png` — One deep cobalt enameled armored boot with a silver fin and aqua insets. No water.
- **moonwell_urn** from `moonwell_urn.png` — One round ultramarine amphora with curled gold handles, silver crescent decoration, mouth tilted toward viewer, no pouring liquid.
- **heartfruit** from `heartfruit.png` — One plump heart-shaped shiny red fruit with golden seams, brown stem and a green leaf.
- **dawn_vessel** from `dawn_vessel.png` — One upright, thick bronze framed hourglass with rose pink and cyan glass.
- **star_crucible** from `star_crucible.png` — One elegant gold chalice with two curled prongs holding a faceted violet star gemstone fitted between them.
- **sun_sprig** from `sun_sprig.png` — One solid curved gold twig with exactly three vivid yellow-green leaves.
- **frenzy_wheel** from `frenzy_wheel.png` — One stationary thick orange burnished metal saw wheel, large curved blades, golden hub.
- **glacier_shell** from `glacier_shell.png` — One frost blue steel breastplate with three sculpted blue crystal shards on each shoulder.
- **rift_cleaver** from `rift_cleaver.png` — One chunky black obsidian cleaver with raspberry crystal cutting edge and dark wrapped handle.
- **briar_crown** from `briar_crown.png` — One forest green and bronze closed helmet with two curled thorn horns and a lime glass visor.
- **dew_balm** from `dew_balm.png` — One chunky green ceramic honey jar with a gold rim, propped lid and attached cluster of white flowers. A small drip on the lip.
- **mist_phial** from `mist_phial.png` — One tilted, pear-shaped turquoise glass potion flask with a narrow neck, yellow brass collar and cork. No vapor.
- **hearth_map** from `hearth_map.png` — One folded golden parchment map, curled corners, simple red dotted path and a little house-shaped red wax seal attached to paper. No letters.
- **bud_band** from `bud_band.png` — One slim rose-gold ring topped with a lime green flower bud flanked by two deep green leaves.
- **deepglass** from `deepglass.png` — One single dark indigo faceted sapphire pyramid with a violet bevel, tilt to show three faces. No whirlpool or stand.
- **twin_fangs** from `twin_fangs.png` — Two matching short curved ivory daggers with red grips together forming a compact diagonal pair, each pointing in the opposite direction.
- **copperweave** from `copperweave.png` — One short chunky copper chain mail shirt with teal gemstone shoulder clasps and dark leather edging, hollow interior.
- **orchard_seal** from `orchard_seal.png` — One thick gold signet ring with an emerald cabochon and a sculpted miniature green tree sprouting from its crown.
- **everflame** from `everflame.png` — A squat faceted brass camping lantern tilted 15 degrees, a little round top knob, thick visible metal base, bright green and blue crystal flame behind blue glass. Compact, wide proportions. Keep a full 12% margin on every side. No smoke, no emanating light, no glow or anything around the silhouette, perfectly clear outside every metal contour.
- **watch_ward** from `amethyst_wand.png` — One squat carved wooden standing lookout totem with a polished purple eye gem and two small brass ears, carved tripod feet.
- **reveal_ward** from `sapphire_ring.png` — One silver-blue standing detection totem: an open silver crescent fork holds an intense sapphire eye at the top, short obsidian pedestal.
- **river_flask** from `mana_potion.png` — One round cobalt blue corked bottle with silver neck collar, blue liquid, tiny teal wave ornament fixed to the glass.
- **veil_pearl** from `abyssal_pearl.png` — One open dark scallop shell with silver edges and a large glossy peacock teal pearl nestled inside.
