# Starship Catch

A Starship catching game for Game Boy Color and ModRetro Chromatic. Guide the
returning ship toward the tower, manage a 10% fuel reserve, and brake into the
chopstick arms. A perfect catch earns a shower of bananas.

![Title](artifacts/visuals/title.png) ![Orbit](artifacts/visuals/orbit.png) ![Landing burn](artifacts/daylight/burn.png) ![Daylight close-up](artifacts/daylight/secured.png)

[Watch the landing and close-up](artifacts/daylight/landing.gif). The camera
moves in as the ship settles beneath the truss and residual vapor clears.

[Listen to a perfect catch](artifacts/sound/starship-catch.wav) from the
title theme through the final burn and the two-stage latch. Headphones
bring out the movement of the side jets.

## Requirements

Choose one way to play:

- **ModRetro Chromatic:** a Chromatic and a Codex cartridge loaded with
  [starship-catch.gb](build/rom/starship-catch.gb).
- **Emulator:** a Game Boy Color compatible emulator and the same ROM.
- **Browser:** a modern browser and a local HTTP server. Python 3 can serve the
  included [browser build](build/web).

To edit or compile the game, use GB Studio 4.3.2. Python 3, Pillow and NumPy are needed
only when regenerating artwork and project resources.

## Play in your browser

From the repository root, run:

```sh
python3 -m http.server 8000 --directory build/web
```

Open [localhost:8000](http://localhost:8000) to play. The browser build also
provides on-screen controls.

| Action | Chromatic / game buttons | Browser keyboard |
| --- | --- | --- |
| Move sideways | D-pad left / right | Left / right arrows |
| Slow descent | Hold A | Hold Z |
| Force arms closed in Hard | Hold B | Hold X |
| Launch a mission | Start or A | Enter or Z |
| Confirm menus / results | A | Z |
| Pause | Start | Enter |

## How to play

- Choose Normal or Hard, then press Start or A. The orbital opening plays in
  full and continues into the descent. Retries return directly to flight.
- Coast toward the tower, then hold A to brake. The ship has momentum; side
  thrusters and powered drift braking also consume fuel, at a lower rate than
  the main engines.
- Watch the TOWER arrow near the top of the screen. It stays fixed while the
  camera scrolls. New missions choose a left or right tower in either mode;
  retries keep the same side.
- Catch anywhere along the receiving arm span with enough tower clearance.
  The arms close automatically as the descending path aligns with the tower.
  Hard has stricter impact limits and lets you hold B to force closure.
- Steer the AIM marker into the cyan gate. ALIGNED means the ship is over
  the arm span. Release the D-pad to let the side jets stop your drift.
- The four fuel blocks show the return reserve. The number shows the share
  of the entire tank left, starting at 10%. The lower bar tracks arm closure.
- ALT counts down to the catch. The speed arrow turns gold above 30 in the
  last 96 pixels. A cyan down arrow means a gentle descent. In Hard, arrive
  at 30 or less and settle sideways motion too.
- The results show up to 400 points each for aim and softness, plus up to
  200 for fuel. Keep at least a fifth of the return reserve for full fuel points.
  A 100% catch triggers the banana celebration. Press A at the secured prompt
  to see CAUGHT / BEST, then choose a retry or the main menu.

Best scores last for the current game session, separately for Normal and Hard.

## Edit and build

Open [project.gbsproj](project.gbsproj) in GB Studio 4.3.2. The checked-in
resources and project-local engine plugin are ready to compile. The current
ROM is [build/rom/starship-catch.gb](build/rom/starship-catch.gb).

See the [development guide](docs/DEVELOPMENT.md) for the source layout,
resource regeneration, and validation commands. The [artwork guide](art-source/README.md)
explains native sprites, palettes, and source previews.

## Verification

The [sound verification report](artifacts/sound/verification.json)
records the cartridge and browser builds. Native emulator playthroughs scored
100% on Normal with the left tower and Hard with the right. The native
and web ROMs produced identical audio when replayed in PyBoy. Physical
hardware remains untested.

The [earlier approach checks](artifacts/approach/verification.json) show
how a full-speed landing loses softness points.

| Lining up | Braking | Full-speed catch |
| --- | --- | --- |
| ![Alignment gauge](artifacts/approach/lineup.png) | ![Final burn](artifacts/approach/burn.png) | ![Score breakdown](artifacts/approach/rough.png) |

Earlier reports and clips are indexed in the
[development history](docs/DEVELOPMENT_HISTORY.md).

Inspired by SpaceX catch footage.
