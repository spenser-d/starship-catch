# Development history

These notes describe successive builds, including superseded behavior and
graphics budgets. Use the [README](../README.md) for the current game and
[development guide](DEVELOPMENT.md) for the current source layout.

Artifact paths below are relative to the repository root. Reports preserve
original build identities and local recording paths; raw recordings, local
backups, and older ROM builds are not included in the repository. A recording
verifies the build named in its report, rather than every later revision.

`artifacts/verification.json` records the real-ROM perfect runs, pause/retry and
failure checks, sampled OAM limits, and build identities. Watch the genuine
retained-frame demo in `artifacts/perfect-catch-final.gif`.

The controls and color revision is documented in
`artifacts/controls-color-verification.json`, with its updated real-ROM demo in
`artifacts/controls-color-catch.gif`. The palette assignments and RGB555 colors
are reproducible from `tools/color_config.py`.
The project uses unfiltered RGB555 colors (`colorCorrection: none`) so the
browser preview preserves the authored palette on modern displays.

The wider catch span and readable HUD are verified in
`artifacts/readable-hud-wide-catch-verification.json`; the genuine native demo
is `artifacts/readable-hud-wide-catch.gif`.

The low-reserve revision is verified in
`artifacts/heavy-return-instruments-verification.json`, with a genuine native
playthrough in `artifacts/heavy-return-instruments.gif`.

The orbital opening and 10% reserve revision is verified in
`artifacts/orbital-return-10percent-verification.json`. Watch the real-ROM
opening in `artifacts/orbital-return-opening.gif`.

The unskippable opening, with the tower-camera shot removed, is verified in
`artifacts/unskippable-opening-verification.json`. Its real-ROM opening is
`artifacts/unskippable-orbital-opening.gif`.

The continuous Start/A launch and moving camera handoff are verified in
`artifacts/continuous-opening-verification.json`; watch the genuine native
sequence in `artifacts/continuous-orbital-to-flight.gif`.

The assumed mass/engine model and higher-atmosphere start are verified in
`artifacts/assumed-physics-verification.json`; its genuine native playthrough is
`artifacts/higher-atmosphere-physics.gif`.

The tower location indicator and mirrored Hard layouts are verified in
`artifacts/tower-location-verification.json`. The genuine right-side catch
playthrough is `artifacts/random-right-tower-catch.gif`.

The three approved opening references and cleaned background plates are preserved
in `art-source/opening-keyframes/references/`. Native backgrounds and colored
previews are in `art-source/opening-keyframes/native/`; the palette and tile map
manifest is `art-source/opening-keyframes/manifest.json`. Bright cyan atmosphere,
blue water, cream clouds and the cream/blue/navy ship are quantized to RGB555.
The catch area and gameplay engine retain their previous geometry and behavior.

The opening artwork was integrated into the main ROM. Native emulator playtests
verified the full unskippable opening and continuous flight handoff, followed by
100% catches on Normal's left tower and Hard's right tower. Both reference
approaches retain the same fuel balance. See
`artifacts/new-art-main-rom-verification.json` and the genuine recorded
playthrough in `artifacts/new-art-main-rom.gif`.

`artifacts/opening-keyframes/verification.json` records this conversion's native
build and static graphics checks. The authored storyboard and source animation
are design previews, not captured gameplay. Earlier real-ROM playthroughs above
verify their respective older builds, not this converted opening.

The continuous descent transition is verified in
`artifacts/continuous-descent-verification.json`. Atmospheric entry scrolls
through a cloud bank into the exact gameplay sky. The final cut keeps matching
framing and has no fade to black; shared background and ship tile allocations
keep the artwork visible during loading. The HUD appears once all rows are
ready. Hard's right-side mission mirrors both the entry and gameplay views.
Both reference approaches scored 100% with 78 fuel units left
from the same 10% reserve. Watch the genuine short transition in
`artifacts/continuous-descent-handoff.gif`, or the full native playthrough in
`artifacts/continuous-descent-playthrough.gif`. The earlier orbit-to-entry
shot retains its short cinematic fade.

The revised arm graphics, persistent tower direction, and randomized Normal
layout are verified in `artifacts/visible-arms-random-tower-verification.json`.
Real Normal playthroughs independently chose and caught both tower sides at
100%, each retaining 78 fuel units. Retry kept its tower side. Sampled approach
OAM peaked at ten objects with no over-limit scanlines. The compiled graphics
allocation fits with three tiles spare per bank; exact counts are recorded in
`artifacts/compiled-catch-graphics-budget.json`. Watch the actual closing motion
in `artifacts/visible-closing-arms-normal-left.gif` and
`artifacts/visible-closing-arms-normal-right.gif`.

The tower cue switched to pinned native sprites, keeping its exact screen position
8 pixels below the top as the camera descends or rises. Its arrow and placement
identify the tower side. It hides on pause and returns to the same position on
resume. The lower HUD remains reserved for telemetry and arm closure; the old
scenery placards were removed. Both Normal layouts scored 100% with 78 fuel
units remaining. The marker stayed at y=8 through all eight camera pixel offsets,
and sampled scanlines stayed within the ten-object hardware limit. Verification
and a genuine recorded view are in `artifacts/steady-tower-verification.json`
and `artifacts/steady-tower-right.gif`. The compiled allocation used 162 of 164
sprite tiles per bank, recorded in `artifacts/steady-tower-graphics-budget.json`.

## From assisted catches to manual closure

- [Flight 17](FLIGHT_REVIEW.md), [Flight 18](FLIGHT18.md) and [Flight 19](FLIGHT19.md) document the approach instruments, consecutive catches and landing burn.
- [Flight 25](FLIGHT25.md) records the Flight Deck, challenges and results flow before manual closure.
- [Flight 27](FLIGHT27.md) introduced coasting, countersteering and a hold-to-close control.
- In the [current build](PILOT_GUIDE.md), one tap of B starts closing the arms. The arms take 32 updates to close. The hull can slide between them until the shoulders seat. The [pilot runs](../artifacts/pilot/runs.log) and [replay check](../artifacts/pilot/recorder.json) document this build.

## Repository cleanup

The cleanup removes the unreachable starter workshop and legacy ship/tower
intro scenes, along with unused background/patch assets and their generators.
The eight reachable scenes retain the same gameplay behavior. The rebuilt ROM,
official browser export, and native regression observations are documented in
[repository-cleanup-verification.json](../artifacts/repository-cleanup-verification.json).
Earlier reports may refer to those retired source files as historical evidence.

## Approach instruments and scoring

The [approach report](../artifacts/approach/verification.json) records the
reserve meter, lateral gauge, speed bands, scene fades and results checks.
Compare [a perfect catch](../artifacts/approach/results.png) with
[a rough catch](../artifacts/approach/rough.png) and
[the Hard speed failure](../artifacts/approach/fast.png). The
[previous demo](../artifacts/steady-tower-right.gif) shows the older instruments.

## Native audio

The [sound report](../artifacts/sound/verification.json) records the cartridge
and browser exports. The [stereo replay](../artifacts/sound/starship-catch.wav)
includes the launch theme, steering, coasting, engine staging, latch and
perfect-catch fanfare.

## Illustrated title and coastal descent

The [visual checks](../artifacts/visuals/verification.json) cover a Normal
left catch and Hard right catch in the updated cartridge. Compare the
[previous approach](../artifacts/approach/burn.png) with the
[first coastal build](../artifacts/visuals/normalburn.png). The window now starts
at screen x=0, keeping the entire lateral gauge visible. The catch geometry,
scoring rules, fuel model and soundtrack carry over from the sound build.

## Flight 15 and daylight recovery

The [landing replay](../artifacts/daylight/landing.gif) shows the new steel
hull, higher tower roof, tidal flats, trussed arms and the daylight camera
cut. The [verification report](../artifacts/daylight/verification.json)
records the Normal and Hard controls and scanline samples. The score,
physics, sound assets and title screen are unchanged.

## Shared Starship artwork

The [title screen](../artifacts/visuals/title.png) now uses the same hull as
the daylight catch. The new illustration also appears in the README, on the
booklet cover and beside the controls. The [replay comparison](../artifacts/daylight/verification.json)
checks the title region and both tower approaches in the cartridge and web ROMs.
