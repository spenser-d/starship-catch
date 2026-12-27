# Flight 27 • Manual catch

> **Archive · Flight 27.** These notes describe an earlier build. See the [pilot guide](PILOT_GUIDE.md) for current controls.

Built on Flight 25. Use build/rom/flight27.gb or the build/web27 export. The default ROM contains the latest build.

## Flying

Use the arrows to accelerate sideways. Release to coast. Steer against DRIFT until it reads zero with the needle in the gate. The arrow next to AIM points toward the gate. DRIFT shows actual lateral movement in screen coordinates.

Z fires the engines. The burn call is advance warning. Every ignition costs six reserve units in addition to continuous flow. A premature burn can leave too little fuel to arrest the final fall.

Hold X at HOLD B until contact. Closing takes 16 updates. An early squeeze displays RELEASE B. Allow the arms to fully reopen before trying again.

| Mode | Gate radius | Maximum descent | Maximum drift | B cue | Initial reserve | Minimum reserve |
| --- | --- | --- | --- | --- | --- | --- |
| Normal | 7 px | 26 px/s displayed | 15 px/s | ALT 21 | 116 | 68 |
| Hard | 4 px | 15 px/s | 7 px/s displayed | ALT 15 | 102 | 66 |

Normal, Hard and Endurance automatically advance after a brief report. X opens options during the report. A miss resets the streak. Reserve and starting speed scale through flight 13. Starting positions continue to vary thereafter. The first school lesson assists the vertical burn only.

## Verification

Run these from the project directory with PyBoy installed and matching debug symbols.

```
python3 tools/check_pilot.py
python3 tools/check_recorder.py --rom build/rom/flight27.gb --output artifacts/flight27
```

The older auto-braking reference model and its cadence and parity tests describe Flight 25. Use the two ROM tests above for manual flight. Version 1 save records carry over, but their obsolete input replays are disabled. No physical cartridge was written.
