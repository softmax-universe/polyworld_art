# GotA Reborn full-color ability artwork

Original artwork created for Polyworld with built-in OpenAI image generation
on 2026-12-17. Art direction and prompts: Polyworld coding assistant, following
the user's explicit request for colorful ability artwork rather than neutral
UI glyphs. No external reference images, game artwork, models or textures were
provided to generation. The images are original project-generated artwork,
dedicated under CC0-1.0; see ../LICENSE.

Each of twelve separate generation calls used this common prompt, with its
ability title and subject inserted:

Use case: stylized-concept. Asset type: full-color fantasy strategy game ability
portrait, square 128x128 final game asset. Create one original vivid illustrated
ability icon for TITLE: SUBJECT. Polished painterly fantasy game icon with bold
sculpted forms, dramatic lighting, rich saturated color, luminous magical
energy, strong material contrast, crisp silhouette readable at 32 pixels. Fill
the square with a centered prominent subject and a softly painted dark colored
atmospheric background; generous separation between subject and edges. This is
colorful spell artwork, not a white clay UI glyph. Keep three to five major
shape groups, limited controlled particles and broad effects. No text, letters,
numbers, frame, UI badge, watermark, franchise symbols, copied game designs,
monochrome treatment, or neutral white sculpture. Preserve rich colors.

## Individual subjects

- **Thunderbrand** (`thunderbrand.png`): a heavy steel throwing hammer with warm brass bands, blazing electric-blue lightning bursting around its head, deep indigo storm background.
- **Sweeping Edge** (`sweeping_edge.png`): a broad polished silver sword with a dark crimson grip carving a bright golden-orange crescent slash, hot sparks, dark burgundy background.
- **Rallying Cry** (`rallying_cry.png`): a warm golden war horn with crimson bindings sending brilliant amber waves around a small steel shield, deep royal-blue background.
- **Titan's Might** (`titans_might.png`): a massive dark steel gauntlet clenched in a fist, ruby-red magical strength glowing between plates, bright orange-red power rays, dark charcoal background.
- **Grave Coil** (`grave_coil.png`): a vivid crimson life-energy orb wrapped by a curling violet and teal spectral ribbon, dark plum background, a bold glowing heart-like center.
- **Umbral Shell** (`umbral_shell.png`): a midnight-blue shield enclosed by a curved translucent violet magical shell, bright turquoise rim light and purple sparks, deep blue-black background.
- **Winterbrand** (`winterbrand.png`): a dark silver sword with a blue crystal point, turquoise frost growing along the edge, cold cyan light and violet shadow, dark navy background.
- **Reclaimed Time** (`reclaimed_time.png`): an antique gold hourglass filled with luminous emerald sand, a brilliant teal returning arc circling it, deep purple-black background.
- **Rime Arrows** (`rime_arrows.png`): one striking silver-blue arrowhead encased in faceted cyan ice, two short cobalt trailing streaks and bright icy particles, deep midnight-blue background.
- **Hushfield** (`hushfield.png`): a violet magical bell with a bold diagonal glowing magenta sealing stroke across it, circular purple suppression ripples, dark indigo background.
- **Sureflight Chorus** (`sureflight_chorus.png`): three emerald and silver arrowheads flying in formation through a luminous golden aiming arc, vivid teal light, dark forest-green background.
- **Solitary Aim** (`solitary_aim.png`): a keen golden eye above a silver arrowhead, widely separated glowing cyan aiming arcs and sharp amber highlights, deep blue-violet background.

## Finishing and validation

ImageMagick resized the full painting to 128x128, using centered square extent
and retaining the colored backgrounds. Files are RGBA PNG; no grayscale pass,
background removal or transparent-glyph padding was applied. The square source
paintings were kept outside the published asset tree. A 4x3 contact sheet was
reviewed at the final icon size. verify_icons.sh --ability checks dimensions,
matching descriptions and substantive color; these are ability illustrations,
so the transparent-corner rule for neutral UI glyphs does not apply.

The first eight replace the earlier neutral knight and Duskwarden icons at the
same runtime paths. Their original generation notices remain as historical
records and point here. The final four belong to Rime Huntress's ability set.
