# Native artwork

The repository keeps editable drawing data, approved opening references,
native palette manifests, and enlarged source previews in this directory.
Use the [development guide](../docs/DEVELOPMENT.md) for dependency installation
and the complete resource regeneration order. The generators require Python 3, Pillow and NumPy.

## Generators and manifests

- `native_base.py` preserves the original drawing primitives and source data.
- `tools/daylight.py` draws the close-up, suspended ship, girder, vapor and caption.
- `tools/title_art.py` draws the two-tone lettering, Earth and menu. It projects
  the neutral `daylight.close_ship(0)` pose onto a 45-degree diagonal and
  lights the heat shield against space. The title and catch share one hull.
- `tools/coastal_art.py` adapts the supplied v3.2 cloud contours and coast
  to the live catch location. The sky uses 124 shared patterns at the entry
  handoff. The tower and lift are protected during pattern sharing.
- `tools/build_art.py` generates the base PNGs and `art-source/manifest.json`.
- `tools/opening_assets.py` converts the approved plates in
  `opening-keyframes/references/`; its native conversions and manifest are in
  `opening-keyframes/`.
- `tools/assemble.py` applies `tools/catch_visuals.py` and
  `tools/orbital_intro.py` after base art generation. These produce the final
  nine arm poses, shared exhaust cels, tower cue, and opening animation.

The base manifest describes its generation stage, including the original four
arm poses. It is not the final compiled graphics budget. Use
[the compiled tile report](../artifacts/daylight/tiles.json)
for the current native allocation. Source previews and storyboards illustrate
authored art; they are distinct from recorded emulator gameplay in `artifacts/`.

## Palettes and transparency

Generated PNGs use GB Studio's manual source shades. Sprite PNGs use opaque
`#65ff00` as the transparent marker; alpha source variants are retained here.
`tools/color_config.py` defines ordered background and sprite palette slots and
per-tile attributes. Colors are expanded RGB555 values. The browser export uses
`colorCorrection: none`; physical displays and other emulators can differ.

GB Studio emits sprite colors as `[p0,p0,p1,p3]`, so the visible middle shade
occupies resource slot 1. Source previews apply the native sprite color remap
and tile attributes. The illustrated title assigns its own palette families to the logo,
ship, flame and Earth. Slot seven remains reserved for UI.

## Current geometry and sprites

Flight backgrounds are 160×576, including 192 pixels of upper-atmosphere coast.
The secured backgrounds retain their local 160×384 coordinates. The catch uses
ship origin y=464 in flight. The 32×96 close-up settles at world y=260. Left-tower receiving
span x=52..72 is reflected for the right tower. The secured ship keeps the
actual catch position.

| Asset | Frame size | Source frames |
| --- | --- | --- |
| `catch_ship.png` | 32×96 | Six suspended poses sharing a pivot on the rail |
| `girder.png`, `girder_right.png` | 48×16 | Close-up foreground truss |
| `vapor.png` | 24×16 | Five stages of residual vapor |
| `mist.png` | 32×16 | Two drifting instances below the arms |
| `cursor.png` | 16×16 | Title selector |
| `ship.png` | 16×48 | 25: five tilts in five coast/side-jet groups |
| `exhaust.png` | 16×32 | 12 timing frames sharing flicker cels |
| `arms.png`, `arms_right.png` | 48×24 | Nine closure poses |
| `rear_tip.png`, `rear_tip_right.png` | 16×16 | Nine matching closure poses |
| `bananas.png` | 8×8 | Four quarter-turn poses |
| `tower_tag.png` | 32×16 | One TOWER label |
| `tower_arrow.png` | 8×16 | One arrow, flipped by metadata for the right side |

The ship's 25 frames contain five tilt poses in each group: coast 0..4,
emit-left-long/push-right 5..9, emit-right-long/push-left 10..14,
emit-left-short/push-right 15..19, and emit-right-short/push-left 20..24.
Cold-gas bursts stay within the existing silhouette/object layout and use the
steel palette. Port placement is a game-scale interpretation rather than
verified engineering coordinates for a particular vehicle.

Foreground arms use sparse 8×16 objects starting at source y=8, covering rows
8..23. The rear arm root is baked into the background; the tip animates with
the foreground arms. Native code chooses the matching closure pose and admits
celebration particles within the ten-object scanline budget.

The TOWER label and arrow use pinned actors, independent of the background map.
They stay at screen y=8 on the selected tower side. The combined scene sprite
allocation is 168 of 178 tiles per bank in flight and 122 of 192 in the close-up.

## Opening artwork

`opening-keyframes/native/` contains the palette-converted orbital, entry, and
flight plates. `tools/opening_design.py` shares ship geometry between opening
poses and flight. Orbit uses 13 angles, then entry uses five including the
shared diagonal and the upright flight pose. `tools/orbital_intro.py` assembles the moving cloud bridge and
matching live-flight sky, preserving framing through the handoff.

The launch uses the unskippable orbit → entry → flight sequence. Retired
close-up ship/tower backgrounds and unused patch sheets have been removed,
including their generation paths.
