# Starship Catch · Flight 25

> **Archive · Flight 25.** These notes describe an earlier build. See the [pilot guide](PILOT_GUIDE.md) for current controls.

[Current ROM](../build/rom/starship-catch.gb) · [Gameplay with sound](../artifacts/flight25/two-catches.mp4) · [Browser export](../artifacts/flight25/starship-catch-web.zip)

| Flight Deck | Flight Director | Share a result |
| --- | --- | --- |
| ![Menu](../artifacts/flight25/modes/challenge-menu.png) | ![Two engines](../artifacts/flight25/modes/missions-6-brief.png) | ![Challenge 1729](../artifacts/flight25/modes/challenge-1-report.png) |

## Quick start

Select Normal or Hard and press A. Press Start again during the opening to skip it. B on the title opens the guide. Select jumps to Flight Deck. You can also choose Flight Deck with the D-pad and A.

Steer toward the tower. Let go early so the ship can stop drifting. Hold A at BURN and release at EASE. A short tap can correct a descent that starts accelerating again. The tower closes on its own. A fresh A press can shorten the close-up and celebration. Release A and press it again when REPORT appears.

## Flight Deck

- **Flight School** offers three exercises. Learn alignment with automatic braking, practice a burn already lined up, then cancel drift and land. Left and Right change lessons.
- **Missions** unlock in sequence. Left and Right select missions. A launches the next briefing after each report. The first two use Normal limits. Starting at mission 3, keep vertical speed at 30 or below, reduce drift and level the hull.
- **Challenge Code** accepts 0001 through 9999. Pick a digit with Left or Right, change it with Up or Down, then press A. The same code determines tower side, starting position, drift, height and propellant. Compare POINTS and then remaining fuel under LEFT. Code 1729 is a good first challenge. The verification pilot scored 960 with 84 units left.
- **Endurance** alternates tower sides under Hard limits. Each leg starts lower and with less fuel until leg 13, then continues at that difficulty with changing starting offsets. A miss resets the run.
- **Pilot Log** shows best scores, longest run, lifetime catches and completed missions. Mission briefings include individual bests.
- **Last Replay** plays back the most recent successful approach. Press Select to freeze or resume, and Right to advance one physics tick while frozen. Start opens the regular pause menu. Playback does not write a new result.

| Mission | Change | Flying tip |
| --- | --- | --- |
| 01 Nominal Return | Normal limits | Aim first and brake second. |
| 02 Long Crossing | Greater distance | Steer early. |
| 03 Cross Drift | Initial lateral velocity | Check which way the marker is moving. |
| 04 Low Reserve | 112 fuel units | Minimize corrections. |
| 05 Late Ignition | Ignition locked above ALT 40 | Be aligned before the lock releases. |
| 06 Two Engines | Reduced braking authority | Begin around ALT 72. |
| 07 Dead Center | Four pixels either side of center | Aim for the middle of the gate. |
| 08 Final Approach | Narrow gate, drift, long crossing and low reserve | Cancel drift before ignition. |

## Engineering notes

**20 · Contact.** Load on the carriage determines compression, recoil and camera movement. Perfect, ordinary, rough and emergency arrests travel 0, 1, 3 and 5 pixels respectively. Failed intercepts continue for 20 updates. A tower save still breaks the streak.

**21 · Presentation.** The two coastal mist actors double as foreground cloud streaks during descent. The daylight setting, clear skyline and hull remain. Contact grade controls sway and vapor movement in the close-up.

**22 · Sound.** Engine stages, trim and guidance have separate priorities. Five contact cues distinguish precise, ordinary, rough, emergency and failed interceptions. The vent and confirmation follow the latch.

**23 · Replayability.** Campaign, training, code and endurance use the same native flight loop. Challenge scores expose raw points so players can compare catches with the same rounded percentage.

**24 · Storage.** The ROM declares 32 KiB of cartridge RAM. The recorder uses bank 3 with alternating 4 KiB pages, a checksum and a final commit marker. A recording stores the starting conditions and changes in controller input. Paused frames do not consume the recording. Only the latest successful approach is available. An unusually long or input-heavy recording that exceeds its page cannot commit a new record. The previous result stays readable. Emulator save support must be enabled.

## Flight 25 verification

| Check | Result |
| --- | --- |
| [Timing](../artifacts/flight25/cadence.json) | Both modes and tower directions repeated from cold boot with no missing simulation updates during the sampled flights |
| [Missions and modes](../artifacts/flight25/missions.json) | All eight missions and all three lessons cleared. Code 1729 reproduced the same flight twice |
| [Endurance](../artifacts/flight25/endurance.json) | 25 consecutive catches with zero measured gaps, followed by a deliberate miss and successful reset |
| [Recorder](../artifacts/flight25/recorder/recorder.json) | Three emulator boots, 519 matching ticks, byte-identical save after replay |
| [Burn sweep](../artifacts/flight25/burn.json) | 46 ignition timings, eight early-burn recoveries and seven steering stress patterns |
| [Graphics](../artifacts/flight25/tiles.json) | Both flight scenes use 176 of 178 available sprite slots per bank under the tile checker |
| [Interface](../artifacts/flight25/verification.json) | 21 matching screen captures between cartridge and web ROM in PyBoy |
| [Native parity](../artifacts/flight25/parity.json) | 2,000 varied states, plus contact, engine and instrument checks |

The compiled cartridge is a 256 KiB Game Boy Color ROM. All tests above ran on a host or emulator. No connected Chromatic was detected. On the physical Codex cartridge, verify display legibility, audio balance, held buttons during transitions, a full run on both sides, and a saved catch after a power cycle. Back up any existing cartridge data before flashing.
