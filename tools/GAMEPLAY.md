# Native gameplay

[Player guide](../docs/PILOT_GUIDE.md) · [Build and checks](../docs/DEVELOPMENT.md#build-and-test) · [Window and scene timing](PRESENTATION.md)

The [native update](../plugins/starship-flight/engine/src/states/starship.c) owns live flight. GB Studio events initialize the attempt, unlock the scene and handle transitions. Assembly uses the initialization helpers in `gameplay.py`. Its historical VM physics and the Python simulator still describe earlier releases. Use `starship_update()` and [starship_limits.h](../plugins/starship-flight/engine/include/states/starship_limits.h) for current behavior.

Phase 8 moves the entry into live control in phase 2. Phase 11 holds retries for HUD setup. Phase 6 pauses. Phase 12 animates a miss. After a catch, phase 10 absorbs the load and shuts down the engines, phase 9 shows the close-up and phase 7 handles the optional celebration.

## Units and assumed tuning

`tower_side` is 0 for left or 1 for right. Both Normal and Hard seed native RNG
and select rnd(2) on a new title launch. Retry preserves the selection.
The right-hand flight, close-up and coastal scenes reflect the tower
backgrounds and arm frames horizontally. The caption stays left to right. Physics
uses left-tower coordinates for both sides. On the right, the game reflects
the controls, rendered positions, tilt, exhaust direction and celebration origins.
The mirrored hull origin is `144 * 16 - x`. Both right arm origins are at x=69.

Positions are in sixteenths of a pixel. A velocity of one means one subpixel per update. Instruments display the magnitude as `floor(abs(v) * 60 / 16)` pixels per second. A positive vertical velocity means descent. At first handoff the canonical origin is (112, 40) pixels and vy is 8. Engine actor positions use 32 units per pixel.

## Propulsion and steering

- Gravity contributes 21/256 of a velocity unit per update. Vertical velocity is limited to −8 through +16. Saturation discards outward fractional momentum.
- Each transition from unpowered to powered flight consumes six reserve units. Each lit engine then requests 96/256 units per update. Gross impulse in fractional units is `floor(21000 * engines / (600 + fuel))`. A partial payment scales the impulse down. The fuel display uses 1,800 units for a full tank and a 180-unit meter.
- Start with three engines. At y ≥ 384 and vy ≤ 6 step down to two. At vy ≤ 3 step down again to one. Acceleration restores two at vy ≥ 8, three at vy ≥ 10 from two, or all three at vy ≥ 12. Mission 6 limits the count to two.
- Steering responds on the first update. A held direction normally adds an impulse every three updates, or every six during a powered descent in the last 32 pixels. Each full pulse costs 64/256 units and changes vx by one. Lateral velocity saturates at ±8. Neutral input levels the ship while preserving drift.
- The [guidance table](../plugins/starship-flight/engine/include/states/starship_guidance.h) calls BURN at ALT 46 at terminal speed, six pixels earlier above 130 fuel units. The two-engine mission and late-ignition mission have their own cues. School lesson 1 fires the main engines at ALT 38. B remains manual.

## Interception geometry

The rail sits at world y=477. In the 16 × 48 sprite, the bells extend to row 45 and the support lugs sit at row 13. The bells reach rail height at ship y=432. The lugs arrive at y=464, which defines ALT 0. The hull can therefore descend another 32 pixels between the arms.

1. Inside the gate at ALT 48 or below, the HUD offers TAP B. This is guidance. The controller accepts an earlier tap.
2. The first B sample starts a sweep. `CATCH_LOCK` counts 1–32. The meter uses `(3 * ticks + 1) >> 2` and the nine poses use `floor(arms / 3)`. Releasing or pressing again cannot change the stroke.
3. The game checks tower contact first. If the descending bells cross the rail plane within 16 pixels of center and the arms were already closed on the previous update, they strike. Closing on that crossing admits the hull.
4. Closed arms check lateral clearance while the hull slides. Leaving the gate within rail reach causes a miss. A distant ship misses the gate at seating. The remaining altitude at closure never decides the result by itself.
5. On the downward lug crossing, test alignment and tilt, then speed and drift, then full closure. Only a successful crossing seats the ship and computes the score.

| Limit | Normal | Hard |
| --- | ---: | ---: |
| Gate about canonical x=62 | ±7 px | ±4 px |
| Maximum vy | 7 (26 px/s) | 4 (15 px/s) |
| Maximum absolute vx | 4 (15 px/s) | 2 (7 px/s) |
| Maximum absolute tilt | Unrestricted | 1 |

## Score

Use integer arithmetic at contact. Clamp AIM and SOFT individually to 0–400. The report truncates total points divided by ten to a percentage.

| Component | Points |
| --- | --- |
| AIM | `400 - 6 * max(0, floor((abs(x - 992) - 12) / 2))` with x in subpixels |
| SOFT | `400 - 50 * max(0, abs(vx) - 1) - 40 * max(0, vy - 2)` |
| FUEL | 200 at 16 units or more, otherwise `12 * fuel` |

## Runs, saves and replay

[Flight Deck](../plugins/starship-flight/engine/src/states/flight_deck.c) derives starting conditions from the mission or code. Codes 1–9999 are challenges, 10001–10999 are Endurance legs, 11001–11003 are lessons and 12001–12999 are standard flights. With `i = min(leg - 1, 12)`, Normal starts with `116 - 4*i` fuel and Hard or Endurance with `102 - 3*i`. Height and horizontal offset keep varying after fuel reaches its floor.

[Flight log](../plugins/starship-flight/engine/src/states/flight_log.c) alternates two 4 KiB pages in RAM bank 3. Version 5 retains compatible older records and suppresses older input streams. A successful recorded flight stores mode, side, mission, code and run-length encoded input. SELECT freezes playback and Right steps it. Playback cannot commit a score.

## Failure codes

| Code | Check |
| --- | --- |
| 1 | Tower strike |
| 2 | Excessive vertical or lateral speed. The loss panel can distinguish drift or an exhausted overburn. |
| 3 | Missed gate, side contact or excessive tilt. Missions 7–8 can display OFF CENTER. |
| 4 | Engine bells hit a previously closed rail. The failure pose holds the bell at contact. |
| 5 | Shoulders arrived before the 32-update stroke finished. |

See the [input tests](check_pilot.py), [replay test](check_recorder.py) and [recorded results](../artifacts/pilot/runs.log).
