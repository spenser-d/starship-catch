# Development

Use GB Studio 4.3.2 to open `project.gbsproj` at the repository root and compile
or export the game. The checked-in native resources include the engine plugin;
asset regeneration is optional when building an unchanged checkout.

All commands below run from the repository root.

## Source layout

| Location | Purpose |
| --- | --- |
| `project.gbsproj`, `project/` | GB Studio project descriptor, scenes, actors, palettes, and variables |
| `assets/` | Native source-shade PNGs and their `.gbsres` metadata |
| `plugins/starship-flight/engine/` | Native flight, camera, HUD, tower cue, and banana particles |
| `tools/common.py` | Stable resource IDs, variable registry, and event helpers |
| `tools/gameplay.py` | Attempt initialization and readable reference event builders |
| `tools/presentation.py` | Menus, launch selection, pause, secured prompt, and results |
| `tools/orbital_intro.py` | Unskippable orbital animation and continuous entry handoff |
| `tools/propulsion.py`, `tools/world.py` | Assumed mass/fuel model, world size, and catch height |
| `tools/build_art.py`, `tools/color_config.py` | Base artwork and native RGB555 palette assignments |
| `tools/opening_assets.py`, `tools/opening_design.py` | Opening reference conversion and shared ship geometry |
| `tools/daylight.py` | Post-catch scenery, foreground girder, sway and vapor cels |
| `tools/coastal_art.py`, `tools/title_art.py` | Descent, shoreline, lettering, menu and tile sharing |
| `tools/catch_visuals.py` | Nine arm poses, shared exhaust cels, and pinned tower cue |
| `tools/build_sound.py` | Musical phrases and mechanical cues for the GB Studio VGM importer |
| `tools/build_hud.py` | HUD glyphs and meter tiles |
| `tools/assemble.py` | Native resource generation, including sparse metasprite metadata |
| `art-source/` | Editable drawing data, opening references, manifests, and previews |
| `artifacts/` | Build verification reports and exported native gameplay clips |
| `build/rom/`, `build/web/` | Current playable cartridge and official browser export |

## Regenerate resources

Install the artwork dependencies.

```sh
python3 -m pip install -r requirements-dev.txt
```

Then rebuild artwork and native resources in order:

```sh
python3 tools/opening_assets.py
python3 tools/build_art.py
python3 tools/assemble.py
```

Assembly applies the final arm, exhaust, tower cue, and opening resources after
base art generation. It rewrites generated scene scripts and metadata. Changes
made to those resources in the editor should also be ported to the authored
Python modules before regeneration.

The artwork manifests describe their respective generation stages. In
particular, `art-source/manifest.json` describes the base art before assembly
applies the nine arm poses. Use compiled verification reports for final tile
allocation and native playtest evidence for rendered behavior.

## Runtime

The project-local `STARSHIP` scene type runs flight and particle updates in C;
GB Studio event scripts own initialization, menus, launch, pause, and results.
The native HUD uses a three-row bottom window. Two pinned actors keep the TOWER
card and arrow at a fixed screen position independently of camera scrolling.

`tools/common.py` defines the variable and resource registries. Assembly owns
scene actor ordering; native code relies on those indices. Change both together.
See [flight implementation notes](../tools/GAMEPLAY.md) and
[presentation notes](../tools/PRESENTATION.md) for details.

## Sound

Run `python3 tools/build_sound.py` to regenerate the seven VGM files and
their metadata. Assembly also runs this step. These are register sequences
timed for the GB Studio 4.3 effect player. A standalone VGM player may use
a different tempo. Listen to the compiled ROM for timing and balance.

In flight, `starship_sound.c` uses pulse 1 for side jets and the arm relay,
pulse 2 for the engine, wave for the descent melody and noise for exhaust.
The wave part leaves space during burns and the last 96 pixels. Flight
releases the channels on pause and at the end of an attempt. The latch
plays before the switch to the secured scene so contact stays in sync.
The scripted effects share a single player, so a new cue interrupts its
predecessor.

The earlier [sound report](../artifacts/sound/verification.json) includes
the button timings and capture settings for the
[stereo replay](../artifacts/sound/starship-catch.wav).

## Validate changes

Run the existing gameplay reference checks:

```sh
python3 tools/simulate_gameplay.py
```

With a C compiler available, check production flight arithmetic against the
Python reference:

```sh
python3 plugins/starship-flight/tests/native_parity.py
```

These checks cover model and state transitions. They do not verify cartridge
banking, rendered animation, palette allocation, or hardware scanline limits.
Compile and play the resulting ROM to check those properties. Existing reports
identify the exact builds they verified; retain matching ROM hashes when
updating checked-in playable builds.

With a fresh debug build and its matching `symbols.noi`, run
`python3 tools/check_graphics.py` to check the compiled tile counts. This
includes the hidden player and common sky prefix. The check assumes the
current static 8×16 sprite sheets and GB Studio 4.3 CGB allocation.
See the [scene budgets](../artifacts/daylight/tiles.json) and
[emulator observations](../artifacts/daylight/verification.json). The latter
include input timings, frame numbers and sampled scanline peaks.

## Instruction booklet

The [player guide](../README.md) links to the [reading edition](manual/booklet.pdf)
and the [duplex print layout](manual/print.pdf). The latter places pages
8/1 and 6/3 on the front, with 2/7 and 4/5 on the reverse.

When refreshing the illustrations, match the cartridge hash to the
[daylight playtest](../artifacts/daylight/verification.json) and replay its
Normal inputs from boot. Use the [title capture](../artifacts/visuals/title.png)
at frame 120 for the README banner, front cover and controls page. The
booklet also uses orbit at 210 and entry at 365. The extra screenshots in `docs/manual/` show steering
at 614, approach at 1031 and results at 1575. The [landing clip](../artifacts/daylight/landing.gif)
and stills match the frames after the title update.
Older captures stay with their development reports.

## Repository housekeeping

Track source, native resources, current playable builds, verification reports,
and exported gameplay clips. `.gitignore` excludes local saves, raw recordings,
recording access metadata, backups, Python caches, and compiler metadata.
Development reports preserve historical local paths for provenance; those paths
are not prerequisites for building or playing a fresh checkout.

Earlier implementation and playtest notes are collected in
[development history](DEVELOPMENT_HISTORY.md).
