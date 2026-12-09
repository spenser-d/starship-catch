# Starship Catch

A Starship catching game for Game Boy Color and ModRetro Chromatic. Guide the
returning ship toward the tower, manage a 10% fuel reserve, and brake into the
chopstick arms. A perfect catch earns a shower of bananas.

## Requirements

Choose one way to play:

- **ModRetro Chromatic:** a Chromatic and a Codex cartridge loaded with
  [starship-catch.gb](build/rom/starship-catch.gb).
- **Emulator:** a Game Boy Color compatible emulator and the same ROM.
- **Browser:** a modern browser and a local HTTP server. Python 3 can serve the
  included [browser build](build/web).

To edit or compile the game, use GB Studio 4.3.2. Python 3 and Pillow are needed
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
- The lower HUD shows fuel, vertical speed, height above the catch, and arm
  state: OPEN, CLOSING, CLOSED, or OPENING. The arm meter tracks closure.
- Alignment, a gentle approach, and fuel efficiency determine your score.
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

The current ROM and browser build identities are recorded in
[repository-cleanup-verification.json](artifacts/repository-cleanup-verification.json).
The cleanup build passes project health, reference simulation, and native C
parity checks. A native emulator playthrough verifies the continuous opening,
Normal's 100% catch, banana celebration, results prompt, and retry. Reference
checks cover both modes and the mirrored tower layout.

The active artwork and flight engine are unchanged from the prior verified
build. Its [graphics budget](artifacts/steady-tower-graphics-budget.json) records
162 of 164 available sprite tiles per bank. Physical hardware has not been tested.

Watch a [recorded gameplay demo from the prior build](artifacts/steady-tower-right.gif).
Earlier reports and clips are indexed in the
[development history](docs/DEVELOPMENT_HISTORY.md).

Inspired by SpaceX catch footage.
