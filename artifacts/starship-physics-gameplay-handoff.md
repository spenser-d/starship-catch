# Starship Catch Physics and Gameplay Handoff

> **Archive · Physics handoff.** These notes describe an earlier build. See the [pilot guide](../docs/PILOT_GUIDE.md) for current controls.

Prepared December 8, 2026 for the implementation chat working on `project.gbsproj`.

Translate the Starship research into a short landing challenge: coast into position, brake hard, then guide a heavy Ship gently into the tower arms. Hovering should permit a brief correction while continuously spending the landing reserve. This is a tuning proposal; this handoff changes documentation only.

## Scope and evidence

The playable vehicle is Ship, the Starship upper stage. Super Heavy has different mass, engine selection and hover constraints; its numbers should not be used for Ship.

SpaceX publishes a roughly 52 m height, 9 m diameter, 1,600 t propellant capacity, and six engines comprising three sea-level Raptors and three Raptor Vacuum engines. Its May 2026 V3 introduction specifies 250 tonnes-force for the sea-level variant and 275 tonnes-force for the vacuum variant. Later Musk statements qualify reliably achievable Raptor 3 performance at roughly 230 tonnes-force.

The following gameplay inputs are modeling assumptions, not verified current flight-article specifications: 150 t dry mass, 45 t available immediately before the landing burn, 25 t consumed by the landing maneuver, and 20 t remaining after a nominal catch. Current Raptor 3 minimum thrust and usable post-catch residuals were not verified. The frequently quoted 40 percent throttle floor must remain an explicit game tuning choice.

The FAA figures of approximately 31 t in header tanks and 70 t in main tanks describe environmental landing-impact scenarios. They are not a normal landing budget or a measured post-catch reserve.

## Current project snapshot

Reinspect these files before editing because the implementation chat may have newer changes:

| File | Responsibility |
| --- | --- |
| `tools/gameplay.py` | Attempt initialization, fuel constants, reference events and scoring |
| `plugins/starship-flight/engine/src/states/starship.c` | Production flight physics, catch logic and rendering |
| `plugins/starship-flight/engine/src/states/starship_hud.c` | Native HUD drawing |
| `tools/simulate_gameplay.py` | Executable reference model and gameplay checks |
| `plugins/starship-flight/tests/native_parity.py` | Production C versus reference parity checks |
| `tools/GAMEPLAY.md` | Existing units, controls, scoring and verification notes |
| `README.md` | Player controls, opening sequence and build workflow |

At this snapshot:

- Fuel capacity is 1,800 units and the playable reserve is 180 units. The HUD starts at 10 percent of that nominal full tank.
- Main thrust spends one unit per update. At approximately 60 updates per second, 180 units permit about three seconds of continuous main thrust without side-jet consumption.
- Gravity adds one velocity unit every 12 updates; main thrust subtracts one every four updates. Gross engine acceleration is therefore approximately three times gravity while held.
- Lateral jets and automatic lateral braking spend the same reserve, at one unit per four firing updates.
- Main fuel is charged every firing update, while vertical thrust impulses occur only on every fourth global clock update. Check input-phase sensitivity when replacing this scheme.
- Production physics lives in native C. Changes also need matching initialization/reference/simulation updates; changing Python alone does not change the production flight loop.

## Proposed fuel interpretation

Keep the existing 180-unit attempt budget initially, but interpret it as the dedicated landing supply. Display its remaining fraction on the HUD.

| Quantity | Physical working model | Game units |
| --- | --- | --- |
| Start of playable landing approach | 45 t | 180 |
| Representative landing consumption | 25 t | 100 |
| Nominal remainder at catch | 20 t | 80 |
| Conversion | 0.25 t | 1 |

Under this model, `FUEL 100%` means the entire landing reserve is available. It does not mean a fully fueled 1,600 t Ship. A clean catch with 80 units left displays about 44 percent of the landing supply. The 45 t starting supply would be approximately 2.8 percent of the full launch propellant capacity.

The old 10 percent display would imply 160 t if interpreted literally against real tank capacity. Avoid mixing that full-tank scale with the new landing-reserve scale.

Retune the low-fuel warning with the denominator change. The current warning at 3 percent of a full tank corresponds to roughly 30 percent of the current playable reserve. Simply keeping a 3 percent threshold on the new reserve display would warn much later. Scoring thresholds also need review; the existing full fuel-score threshold is 36 units, or 20 percent of the playable reserve.

Treat the common supply for main and lateral thrust as a gameplay abstraction. The current side-jet cost is not a measured SpaceX consumption rate.

## Proposed thrust and control behavior

Use two clear powered phases:

| Phase | Engine behavior | Player experience |
| --- | --- | --- |
| Initial braking | Three sea-level engines, high thrust and rapid consumption | A late ignition leaves too much descent speed; an early ignition spends correction fuel |
| Final approach | Automatic reduction toward one engine, lower thrust and consumption | Small corrections near the arms feel deliberate and controllable |

Preserve A as the thrust request and left/right as steering. Keep engine selection automatic so the player does not need separate Raptor controls. A brief intermediate two-engine state can provide visual continuity. Gate the transition on braking needs as well as approach position so it does not remove necessary stopping authority.

For a starting physical model, use 250 tonnes-force per engine, 150 t dry mass, and mass equal to dry mass plus remaining propellant. These inputs produce:

| Condition | Gross thrust to weight ratio |
| --- | --- |
| Three engines at the start, mass 195 t | 3.85 |
| One engine at the start, mass 195 t | 1.28 |
| One engine at the nominal catch point, mass 170 t | 1.47 |

These are gross thrust ratios; net vertical acceleration also subtracts gravity. Thrust should become modestly more effective as propellant is consumed.

Using a game minimum of 100 tonnes-force per engine, one engine can balance the assumed landing weight. At 170 t, hover requires about 68 percent of a 250 tonnes-force maximum, or 74 percent of a 230 tonnes-force maximum. Two or three engines at that assumed minimum produce too much thrust for a stationary hover at 170 t.

When an engine is lit, respect the chosen minimum thrust rather than allowing arbitrary thrust down to zero. Exact throttle assistance and response to releasing A remain tuning decisions. Couple propellant consumption to the same integrated thrust that changes velocity, so rapid tapping or alignment with a clock phase cannot create unusually cheap braking.

## Time compression and hover allowance

Start tuning around five physical seconds per gameplay second. This is a pacing choice, not a claim that the existing pixel physics has that scale.

| Event | Physical working estimate | Gameplay target |
| --- | --- | --- |
| Powered landing maneuver | Approximately 18 seconds | Approximately 3 to 4 seconds |
| Extra hover after arresting descent | Approximately 20 to 40 seconds | Approximately 4 to 8 seconds |

The hover allowance assumes the nominal 20 t remainder, with roughly half to all of it available for useful firing. It is a conditional estimate, not demonstrated Starship endurance. Braking, lateral corrections and any diversion reduce it.

At the assumed 170 t landing mass and 330-second specific impulse, stationary hover initially consumes about 0.52 t per physical second. With the proposed conversion and time compression, that is roughly 10 game fuel units per gameplay second. A nominal 80-unit remainder therefore supports about eight gameplay seconds; 40 usable units support about four. There should be no separate free hover timer.

For an optional consistent underlying model, with thrust expressed in tonnes-force:

```text
mass_t = dry_mass_t + propellant_t
vertical_acceleration = gravity * (vertical_thrust_tf / mass_t - 1)
propellant_flow_t_per_second = total_thrust_tf / specific_impulse_seconds
```

Use total thrust for fuel consumption and the vertical component for vertical acceleration. Apply any physical-to-game time conversion consistently to integration and fuel use. Preserve readable screen motion through camera and world scaling, then tune approach conditions. The existing velocity clamps and stopping-distance controller will need reevaluation.

## Gameplay and hardware requirements

Preserve the existing continuous, unskippable orbital opening; A/Start launch handoff behavior; left/right steering; automatic arms; optional Hard B closure; pause; retry; and session records unless the implementation task explicitly changes them.

Keep the HUD focused on remaining landing fuel, descent/ascent speed, height above catch and arm state. Normal should remain approachable; Hard should continue to reward precise speed, alignment and timing. A successful soft catch with real fuel expenditure must still be able to earn a perfect score.

Use fixed-point math and bounded arithmetic in the native scene. A small lookup table or infrequent mass update is sufficient if division costs are material. Retain the authored sprite and palette budgets; extra engine state should not require separate simulation objects for every Raptor.

## Implementation acceptance checks

1. A normal and a hard approach can both achieve a soft catch through ordinary controls with attainable full scores.
2. An early arrival can hold near the arms briefly, while fuel falls continuously. Hover is possible only in an appropriate engine configuration.
3. A late burn can fail through excessive descent speed. Automatic engine reduction does not make an otherwise viable braking maneuver fail unexpectedly.
4. Holding thrust, tapping thrust and changing input phase all spend fuel consistently with delivered impulse.
5. Side thrust and powered lateral braking reduce the same displayed reserve; exhaustion disables powered assistance.
6. Decreasing mass changes thrust response gradually without sudden jumps or arithmetic overflow.
7. HUD percentages, warning thresholds, score thresholds and retry values use the same reserve definition.
8. Pause freezes physics and fuel. Retry restores the intended landing supply without breaking the opening or held-input protections.
9. Update source simulation, native parity checks and reference inputs as needed. Build the actual ROM and verify genuine emulator play; source-model success alone does not establish cartridge behavior.

## Research references

- [SpaceX vehicle specifications](https://new.spacex.com/vehicles/starship) for dimensions, propellant capacity, engine count and advertised payload.
- [SpaceX V3 introduction](https://www.spacex.com/updates#starship-v3) for propulsion changes and engine figures.
- [SpaceX Flight 15 plan](https://www.spacex.com/launches/starship-flight-15) for the representative 18-second landing sequence and reduction from three engines to two to one.
- [Musk October 2026 performance statement](https://teapawt.org/elonmusk/status/2114767355045871828) for the qualification about reliably achievable Raptor 3 thrust.
- [FAA environmental scenario](https://www.faa.gov/space/stakeholder_engagement/spacex_starship_ksc/SpaceX-SSH-LC-39A-Final-EIS-Volume-II-AppB6-ESA-NMFS-Part1.pdf#page=15) for the header/main-tank scenario masses, which are not a normal landing reserve specification.
