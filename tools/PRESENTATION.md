# Presentation

`presentation.py` builds editable GB Studio event lists for menus, launch,
pause, catch confirmation, and results. `assemble.py` embeds them in the native
project. Importing the module does not write files or invoke the compiler.

## Launch and handoff

Start or A launches the selected mode. Normal and Hard choose a tower side
on a new run. Retry keeps that side. The Flight Deck also offers lessons,
missions, coded approaches and replay. See the [pilot guide](../docs/PILOT_GUIDE.md).
`orbital_intro.py` owns the skippable orbital animation and entry bridge.
Phase 8 runs moving entry in the flight scene, then hands control to phase 2.
Held launch input is consumed before thrust or pause can activate.

The turn uses 3.75-degree intervals in both scenes. The two sheets share
the 45-degree view. The upright frame heads both the entry and handoff
sheets so loading the flight actors preserves the six visible objects.
The extra diagonal frame in the handoff sheet keeps those objects together
in bank zero. Run `tools/check_graphics.py` on the debug build to check
that the first twelve 8×8 tiles are identical. The five steering poses share the same
eight-pixel hull and engine centerline. The flaps move at drift speeds of
3 and 6 subpixels per update in either direction. The gimbaled plume answers
the steering command and points opposite the commanded acceleration.
Releasing the D-pad preserves drift. Countersteering reverses the gimbal.
See the [gimbal study](../art-source/previews/gimbal-3x.png). Hard also
checks the tilt variable at contact.

## HUD and pause

`hud_init()` requests native HUD initialization. Drawing occurs in
`plugins/starship-flight/engine/src/states/starship_hud.c`, using a three-row
bottom window for fuel, descent speed, altitude, alignment and catch state.

AIM shows the current offset from the receiving span. DRIFT shows lateral
motion in screen coordinates. A centered ship can still slide out of the gate.
B CLOSE changes to TAP B when aligned at ALT 48 or below. One press starts
32 updates of motion across nine poses. ARMS CLOSING, HULL INSIDE and
SHIP SEATED distinguish motion, enclosure and load transfer. Keep showing
the descent instruments while the hull slides through the rails.

Fuel is displayed as a percentage of the 180-unit tank. The descent arrow
turns cyan in the full softness band and gold above the selected mode’s
vertical limit in the last 96 pixels. The report scores drift separately
within softness.

The TOWER card and arrow use pinned sprite actors at screen y=8. At ALT 72
the tag switches to ENG and the active engine count. A gold A key appears beside BURN
at the speed-dependent ignition cue until the pilot fires. EASE and a falling chirp warn of a potential climb. The native
update clears the instruments outside entry and active flight, including on pause.

Start enters phase 6 and freezes flight. The pause menu offers resume, retry,
and main menu; release gates prevent held input from leaking into flight.

## Catch and results

The latch sounds at contact. Phase 10 keeps the last flight view for 42
updates. An active engine shrinks to a thin jet and two orange flares.
Phase 9 runs the daylight close-up for 64 updates. The camera settles
eight pixels as the ship swings and two thin vapor trails drift away.
The coastal panorama uses the gameplay map from rows 16 through 119,
with the exposed pad below. The art build compares all 104 shared rows
in both orientations after palette mapping. The hull and both arms keep
their flight positions relative to the tower. The coastal panorama holds
for 12 frames before the SHIP SECURED window.
The first perfect catch of the session and perfect fifth-catch milestones start phase 7, the native 120-frame banana burst.
Particle admission respects the remaining hardware scanline object budget.

Normal and Hard advance automatically through the ready panel and report
after 35 and 105 updates respectively. A advances sooner. B opens Options
from the report. On failure A retries and B returns to the menu. The loss
panel identifies the failed condition, including an arm strike, unfinished
closure, misalignment, excessive tilt, vertical speed or lateral drift.
See [native gameplay](GAMEPLAY.md) for the contact checks.

## Window renderer

The three-page title guide, pause and loss panels, confirmation, report and
options use the native window. The title uses STARSHIP so the same panel
handler can run after its selector script unlocks. The cursor is hidden first.
GB Studio scripts set panel_new and panel, then wait for the native handler
to write choice and clear panel. New button edges drive navigation. The
noninteractive catch variants finish automatically. The two jaws move inward
over six updates. The project retains its existing latch, vent and celebration cues.

Edit tools/build_panels.py and run tools/assemble.py to rebuild the tile banks.
Palette 7 supplies all four colors. Flight panels start at C0 in VRAM bank 1.
Title and panorama panels use A0 onward in less crowded scenes. Only the map
changes on cursor movement. The flight HUD reloads after pause. Dynamic
scores, speeds, challenge codes and streak digits are drawn in flight_deck.c.
The loss panels have a separate ROM bank in starship_loss.c.

Follow the [checks](../docs/DEVELOPMENT.md#build-and-test)
and inspect the [illustrated approach](../docs/PILOT_GUIDE.md#read-the-catch)
when changing the window or arm timing.
