# Starship Catch

An editable native Game Boy Color game built with GB Studio 4.3.2.

Open `project.gbsproj` in GB Studio, or play the official browser export.
The main cartridge, including the updated opening art, is
`build/rom/starship-catch.gb`. The earlier separate art build remains at
`build/rom/starship-catch-opening-keyframes.gb`.

## Run or edit

The repository includes the current ROM at `build/rom/starship-catch.gb` and
the official browser export in `build/web`. Run the ROM in a Game Boy Color
emulator, or serve the browser export from the repository root:

```sh
python3 -m http.server 8000 --directory build/web
```

Open `http://localhost:8000` to play. Arrow keys move, Z is A, X is B, Enter is
Start, and Shift is Select.

To edit and compile, open `project.gbsproj` in GB Studio4.3.2. Authored resource
generators live in `tools/`; they use Python3 and Pillow. The checked-in native
resources and engine plugin are ready to compile without regenerating assets.
Local saves, raw emulator recordings, backups, and compiler metadata are excluded
from version control; verification reports and exported gameplay clips are kept.
References to older builds or local recording paths below document development
history and may point to files that are not included in this repository.

## Play

- Left/right fires assisted lateral thrusters immediately. The large ship builds
  momentum over22updates and counters full sideways drift over15updates on release.
- Return flight starts higher in the atmosphere with10% on the fuel gauge. Coast toward
  the tower, then judge the landing burn from descent speed and height.
- Side jets and automatic braking use the same fuel supply. Their animated
  gas bursts point opposite the correction. Using main and side thrust together
  consumes fuel faster. Small side jets cost one-quarter unit per delivered
  lateral impulse. Main thrust automatically reduces from three engines to two
  and then one as descent slows; fast descent restores braking authority.
  Fuel follows delivered thrust, including short taps and the last partial burn.
  Empty tanks disable jets and powered braking.
- Automatic catch acquires the projected descending glide path above the tower and
  closes the arms progressively as the ship approaches. Aligned rough catches earn
  a lower score; slow down for full softness credit.
- Hard also closes automatically, with stricter impact limits. Hold B to force
  manual closure; release B to return control to the automatic approach.
- The HUD names each arm state: OPEN, CLOSING, CLOSED or OPENING.
- A TOWER card with a direction arrow stays fixed8pixels below the top of the
  flight view, on the tower's side, while the camera scrolls. The lower HUD keeps flight telemetry, ARMS state,
  and its closure meter. Every new Normal or Hard mission randomly chooses its side;
  retries keep that mission's side.
- Nine arm poses show the front pad sweeping upward and the rear tip moving
  inward as the arms close, following the actual closure amount. The receiving
  span and final closed pose retain their established geometry.
- Catch anywhere along the usable arm span, with clearance from the tower.
  The secured ship and banana burst keep the actual catch position.
- Start pauses. Results offer immediate retry or the main menu.
- Catch confirmation waits for a fresh A press before showing CAUGHT / BEST.
  Perfect catches finish their banana burst first; held landing thrust cannot
  skip either screen.
- Start or A launches the selected mode. The broadcast opening plays in full;
  retries go directly to flight.

New missions open on an animated orbital-return view: curved Earth, atmosphere,
an incoming trajectory, and the ship rotating through its entry with short burn
pulses. It joins a moving entry in the actual flight scene; the same ship,
camera, velocity and instruments continue directly into player control. There
is no separate static ship shot, tower shot or second confirmation. The opening
cannot be skipped. Holding the launch button never freezes the handoff or
spends fuel; release and press A again to fire, or Start again to pause.

The assumed tuning model uses150t dry mass and45t of landing propellant
(180game units), with stronger response as fuel burns. The HUD keeps its10%
starting game scale. These mass/fuel figures are gameplay assumptions. A reference
soft catch uses about25t and leaves about20t; that remainder can support roughly
five seconds of carefully controlled hover. The higher start adds a longer
coast through dark upper atmosphere into the bright coastal sky.

The catch needs alignment; Hard also enforces impact speed, hull tilt and arm
timing. Normal holds partial arm closure while hovering on course, and reopens
if the approach is abandoned. A small reserve rewards coasting before braking.
Display edges stop outward motion and allow immediate steering back into play;
the complete hull stays above the HUD. Tower strikes and missed catches still
end the attempt.
Perfect catches earn 100% and an explosion of tumbling bananas. Score weights
are alignment40%, softness40%, fuel efficiency20%. Efficient thrust can earn
full fuel credit; perfect does not mean using zero fuel. Records last for the
current game session and are separate for Normal and Hard.

The HUD uses bold5x7 white lettering on a dark panel and cyan segmented bars.
Its three rows show fuel; descent/ascent speed and height above the catch;
and the arm state with a closure meter. It reports the flight without steering
or throttle commands. Only a
critical reserve (3% or less) uses amber fuel cues. Gentle velocity
and low drift improve the softness score.

## Editable sources

- `tools/build_art.py` regenerates project-owned art from native pixel data.
- `plugins/starship-flight/engine/` contains the native flight and particle
  updates, running once per hardware frame without ejecting the base engine.
- `tools/gameplay.py` contains initialization, initial rendering, and the
  equivalent readable reference events used by simulation checks.
- `tools/presentation.py` contains menus, broadcast, HUD and celebration events.
- `tools/common.py` records resource IDs, variables and native event helpers.
- `tools/propulsion.py` defines the assumed mass, impulse and fuel reference.
- `tools/world.py` defines the extended high-altitude coast and tower offset.
- `tools/build_hud.py` authors the native type and meter tiles within the
  reserved64-tile UI budget; assembly regenerates their C header.
- `tools/catch_visuals.py` authors the nine closing poses, the pinned tower cue,
  and shared exhaust flicker cels to preserve native graphics space.
  Assembly applies these after base art generation.
- `tools/opening_assets.py` converts the preserved opening plates into native
  160×144 source-shade PNGs, RGB555 palettes and per-tile palette assignments.
- `tools/opening_design.py` defines the shared cinematic and playable ship hull.
- `tools/orbital_intro.py` authors nine rotation poses, separate pulsing exhaust,
  and the unskippable orbit → atmospheric entry → live flight sequence.
  Assembly regenerates and registers its native resources.
- `tools/assemble.py` assembles native `.gbsres` files, including sparse
  metasprites that need custom metadata beyond simple sprite import profiles.

Run art generation first, then assembly with Python and Pillow available:

```sh
python3 tools/opening_assets.py
python3 tools/build_art.py
python3 tools/assemble.py
python3 tools/simulate_gameplay.py
```

Assembly rewrites generated native scripts/metadata from the source modules.
If editing those resources in GB Studio, port changes back to the modules
before regenerating. PNG art is kept separate from ROM/build outputs.

`tools/reference_inputs.json` contains ordinary-button perfect approaches for
both modes. Source-level simulation and event interpretation are preliminary;
see `artifacts/` for retained native playtest evidence when available.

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

The current low-reserve/heavy-motion build is verified in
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
The pre-conversion project, art and ROM are backed up in
`artifacts/backups/opening-keyframes-before.zip`.

The updated art is now compiled into the main ROM. Native emulator playtests
verified the full unskippable opening and continuous flight handoff, followed by
100% catches on Normal's left tower and Hard's right tower. Both reference
approaches retain the same fuel balance. See
`artifacts/new-art-main-rom-verification.json` and the genuine recorded
playthrough in `artifacts/new-art-main-rom.gif`.

The matching official browser export is built in `build/web`. After the plugin
restart, its unchanged verified export was recovered and opened in the built-in
browser. The active preview identity matches this updated art build.

`artifacts/opening-keyframes/verification.json` records this conversion's native
build and static graphics checks. The authored storyboard and source animation
are design previews, not captured gameplay. Earlier real-ROM playthroughs above
verify their respective older builds, not this converted opening.

The current descent transition is verified in
`artifacts/continuous-descent-verification.json`. Atmospheric entry scrolls
through a cloud bank into the exact gameplay sky. The final cut keeps matching
framing and has no fade to black; shared background and ship tile allocations
keep the artwork visible during loading. The HUD appears once all rows are
ready. Hard's right-side mission mirrors both the entry and gameplay views.
Both unchanged reference approaches still score100% with78fuel units left,
from the same10% reserve. Watch the genuine short transition in
`artifacts/continuous-descent-handoff.gif`, or the full native playthrough in
`artifacts/continuous-descent-playthrough.gif`. The earlier orbit-to-entry
shot retains its short cinematic fade.

The latest arm graphics, persistent tower direction, and randomized Normal
layout are verified in `artifacts/visible-arms-random-tower-verification.json`.
Real Normal playthroughs independently chose and caught both tower sides at
100%, each retaining78fuel units. Retry kept its tower side. Sampled approach
OAM peaked at ten objects with no over-limit scanlines. The compiled graphics
allocation fits with three tiles spare per bank; exact counts are recorded in
`artifacts/compiled-catch-graphics-budget.json`. Watch the actual closing motion
in `artifacts/visible-closing-arms-normal-left.gif` and
`artifacts/visible-closing-arms-normal-right.gif`.

The tower cue now uses pinned native sprites, keeping its exact screen position
8pixels below the top as the camera descends or rises. Its arrow and placement
identify the tower side. It hides on pause and returns to the same position on
resume. The lower HUD remains reserved for telemetry and arm closure; the old
scenery placards were removed. Both Normal layouts still score100% with78fuel
units remaining. The marker stayed at y8 through all eight camera pixel offsets,
and sampled scanlines stayed within the ten-object hardware limit. Verification
and a genuine recorded view are in `artifacts/steady-tower-verification.json`
and `artifacts/steady-tower-right.gif`. The compiled allocation uses162of164
sprite tiles per bank, recorded in `artifacts/steady-tower-graphics-budget.json`.

Inspired by the supplied SpaceX catch footage. Original v1/v2 art packs remain
untouched in the workspace. Tower Operator, persistent records, and physical
cartridge installation are not part of this version.
