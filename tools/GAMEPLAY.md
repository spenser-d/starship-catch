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

The native scene also handles phase 7: a 120-engine-frame banana burst, after
which it hides all bananas and returns phase 3. It uses the exact authored
particle trajectories from presentation. Flight actors occupy slots 1 rear tip,
2 ship, 3 exhaust, 4 foreground arms; secured scenes have slots1..12 as bananas,
13 as the ship at its actual catch x, and14 as the closed foreground arm. The
rear structure is baked into the secured background. Particles are admitted
within the remaining scanline object budget. Generated `VAR_*` aliases bind C
to the authored variable registry.

## Units and assumed tuning

`tower_side` is 0 for left or 1 for right. Both Normal and Hard seed native RNG
and select rnd(2) on a new title launch. Retry preserves the selection.
`flight_right` and `secured_right` use exact horizontal reflections of the
approved backgrounds and arm frames. Physics keeps canonical left-tower
coordinates for equal difficulty; right-side controls and rendered positions,
tilt, RCS direction and celebration origins reflect into screen coordinates.
The mirrored hull origin is144*16-x. The right arm/rear-tip origins are69px.

The bottom HUD shows fuel, vertical speed, height, and arm state with a closure
meter throughout flight. A separate pinned TOWER card and arrow stay at screen
y=8 on the selected tower side, independent of camera scrolling. HUD glyphs
stay within the reserved 64-tile UI budget. Catch-arm objects remain behind the
HUD until clear of it; window priority prevents overdraw on the dark panel.

Positions and velocities use1/16pixel units. Flight starts at(112,40),
descending at8units/update with180fuel units. The HUD retains the requested10%
start on its1800-unit game scale. The underlying assumed model maps180units to
45t of landing propellant and uses150t dry mass. These are game tuning inputs.

`world.py` adds192pixels of upper-atmosphere coast. Flight is160x576; the usable
receiving span is x52..72 at y464, with the original2px perfect and6px capture
tolerances. The camera center clamps72..504 and hull origin clampsx0..144,
y0..504. Secured/celebration scenes keep their original local y272 anchor,
producing the same on-screen catch position when changing scene.

Main propulsion uses Q256 velocity impulse and propellant accounting:

- Gravity contributes21/256velocity units per update.
- Each sea-level engine represents250tf. Gross impulse is
  floor(21000*engine_count/(600+fuel)), preserving the assumed thrust/weight
  ratio while the mass gradually falls from195t toward150t.
- Each lit engine costs96/256fuel units/update, approximating330s Isp with
  about7.5physical seconds per game second for fuel pacing. World motion and
  vehicle/camera scale remain tuned for the game.
- Start with three engines. Below80pixels above the catch and at vy<=6,
  reduce to two. At vy<=3 reduce to one. A renewed fast descent restores two
  engines at vy>=8, then three at vy>=10/12. Selection is automatic.
- A requests full thrust from the selected engines. Releasing A coasts; there
  is no free hover assistance. One-engine button duty cycling can hold a hover.
- Charge fractional propellant and deliver proportional impulse every lit
  update. The final partial burn is prorated. Tapping cannot obtain the old
  fourth-global-tick thrust for a quarter of the cost.
- Keep fractional velocity and fuel carries through normal updates and pause;
  reset all carries and engine state on retry. Lit engines are represented by
  three/two/one plume frame groups in the existing16x32exhaust actor.

Left/right responds immediately, then adds one lateral unit every3firing
updates. Full lateral speed takes22updates. Powered release braking removes
one unit every2updates, stopping full drift in15updates over3.5pixels. Each
actual lateral impulse costs64/256fuel units; partial final impulses retain
fractional velocity. Main thrust has fuel priority. Empty tanks coast without
powered steering/braking; outward input against a stopped edge spends nothing.
Velocity bounds remain vx-8..8 and vy-8..16. Source positions stay signed until
clamped before conversion to native unsigned1/32pixel actor coordinates.

Both modes automatically acquire the projected descending path from y368,
96pixels above the catch. Closure follows approach height, holds during hover,
and reopens when the path is abandoned. Hard B overrides closure. Normal grades
an aligned rough catch through softness; Hard retains vy<=8,|vx|<=6 and
|tilt|<=1 impact limits. Fast crossings still check previous/current y.

The reference pilot coasts, predicts stopping distance through engine changes,
and uses ordinary controls. Both reference catches take548logical updates
(9.13simulation seconds), reach1000points, and retain78fuel units, roughly19.5t
in the assumed model. Hardware frame timing is established separately by ROM
playtests. From an assumed20t remainder, the host/native-C hover check supports
330updates (5.5simulation seconds); a genuine ordinary-input cartridge replay
also verifies120updates of stationary hover with decreasing fuel.

## Score

Alignment is400 points anywhere in the receiving span or within two pixels of
its edges, then loses six points per excess subpixel. Softness is400 at |vx|<=1
and vy<=2, with penalties above those bands.
Fuel is200points at >=36remaining (20% of the entry reserve), then scales as
fuel*50/9. Score1000
sets perfect1; all other scores set perfect0. Percentages truncate score/10.
The perfect fuel band explicitly allows real engine use. Session bests are
updated only on successful capture, separately by mode, and survive retries.

## Reason codes

1 tower strike; 2 too fast; 3 missed alignment/tilt; 4 early closure/arm strike;
5 late closure; 6 fell below tower; 7 out of bounds.

## Evidence and playback

Run `python3 tools/simulate_gameplay.py` from the project root. It verifies two
successful 1000-point catches using only ordinary button inputs, plus no-input
failure, early/late closure, release reversal, fuel exhaustion/coasting, missed
alignment, excessive speed, pause freezing, and retry/record persistence.

An independent interpreter runs the generated native event arrays and checks
every frame of both reference runs against the pure simulation. Generated
`reference_inputs.json` contains run-length encoded button holds for replay:
each run is548 simulation updates, final x60.25,y464,vx0,vy2/16,fuel78,
arms24,score1000. Begin the trace at the first
simulation tick after `init_attempt()`; opening/menu/fade frames are excluded.

This is authored logic and model evidence. Build the genuine ROM and play actual
emulator inputs to verify rendered timing, catch/arm presentation, and hardware
sprite/palette behavior.

## Native C parity

Run `python3 plugins/starship-flight/tests/native_parity.py`. It compiles the
exact production C using small host adapters and compares every gameplay
variable against the Python reference on every frame of both548-frame
perfect runs. It also verifies paused-state freezing and the exact 120-frame
banana phase transition. The adapters do not emulate actor rendering, banking,
CPU-cycle timing, or hardware sprite limits; genuine GBDK/emulator checks remain
the separate production acceptance evidence.
