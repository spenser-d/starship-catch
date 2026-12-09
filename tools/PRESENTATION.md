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

The legacy `intro_ship_script()` and `intro_tower_script()` builders are retained
for their existing resources, but they are not part of the launch sequence.

## HUD and pause

`hud_init()` requests native HUD initialization. Drawing occurs in
`plugins/starship-flight/engine/src/states/starship_hud.c`, using a three-row
bottom window with fuel, vertical speed, height, and arm state/closure meter.
The TOWER card and arrow use pinned sprite actors at screen y=8. The native
update clears them outside entry and active flight, including on pause.

Start enters phase 6 and freezes flight. The pause menu offers resume, retry,
and main menu; release gates prevent held input from leaking into flight.

## Catch and results

Secured scenes retain the actual catch position on a dynamic ship actor. The
rear tower structure is baked into the background, with closed arms in front.
A score of exactly 1000 starts phase 7, the native 120-frame banana burst.
Particle admission respects the remaining hardware scanline object budget.

After settling or celebration, a fresh A press at the secured prompt opens the
CAUGHT / BEST screen. Held landing thrust cannot acknowledge both screens.
Results then offer retry or main menu. Session bests are separate for each mode.

See the [current verification report](../artifacts/steady-tower-verification.json)
and [development history](../docs/DEVELOPMENT_HISTORY.md) for build-specific
native emulator evidence. Source-level checks do not establish rendered timing
or hardware behavior.
