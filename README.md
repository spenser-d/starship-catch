<h1 align="center"><img src="docs/manual/cover.png" width="816" alt="Starship Catch · Pilot’s guide"></h1>

<p align="center">
  <a href="build/rom/starship-catch.gb">Game Boy Color ROM</a> ·
  <a href="docs/PILOT_GUIDE.md">Flight guide</a> ·
  <a href="docs/manual/booklet.pdf">Instruction booklet</a> ·
  <a href="docs/manual/print.pdf">Print and fold</a>
</p>

**Bring Starship home.** Find the tower, cancel your drift and tap **B** once. The arms close around the hull. Keep flying until the shoulders near the nose settle onto the rails.

| Line up | Tap B | Brake with A | Touch down |
| :---: | :---: | :---: | :---: |
| ![Steering toward the tower](docs/manual/steer.png) | ![In the gate with TAP B visible](docs/manual/approach.png) | ![The hull slides through closed arms](docs/manual/inside.png) | ![Ship seated at altitude zero](docs/manual/contact.png) |

## Getting started

Load the [ROM](build/rom/starship-catch.gb) in a Game Boy Color emulator or on a compatible cartridge for ModRetro Chromatic. In the ModRetro Codex plugin, open the project’s game preview. For the standalone browser export, run this from the repository root and open [localhost:8000](http://localhost:8000).

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory build/web
```

Pick **Normal** with Up or Down and press **A** or **START**. A fresh press of START skips the opening. At the title, **B** opens the three-page guide and **SELECT** opens [Flight Deck](docs/PILOT_GUIDE.md#flight-deck).

## Controls

| Handheld | ModRetro player | Standalone export | Action |
| --- | --- | --- | --- |
| D-pad | Arrow keys | Arrow keys | Navigate menus. Left and Right accelerate sideways. |
| A | Z | Z | Hold to brake the descent. Confirm a menu choice. |
| B | X | X | Tap once to close the arms. Go back in menus. |
| START | Enter | Enter | Launch, skip the opening or pause. |
| SELECT | P | Shift | Open Flight Deck from the title. Freeze or resume a replay. |

## Your first catch

1. **Cancel drift.** Follow the tower arrow. Release the D-pad to coast, then press the opposite direction until DRIFT reads zero inside the cyan gate.
2. **Tap B once.** Watch for TAP B as the tower comes into view. The arms take about half a second to close. Let go immediately. A second tap has no effect.
3. **Brake the descent.** BURN gives advance warning. At a speed of 60 on the first Normal flight, try holding A near ALT 36. Release at EASE if you risk climbing. Later flights start with less fuel.
4. **Stay centered.** HULL INSIDE means you can still slide between the rails. Keep the ship slow and upright until SHIP SEATED.

## Flight instruments

- **AIM** tracks position. **IN GATE** means you’re aligned right now. Check **DRIFT** to see whether you’ll stay there.
- **ALT** counts down to shoulder contact. Gold warns of excessive descent speed in the last 96 pixels. Cyan marks a gentle descent.
- **FUEL** shows the reserve as a percentage of the full tank. Each ignition costs six reserve units. Steering and continuous thrust also consume fuel.
- **ENG** counts active engines. The ship steps down from three engines as it slows. Keep watching the vertical speed after the arms close.

| Mode | Maximum DOWN | Maximum SIDE | Distance from center |
| --- | ---: | ---: | ---: |
| Normal · Pilot | 26 px/s | 15 px/s | ±7 px |
| Hard · Ace | 15 px/s | 7 px/s | ±4 px |

Hard also requires a level ship. Speeds use the whole numbers shown in the report. See [misses and corrections](docs/PILOT_GUIDE.md#misses-and-corrections) for specific recovery tips.

## Scoring

| Ship secured | A perfect catch | Flight report |
| :---: | :---: | :---: |
| ![Daylight close-up of the suspended ship](docs/manual/secured.png) | ![GO BANANAS celebration](docs/manual/perfect.png) | ![400 aim, 400 softness, 200 fuel](docs/manual/results.png) |

| Category | Maximum | Full marks |
| --- | ---: | --- |
| AIM | 400 | Settle within 13/16 of a pixel of center. |
| SOFT | 400 | Keep DOWN at 7 or less and SIDE at 3 or less. |
| FUEL | 200 | Keep at least 16 reserve units. |
| **Total** | **1,000** | **100%** |

## Pilot’s log

Normal, Hard and Endurance advance automatically. A skips ahead. Press B **on the report** for Options. A miss resets your streak. Press A to retry or B to return to the title. Flight Deck stores records in Pilot Log and lets you study the last successful approach in Last Replay. Keep your battery save when moving between emulators. Older records can survive a version change even when the replay cannot.

For a pocket guide, print the [duplex edition](docs/manual/print.pdf) at actual size on one US Letter sheet, portrait, flipping on the **long edge**. Cut horizontally across the middle. Fold each half down the center, with the cover and page 8 facing out. Nest pages 3–6 inside, with pages 4 and 5 at the center.

## Workshop

[GB Studio project](project.gbsproj) · [Development guide](docs/DEVELOPMENT.md) · [Flight mechanics](tools/GAMEPLAY.md) · [Presentation](tools/PRESENTATION.md) · [Artwork](art-source/README.md) · [History](docs/DEVELOPMENT_HISTORY.md)

Inspired by [SpaceX’s catch footage](https://www.youtube.com/watch?v=hI9HQfCAw64&t=136s). [Pilot tests](artifacts/pilot/runs.log) ran in emulation. Physical hardware remains untested.
