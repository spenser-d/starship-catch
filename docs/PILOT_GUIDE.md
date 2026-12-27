# A pilot’s guide to the shoulder catch

[Controls](../README.md#controls) · [ROM](../build/rom/starship-catch.gb) · [Booklet](manual/booklet.pdf) · [Duplex edition](manual/print.pdf)

**B moves the arms. A controls how fast you fall.** Once the hull is between the arms you still have to land. The small supports below the nose carry the ship’s weight.

## Read the catch

| Start closing | Keep braking | Slide between the rails | Seat the shoulders |
| :---: | :---: | :---: | :---: |
| ![Tap B](manual/approach.png) | ![Arms closing](manual/closing.png) | ![Hull inside](manual/inside.png) | ![Ship seated](manual/contact.png) |

These four frames come from the same perfect Normal landing. We tapped B at ALT 43 and started the burn at ALT 36. The report showed DOWN 7 and SIDE 0. Treat these as practice targets for the opening flight. Your approach changes as the fuel load, height and initial drift change.

- **Find the tower.** It can appear on either side. Push toward it, coast, then push the other way to stop. Watch the marker and drift arrow separately.
- **Commit once.** TAP B appears inside the gate at ALT 48 or lower. The arms sweep inward over 32 updates. You can tap while steering or burning. Waiting for the shoulders to reach the rails leaves too little time.
- **Fly through the closing motion.** The rails can surround the hull long before touchdown. If they close across the empty approach, the engine bells can strike them. Keep the ship between the rails and let the shoulders settle.
- **Manage the burn.** BURN is an advance cue. The engine count drops as you slow down. Release A at EASE to avoid climbing. Every restart costs six fuel units before the engines produce thrust.

### How much time do I have?

A slower descent gives you more time after closure. In a [Hard approach test](../artifacts/pilot/runs.log) we began braking at ALT 38 and tapped B at ALT 31. The rails finished closing at ALT 11. The ship continued through them to earn 1,000 points. A previous build rejected that approach.

| Tap registered | Halfway closed | Sliding | Almost seated |
| :---: | :---: | :---: | :---: |
| ![First update](../artifacts/pilot/slow-stroke1.png) | ![Sixteen updates](../artifacts/pilot/slow-stroke16.png) | ![Thirty-six updates](../artifacts/pilot/slow-stroke36.png) | ![Eighty-four updates](../artifacts/pilot/slow-stroke84.png) |

## Misses and corrections

| Message | What happened | Try this |
| --- | --- | --- |
| ARM STRIKE | The bells met arms that had already shut. | Let the ship get closer. Tap B once when the cue appears. |
| LATE CLOSURE | The shoulders crossed before the arms finished. | Begin closing sooner. Holding B longer won’t speed them up. |
| TOWER STRIKE | The ship drifted into the tower. | Start countersteering earlier. |
| MISSED GATE or OFF CENTER | The hull left the opening or the shoulders missed the seat. | Center the marker and remove sideways speed before closure. |
| SIDE DRIFT | You crossed the rails moving sideways too fast. | Use a short opposite burn while there’s still room. |
| EXCESS TILT | Hard requires a level ship. | Finish your correction and release the D-pad before contact. |
| TOO FAST | Descent speed exceeded the limit. | Start braking sooner. Check DOWN on your next successful report. |
| OVERBURN | A climb used up the reserve before you landed. | Ease off sooner and avoid repeated ignitions. |

![Engine bells resting on closed arms after an arm strike](../artifacts/pilot/blocked.png) ![Late closure after missing the input](../artifacts/pilot/late.png)

## Flight Deck

![Flight Deck menu](manual/deck.png)

Choose **Flight Deck** or press **SELECT** at the title. Up and Down choose a page, A opens it, and B returns. Use Left and Right to change lessons or missions.

| Page | How to use it |
| --- | --- |
| Flight School | Lesson 1 handles the main burn. Steer and tap B yourself. Lesson 2 starts centered so you can work on braking. Lesson 3 adds sideways motion. |
| Missions | Clear the eight assignments in order. Read each briefing before launch. The first two use Normal limits and the others use Hard limits. |
| Challenge Code | Pick a digit with Left or Right and change it with Up or Down. A launches codes 0001–9999. Try 1729. The code fixes the side, starting position, drift, altitude and fuel. Compare POINTS and remaining fuel under LEFT. |
| Endurance | Alternate tower sides under Hard limits. A miss ends the run. Retry returns to leg one. |
| Pilot Log | Review best percentages, top streak, catch count and mission progress. Mission briefings show individual bests. |
| Last Replay | Watch the last saved catch. SELECT freezes or resumes it. Press Right while frozen for one update. Replaying a landing leaves the save unchanged. |

### Mission briefings

| Mission | What to practice |
| --- | --- |
| 1 · Nominal Return | Stop in the gate, tap B and time a three-engine burn. |
| 2 · Long Crossing | Steer early. Leave enough room to brake sideways. |
| 3 · Cross Drift | Follow the tower arrow even if your starting motion takes you away from it. |
| 4 · Low Reserve | Coast between corrections and avoid unnecessary relights. |
| 5 · Late Ignition | Main thrust becomes available at ALT 40. Line up first. |
| 6 · Two Engines | You have at most two engines. Prepare for the earlier burn near ALT 72. |
| 7 · Dead Center | Stay within four pixels of the center and keep the ship level. |
| 8 · Final Approach | Cancel the starting drift, cross the gap and save enough fuel to settle. |

## Reports, streaks and saves

The [score breakdown](../README.md#scoring) rewards precision, a soft landing and fuel left. Normal allows DOWN 26 and SIDE 15. Hard allows DOWN 15 and SIDE 7. Those are catch limits. A perfect softness score needs DOWN 7 or less and SIDE 3 or less.

Normal, Hard and Endurance advance after a short report. Press A to move on sooner or B on the report for Options. Start pauses during flight. Retry, a miss or returning to the title resets your run. Fuel falls and incoming speed increases through flight 13. Starting positions keep changing afterward.

The game saves successful catches to cartridge RAM. Use an emulator that retains battery saves. A new catch replaces Last Replay. The game keeps compatible records from older saves and retires incompatible replay inputs.

[Developer setup and verification](DEVELOPMENT.md) · [Physics and scoring formulas](../tools/GAMEPLAY.md) · [Earlier flights](DEVELOPMENT_HISTORY.md)
