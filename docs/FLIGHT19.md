# Flight 19 · Landing burn

> **Archive · Flight 19.** These notes describe an earlier build. See the [pilot guide](PILOT_GUIDE.md) for current controls.

[Current ROM](../build/rom/starship-catch.gb) · [Watch two Hard catches with sound](../artifacts/flight19/two-catches.mp4)

| Start braking | Release thrust | Review the catch |
| --- | --- | --- |
| ![BURN](../artifacts/flight19/approach.png) | ![EASE](../artifacts/flight19/ease.png) | ![Report](../artifacts/flight19/results.png) |

Press A when BURN appears. If EASE appears with a falling chirp, release A.
Watch the descent speed and tap A again if needed. The cue estimates how much
height is left for a sustained burn. It never takes control. A well-timed burn
can go straight to contact without EASE.

Normal accepts impact speeds through 45. A faster aligned arrival with closed
arms produces TOWER SAVE, a retry without a score or streak. Hard still
requires 30 or less, low drift and a level ship. A climb followed by fuel
exhaustion and a fast fall gets its own OVERBURN advice.

## What changed under the hood

At terminal speed, residual gravity used to accumulate and wrap in the
fractional velocity. That changed the next burn's stopping distance. The
integrator now discards momentum pointing past the cap and preserves inward
acceleration. Engine count, available propellant and steering still matter.

The HUD loads static labels once and writes changed instruments during flight.
Retry setup installs the camera and HUD while the ship is stationary. Timing
below starts at control handoff and ends at contact. Loading, menus and
celebrations are outside that interval.

| PyBoy 2.7, ignition at ALT 44 | Flight 18 missed updates | Flight 19 missed updates |
| --- | ---: | ---: |
| First tower, either mode | 64 | 0 |
| Second tower, either mode | 82 | 0 |

Each run steered to the same coordinate, coasted to the indicated altitude
and held A. The new runs recorded 519 and 518 consecutive display frames
with one physics tick each. All four scored 100% and reproduced identical
state traces on a second boot. The old run includes setup delays while
control was already marked live. See the [baseline](../artifacts/flight19/baseline.json)
and [new traces](../artifacts/flight19/cadence.json).

## How forgiving is the burn?

From the first visible prompt on the tested Hard approach, held burns at
delays 8 through 12 frames scored 100%. Delays 13 through 28 produced
progressively rougher catches. Later attempts missed. Holding indefinitely
at delays 0 through 7 still climbed and ran dry. Releasing 12 frames after
the first gentle-speed cue recovered all eight for 80–88%. These are scripted
inputs on one approach, not player success rates.

[Burn and steering trials](../artifacts/flight19/burn.json) · [21 matching cartridge and web ROM frames](../artifacts/flight19/verification.json) · [Tile budgets](../artifacts/flight19/tiles.json)

Both flight scenes use 176 of 178 available sprite tile slots per bank under
the project checker. Celebration actors now load only outside flight. The
daylight scenery and close-up remain intact. Physical Chromatic timing, audio,
controls and cartridge behavior still need a hardware pass.
