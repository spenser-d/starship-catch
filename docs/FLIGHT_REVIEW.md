# Starship Catch · Flight 17 review

> **Archive · Flight 17.** These notes describe an earlier build. See the [pilot guide](PILOT_GUIDE.md) for current controls.

**The best moment is the last two seconds before contact.** The exhaust narrows as three engines become one, the arms close, and the pilot has to decide whether to release A. Let a viewer see that decision, hear the latch, and read the measured result. The game already has a memorable opening and a funny reward for mastery.

[Hard daylight run with sound](../artifacts/flight17/daylight.mp4) · [Test notes](../artifacts/flight17/verification.json) · [Compiled tile counts](../artifacts/flight17/tiles.json)

| Area | Finding and change |
| --- | --- |
| Gameplay | On Hard a straight, slow descent can still fail with excessive sideways speed. The failure report now tells that pilot to release the D-pad early. A vertical overspeed still calls for braking. The existing impulse model and catch tolerances stay intact. |
| Replayability | The fastest way to repeat a run used to give the same approach every time. Next Tower now mirrors the approach immediately, preserving the difficulty and counting consecutive catches. Retry still gives a pilot the same side for practice and clears the streak. |
| Sound | The warning, engine stages and latch already carry useful information. A short relay click at half travel makes the moving arms audible under thrust. Steering, ignition warnings and engine downshifts have priority. Test this on a small mono speaker before changing levels. |
| Animation | The shutdown used to look equally gentle at all speeds. A Normal impact above the Hard limit now compresses and rebounds for nine updates, up to two pixels. A soft landing stays still. The close-up retains the original sway, vapor and physical offset. |
| Design | A percentage alone obscured how the ship arrived. The report now includes vertical speed, absolute lateral speed and streak alongside the score breakdown. Both speeds are truncated pixels per second in the game's 60-tick convention. |
| Visuals | Both routes use the same daylight palette. Removing the isolated lightning mast leaves a clear shoreline. The confirmation panel now fills all 20 columns and centers the result and button prompt. |
| Graphics | A larger pointer with a white edge and cyan bracket makes the gate visible against the scale. Both flight scenes already use 178 of 178 available object tiles per bank. The HUD reuses its existing tiles. |

## What to test next

1. Give five new pilots three attempts without instructions. Count how many reach the arms, how many burn on the cue, and which instrument they watched. If the first burn is consistently late, test an earlier visual countdown against this build.
2. Ask returning pilots to alternate towers three times on Hard. Record retries and voluntary restarts. If switching sides becomes automatic, prototype a seeded wind challenge with the same conditions for every player. Keep practice deterministic.
3. Check rapid reversal, rough impact and banana burst on a Chromatic. Listen for the relay over the engines and check the silhouette against the water. The emulator cannot establish speaker balance or LCD contrast.

## Clip and post

The clip is a continuous Hard run with native sound, enlarged at integer scale. For a shorter teaser start at the burn prompt. Keep the report on screen long enough to read. Leave the opening cinematic for people who launch the game.

Suggested post

> Can you catch Starship twice in a row on a Game Boy Color?<br>
> 160 × 144 pixels. Three engines down to one. My first catch hit 7 px/s down and zero sideways.<br>
> The next tower is on the other side.
