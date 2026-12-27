# Development

[Player guide](PILOT_GUIDE.md) · [Flight logic](../tools/GAMEPLAY.md) · [Presentation](../tools/PRESENTATION.md) · [Release history](DEVELOPMENT_HISTORY.md)

Use GB Studio 4.3.2 to open `project.gbsproj` at the repository root and compile
or export the game. The checked-in native resources include the engine plugin;
asset regeneration is optional when building an unchanged checkout.

All commands below run from the repository root.

## Source layout

| Location | Purpose |
| --- | --- |
| `project.gbsproj`, `project/` | GB Studio project descriptor, scenes, actors, palettes, and variables |
| `assets/` | Native source-shade PNGs and their `.gbsres` metadata |
| `plugins/starship-flight/engine/` | Native flight, collision, sound, panels, Flight Deck and save records |
| `tools/common.py` | Stable resource IDs, variable registry, and event helpers |
| `tools/gameplay.py` | Attempt initialization and older VM flight builders |
| `tools/presentation.py` | Menus, launch selection, pause, secured prompt, and results |
| `tools/orbital_intro.py` | Skippable orbital animation and continuous entry handoff |
| `tools/propulsion.py`, `tools/world.py` | Reference propulsion model and world coordinates |
| `tools/build_art.py`, `tools/color_config.py` | Base artwork and native RGB555 palette assignments |
| `tools/opening_assets.py`, `tools/opening_design.py` | Opening reference conversion and shared ship geometry |
| `tools/catch_site.py` | Shared tower geometry, catch machinery and tidal channels |
| `tools/daylight.py` | Post-catch scenery, foreground girder, sway and vapor cels |
| `tools/panorama.py` | Wide daylight view of the tower, wetlands and launch site |
| `tools/coastal_art.py`, `tools/title_art.py` | Descent, shoreline, lettering, menu and tile sharing |
| `tools/catch_visuals.py` | Nine arm poses, shared exhaust cels, and pinned tower cue |
| `tools/build_sound.py` | Musical phrases and mechanical cues for the GB Studio VGM importer |
| `tools/build_hud.py` | HUD glyphs and meter tiles |
| `tools/build_panels.py` | Help, pause, catch, failure panels and deck font |
| `tools/check_pilot.py` | Input-only ROM tests for the moving arms, landings and retries |
| `tools/check_recorder.py` | Cold-boot SRAM and replay verification |
| `docs/manual/build.py` | Booklet, duplex imposition and README banner |
| `tools/assemble.py` | Native resource generation, including sparse metasprite metadata |
| `art-source/` | Editable drawing data, opening references, manifests, and previews |
| `artifacts/` | Build verification reports and exported native gameplay clips |
| `build/rom/`, `build/web/` | Current playable cartridge and official browser export |

## Regenerate resources

Install the artwork dependencies.

```sh
python3 -m pip install -r requirements-dev.txt
```

Then rebuild artwork and native resources in order.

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
GB Studio event scripts own initialization, launch and scene transitions.
Native window code handles panel drawing and button edges. The scripts consume
the resulting choices.
The native HUD uses a three-row bottom window. Two pinned actors keep the TOWER
card and arrow at a fixed screen position independently of camera scrolling.

`tools/common.py` defines the variable and resource registries. Assembly owns
scene actor ordering; native code relies on those indices. Change both together.
See [flight implementation notes](../tools/GAMEPLAY.md) and
[presentation notes](../tools/PRESENTATION.md) for details.

## Sound

Run `python3 tools/build_sound.py` to regenerate the VGM files and
their metadata. Assembly also runs this step. These are register sequences
timed for the GB Studio 4.3 effect player. A standalone VGM player may use
a different tempo. Listen to the compiled ROM for timing and balance.

In flight, `starship_sound.c` uses pulse 1 for the gimbal and guidance cues,
pulse 2 for the engine, wave for the descent melody and noise for exhaust.
The wave part leaves space during burns and the last 96 pixels. Flight
releases the channels on pause and at the end of an attempt. The latch
plays before the switch to the secured scene so contact stays in sync.
The close-up plays the two vent sounds as the vapor trails appear.
The scripted effects share a single player, so a new cue interrupts its
predecessor.

The earlier [sound report](../artifacts/sound/verification.json) includes
the button timings and capture settings for the
[stereo replay](../artifacts/sound/starship-catch.wav).

## Build and test

Open the project descriptor in GB Studio or select it in the ModRetro Codex plugin. Build the ROM with debug artifacts at `build/rom/starship-catch.gb`. The tools below read the matching `globals.i` and `symbols.noi` from the neighbouring `.gb.debug` directory. A checkout includes the playable ROM but excludes those machine-generated files. Rebuild locally before running the tests.

To preview the game, open the plugin’s game player with Live view off. The standalone export in `build/web` uses Shift for SELECT. The plugin player uses P. Both map Z to A and X to B.

Use Python with PyBoy 2.7 and Pillow. These tests run in an isolated emulator with their own saves. The host tests need a C99 compiler. Rebuild both exports from the same sources, then run the release suite. It checks the ROM headers and checksums, compares the native and web builds, and runs the graphics, HUD, sound register, save, gameplay and replay tests. Only the four-byte GB Studio save signature and the corresponding global checksum may differ between builds. Test screenshots and saves stay in a temporary directory.

```sh
python3 -m pip install 'pyboy==2.7.0' Pillow
python3 tools/check_release.py
```

To run individual checks or refresh the pilot screenshots, use the commands below.

```sh
python3 tools/check_graphics.py
python3 tools/check_pilot.py
python3 tools/check_recorder.py --rom build/rom/starship-catch.gb
cc -std=c99 -Iplugins/starship-flight/engine/include tools/check_flight_log.c -o /tmp/check-log
/tmp/check-log
```

| Check | What to inspect |
| --- | --- |
| [Tile allocation](../artifacts/pilot/tiles.json) | Both flight scenes use 176 of 178 available object tiles per bank. The pilot test checks the ten-object scanline limit during each approach. |
| [Pilot run](../artifacts/pilot/runs.log) | Fourteen catches per mode, taps versus repeated presses, blocked and late approaches, drift, overspeed and retry. The test refreshes selected PNGs under `artifacts/pilot`. |
| [Recorder](../artifacts/pilot/recorder.json) | Three boots, 471 matching updates, pause and single-step controls, and unchanged save data during playback. Use `--output artifacts/pilot` to refresh the report. |
| Flight log | Round trip, interrupted writes, corrupted pages, storage capacity and sequence rollover. |

The reference simulator, native parity suite, cadence, interface, burn and mission scripts under `tools` and `plugins/starship-flight/tests` contain earlier control assumptions. Their saved results belong to the builds named in those reports. Use the checks above for this release. Neither the tests nor a browser preview establish physical cartridge behavior.

## Instruction booklet

The [reading edition](manual/booklet.pdf) has eight 4.25 × 5.5 inch pages. The [duplex edition](manual/print.pdf) uses two US Letter sides. In row order the front contains 8/1 and 6/3, the reverse 2/7 and 4/5. Print portrait at 100%, flip on the long edge, cut across the middle and nest the folds with 4/5 in the center.

Run `python3 -m pip install reportlab Pillow` and install Poppler’s `pdftoppm`. From the root run `python3 docs/manual/build.py` to produce both PDFs and the homepage banner. The generator reads the checked-in stills, including `artifacts/pilot/menu.png`. It needs no running emulator.

To refresh the illustrated example, record the first Normal approach with the input pilot in `tools/check_pilot.py`. Cancel drift, tap B at ALT 43 and begin braking at ALT 36. The reference catch retains 43 units, scores 1,000 and displays DOWN 7 and SIDE 0. Keep the frames for approach, closure, hull entry, contact and report together. Render the PDFs and check the diagrams, text and page order before committing.

## Repository housekeeping

Track source, native resources, current playable builds, verification reports,
and exported gameplay clips. `.gitignore` excludes local saves, raw recordings,
recording access metadata, backups, Python caches, and compiler metadata.
Development reports preserve historical local paths for provenance; those paths
are not prerequisites for building or playing a fresh checkout.

Earlier implementation and playtest notes are collected in
[development history](DEVELOPMENT_HISTORY.md).
