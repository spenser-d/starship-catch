# Flight implementation and verification

Production flight uses the project-local `STARSHIP` scene plugin under
`plugins/starship-flight/engine/`. Its native `starship_update()` performs one
simulation tick and direct actor/camera/HUD-data updates per engine frame.
It leaves the upstream engine intact and adds a dedicated scene type. Native
GB Studio scripts still own menus, introduction, attempt initialization, pause,
results, and HUD initialization; native C draws the HUD. Scene scripts must
unlock before waiting for native state updates. Player physics runs in phase 2;
phase 6 freezes it. Phase 8 moves the entry at its live descent velocity before
handing off in the same flight scene.

`gameplay.py` retains editor-readable event builders for initialization and as
the executable logic reference. Its `tick()`/`render()` are deliberately absent
from the production per-frame VM loop: actual ROM profiling found that the full
scripted path took approximately six hardware frames per simulation tick.

Phase 9 animates the catch for 120 updates before returning to phase 3.
Secured slots 13 and 14 hold the ship and foreground girder. Slots 15 and
16 hold vapor. Once the vapor clears, perfect catches run phase 7 using
slots 1 through 12 for a 120-frame banana burst. The stationary hull and
beam use 28 objects together. Their busiest rows can use all ten hardware
slots, so particle admission checks each occupied scanline.

## Units and assumed tuning

`tower_side` is 0 for left or 1 for right. Both Normal and Hard seed native RNG
and select rnd(2) on a new title launch. Retry preserves the selection.
`flight_right` and `secured_right` use exact horizontal reflections of the
tower backgrounds and arm frames. The caption stays left to right. Physics
uses left-tower coordinates for both sides. On the right, the game reflects
the controls, rendered positions, tilt, jet direction and celebration origins.
The mirrored hull origin is `144 * 16 - x`. Both right arm origins are at x=69.

The bottom HUD shows fuel, vertical speed, height, and arm state with a closure
meter throughout flight. A separate pinned TOWER card and arrow stay at screen
y=8 on the selected tower side, independent of camera scrolling. HUD glyphs
stay within the reserved 64-tile UI budget. Catch-arm objects remain behind the
HUD until clear of it; window priority prevents overdraw on the dark panel.

Positions use sixteenths of a pixel. Flight starts at (112, 40), descending
at 8 subpixels per update with 180 fuel units. A full tank holds 1,800 units,
so the initial HUD reads 10%. The game models that reserve as 45 t of
propellant and assumes a dry mass of 150 t.

`world.py` adds 192 pixels of upper-atmosphere coast. The flight scene is
160×576 pixels. The receiving span runs from x=52 to 72 at y=464, with a
2-pixel tolerance for perfect aim and 6 pixels for capture. The camera center
ranges from y=72 to 504. The hull origin ranges from x=0 to 144 and y=0 to
504. The close-up places the ship center at 98 plus the catch offset from
x=62, reflected about x=80 for the opposite tower. The final ship and camera
heights are y=260 and y=240 respectively.

### Propulsion

- Gravity adds 21/256 velocity units per update.
- Each engine represents 250 tf. Gross impulse is
  `floor(21000 * engine_count / (600 + fuel))` as mass falls from 195 t to 150 t.
- Each lit engine costs 96/256 fuel units per update. The fuel model assumes
  330 s specific impulse and about 7.5 physical seconds per game second.
- Start with three engines. Within 80 pixels of the catch, drop to two at
  `vy <= 6`, then one at `vy <= 3`. A faster descent restores a second engine
  at `vy >= 8` and a third at `vy >= 10`. At `vy >= 12` all three come on
  regardless of the previous stage.
- A requests full thrust from the selected engines. Releasing A lets the ship
  coast. Pulsing A with one engine can hold a hover. A partial final burn
  delivers impulse proportional to fuel spent.
- Fractional velocity and fuel persist across updates and pauses. Retry resets
  both carries and engine staging. The 16×32 exhaust actor shows the active
  engine count.

Left or right adds one lateral unit immediately and every 3 firing updates
thereafter. Full lateral speed takes 22 updates. Releasing the D-pad removes
one unit every 2 updates, stopping full drift in 15 updates over 3.5 pixels.
Each lateral impulse costs 64/256 fuel units. Partial impulses retain fractional
velocity. Main thrust has priority. Empty tanks disable steering and braking.
Pushing outwards at a stopped edge spends nothing. Velocity limits are
`-8 <= vx <= 8` and `-8 <= vy <= 16`. Positions stay signed until clamped
and converted to unsigned actor coordinates in units of 1/32 pixel.

### Approach

Both modes acquire a projected descending path starting at y=368, 96 pixels
above the catch. Closure follows approach height, holds during hover and
reverses when the ship abandons the path. Holding B in Hard forces closure.
Normal grades an aligned rough catch through softness. Hard also requires
`vy <= 8`, `abs(vx) <= 6` and `abs(tilt) <= 1` at impact. The game checks
both previous and current y to detect fast crossings.

The reference pilot coasts and predicts stopping distance through engine
changes. Both catches take 548 simulation updates (9.13 simulation seconds),
score 1,000 points and retain 78 fuel units (19.5 t in the model). Cartridge
frame timings are measured separately. With 20 t left, the native C hover test
supports 330 updates (5.5 simulation seconds). A cartridge replay also verifies
120 updates of stationary hover with decreasing fuel.

## Score

- **Aim** awards 400 points within two pixels of the span, then deducts six
  per additional subpixel.
- **Softness** awards 400 points at `abs(vx) <= 1` and `vy <= 2`, with
  penalties above those bands.
- **Fuel** awards 200 points for at least 36 units (20% of the reserve).
  Below that threshold the score is `floor(fuel * 50 / 9)`.

Only 1,000 points sets `perfect = 1`. The displayed percentage is
`floor(score / 10)`. Successful catches update separate session records for
each mode. Both records survive retries.

## Reason codes

1. Tower strike
2. Too fast
3. Missed alignment or excessive tilt
4. Early closure or arm strike
5. Late closure
6. Fell below the tower
7. Out of bounds

## Evidence and playback

Run `python3 tools/simulate_gameplay.py` from the project root. It verifies two
successful 1000-point catches using only ordinary button inputs, plus no-input
failure, early/late closure, release reversal, fuel exhaustion/coasting, missed
alignment, excessive speed, pause freezing, and retry/record persistence.

An independent interpreter runs the generated native event arrays and checks
every frame of both reference runs against the simulation. The generated
[reference inputs](reference_inputs.json) contain run-length encoded button
holds. Each run ends after 548 updates at (60.25, 464) with `vx=0`,
`vy=2/16` pixel per update, 78 fuel units, arm position 24 and 1,000 points.
Start at the first simulation tick after `init_attempt()`, excluding opening,
menu and fade frames.

For rendered timing, catch animation, palette and sprite checks, see the
[cartridge replay report](../artifacts/daylight/verification.json).

## Native C parity

Run `python3 plugins/starship-flight/tests/native_parity.py`. It compiles the
exact production C using small host adapters and compares every gameplay
variable against the Python reference on every frame of both 548-frame
perfect runs. It also verifies paused-state freezing and the exact 120-frame
banana phase transition. The adapters do not emulate actor rendering, banking,
CPU-cycle timing, or hardware sprite limits; genuine GBDK/emulator checks remain
the separate production acceptance evidence.
