# Presentation

`presentation.py` builds editable GB Studio event lists for menus, launch,
pause, catch confirmation, and results. `assemble.py` embeds them in the native
project. Importing the module does not write files or invoke the compiler.

## Launch and handoff

Start or A launches the selected mode. Both modes seed and select a random tower
side on a new title launch; retry preserves that side. `orbital_intro.py` owns
the unskippable orbital animation and entry bridge. Phase 8 runs moving entry in
the flight scene, then hands control to phase 2 without a second confirmation.
Held launch input is consumed before thrust or pause can activate.

## HUD and pause

`hud_init()` requests native HUD initialization. Drawing occurs in
`plugins/starship-flight/engine/src/states/starship_hud.c`, using a three-row
bottom window with fuel, vertical speed, height, and arm state/closure meter.

The marker under AIM moves with the ship relative to the receiving span.
Inside the cyan gate it turns cyan and the label reads ALIGNED. Its position
reports current horizontal alignment only. Arm acquisition still uses the
projected path, so a drifting ship can be aligned without a lock.

The fuel meter spans all 180 return units, while the number remains a tank
percentage. The descent arrow turns cyan at the full vertical softness band
and gold above the Hard vertical limit in the final 96 pixels. Horizontal
drift is scored separately within softness.

The TOWER card and arrow use pinned sprite actors at screen y=8. The native
update clears them outside entry and active flight, including on pause.

Start enters phase 6 and freezes flight. The pause menu offers resume, retry,
and main menu; release gates prevent held input from leaking into flight.

## Catch and results

Phase 9 runs the daylight close-up for 120 updates. The camera settles
eight pixels, the ship swings around its support and two staggered vapor
trails dissipate. The caption stays readable on both tower sides. The
rear tower structure is baked into the background, with closed arms in front.
A score of exactly 1000 starts phase 7, the native 120-frame banana burst.
Particle admission respects the remaining hardware scanline object budget.

After settling or celebration, a fresh A press at the secured prompt opens the
CAUGHT / BEST screen. Held landing thrust cannot acknowledge both screens.
The results list aim, softness and fuel points. Failures show a reason and
a tip before the retry menu. Ordinary scene switches fade out before tile
replacement. The continuous entry handoff remains a separate match cut.
Session bests are separate for each mode.

See the [current verification report](../artifacts/daylight/verification.json)
and [development history](../docs/DEVELOPMENT_HISTORY.md) for build-specific
native emulator evidence. Source-level checks do not establish rendered timing
or hardware behavior.
