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
| `tools/catch_visuals.py` | Nine arm poses, shared exhaust cels, and pinned tower cue |
| `tools/build_hud.py` | HUD glyphs and meter tiles |
| `tools/assemble.py` | Native resource generation, including sparse metasprite metadata |
| `art-source/` | Editable drawing data, opening references, manifests, and previews |
| `artifacts/` | Build verification reports and exported native gameplay clips |
| `build/rom/`, `build/web/` | Current playable cartridge and official browser export |

## Regenerate resources

Install the artwork dependency:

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

## Repository housekeeping

Track source, native resources, current playable builds, verification reports,
and exported gameplay clips. `.gitignore` excludes local saves, raw recordings,
recording access metadata, backups, Python caches, and compiler metadata.
Development reports preserve historical local paths for provenance; those paths
are not prerequisites for building or playing a fresh checkout.

Earlier implementation and playtest notes are collected in
[development history](DEVELOPMENT_HISTORY.md).
