# Starship Catch · Flight 18

> **Archive · Flight 18.** These notes describe an earlier build. See the [pilot guide](PILOT_GUIDE.md) for current controls.

![Two consecutive catches](../artifacts/flight18/catch-and-report.png)

[Watch both approaches with sound](../artifacts/flight18/two-catches.mp4) · [Current ROM](../build/rom/starship-catch.gb) · [Controls](../README.md#controls)

## How it plays

| Moment | What to do |
| --- | --- |
| Title | Select Normal for a forgiving approach or Hard for strict contact limits. How to Fly has three pages. A or Right advances, Left goes back, B exits. |
| Descent | Follow TOWER. Release the D-pad to brake. IN GATE means your current position is between the arms. Sideways drift can still carry you out. |
| Burn | A gold A appears with BURN. Hold to brake, then ease off as the speed drops. |
| Pause | START freezes flight. Choose Resume or press B to return. Retry resets your streak. |
| Miss | Read the cause and correction. Press A to retry the same tower or B for the title. |
| Catch | Wait for the clamp to close and the gold A prompt. Release your burn, then press A to open the report. |
| Report | Cyan bars mean full points. Gold marks a deduction. A goes straight to the opposite tower. B opens Options, where B returns to the report. |

The second landing in the clip earned 88%. It kept every aim and fuel point, but impact speed cost 120 points for softness. The game counts both catches in the streak.

## Verification

[Input log and captured frames](../artifacts/flight18/verification.json) · [Tile allocation](../artifacts/flight18/tiles.json) · [Native implementation](../tools/PRESENTATION.md)

The replay tests use a clean PyBoy boot and compare the web and handheld cartridges at each checkpoint. Run `python3 tools/check_interface.py` with the matching debug build. The clip follows the Hard inputs, pauses on the first report for 80 extra frames and holds the last frame for two seconds. The recording uses 6× nearest-neighbor scaling and stereo emulator audio with DC filtering and gain. Physical hardware has not been tested.
