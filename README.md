<h1 align="center">
  <img src="docs/manual/cover.png" width="816" alt="Starship Catch · Instruction Booklet">
</h1>

<p align="center">
  <b>1 PLAYER &nbsp; • &nbsp; GAME BOY COLOR &nbsp; • &nbsp; MODRETRO CHROMATIC</b><br>
  <a href="build/rom/starship-catch.gb">Game ROM</a> &nbsp; / &nbsp;
  <a href="#getting-started">Play in your browser</a> &nbsp; / &nbsp;
  <a href="docs/manual/booklet.pdf">Read the booklet</a> &nbsp; / &nbsp;
  <a href="docs/manual/print.pdf">Print and fold</a>
</p>

> **Tower to Starship.** We have you in sight. Ten percent fuel remaining.
> Bring her in.

Somewhere under those clouds, two steel arms are waiting for you. Find the
tower, line up between the arms and fire your engines just in time to settle
into their grip. There's no landing pad down there!

**Contents** &nbsp; [Getting started](#getting-started) · [Controls](#controls) ·
[Flight instruments](#flight-instruments) · [Your first catch](#your-first-catch) ·
[Scoring](#scoring) · [Pilot's log](#pilots-log)

## Getting started

**On a handheld or emulator** load [Starship Catch](build/rom/starship-catch.gb)
on a Codex cartridge for ModRetro Chromatic or open it in a Game Boy Color
emulator.

**In a browser** run the following command from the repository root with
Python 3, then open [localhost:8000](http://localhost:8000). You can also use
the on-screen buttons.

```sh
python3 -m http.server 8000 --directory build/web
```

On the title screen, press **Up** or **Down** to choose, then press **START** or **A**.

- **NORMAL** lets you learn the approach. A rough catch can still count.
- **HARD** requires a straight ship, little sideways drift and a descent speed of **30 or less** at contact.
- **HOW TO FLY** gives you a quick refresher. Press **A** to turn the pages.

## Controls

| Game button | Keyboard | What it does |
| --- | --- | --- |
| **↑ ↓** | <kbd>↑</kbd> <kbd>↓</kbd> | Move the menu cursor. |
| **← →** | <kbd>←</kbd> <kbd>→</kbd> | Fire the side jets. Release to brake sideways. |
| **A** | <kbd>Z</kbd> | Hold to slow your fall. Release to coast. Press to confirm a choice. |
| **B** | <kbd>X</kbd> | Hold to force the arms shut in Hard mode. |
| **START** | <kbd>Enter</kbd> | Launch from the title screen or pause in flight. |

**Need another try?** Press **START**, choose **RETRY** and press **A**.
You'll skip the orbital opening and approach the same tower again.
Starting a new mission from the title screen picks a tower side at random.

## Flight instruments

| Find the tower | Check your aim | Watch your speed |
| :---: | :---: | :---: |
| ![The TOWER arrow points left while the ship steers toward the gate](docs/manual/steer.png) | ![ALIGNED above the cyan gate, descending at 60 with 56 altitude left](docs/manual/approach.png) | ![The landing burn slows the ship to 33 at ALT 22](artifacts/daylight/burn.png) |

- **TOWER** points toward the tower even while it's hidden below the clouds.
- **AIM** shows your position over the arms. Move the marker into the cyan
  gate until **ALIGNED** appears. You can still drift right through it!
- **FUEL** starts at **10%** of a full tank. The four blocks show that entire
  landing reserve. Steering, stopping a drift and firing the main engines all use fuel.
- **ALT** counts down to the arms. The arrow beside your speed turns gold
  above **30** in the last **96** units of altitude. A cyan down arrow means
  you're descending gently.
- **ARMS** shows how far the arms have closed. They follow your projected
  path automatically in both modes. Watch for **CLOSING** as you come in.

## Your first catch

1. **Steer early.** As soon as you take control, follow the tower arrow.
   Let go of the D-pad as the marker enters the gate. Give the side jets
   time to bring you to a stop.
2. **Let her fall.** With the ship lined up, take your thumb off **A**.
   Save the main engines for the last stretch.
3. **Make the burn.** If you're falling at **60**, try holding **A** around
   **ALT 50**. When the down arrow turns cyan, ease off. Tap **A** again if
   you start picking up speed.
4. **Listen for the latch.** Let the arms take the weight. Once the vapor
   clears and the results prompt appears, release **A** and press it again.

> **From the pilot's log** &nbsp; In [this perfect run](artifacts/daylight/landing.gif)
> we started the burn at ALT 51, eased off at 3 and fired once more at 2.
> The ship met the arms at speed 7. We never touched **B**.

**Trouble on Hard?** If you see **EARLY CLOSURE**, leave **B** alone on
your next run. For **LATE CLOSURE**, line up higher so the arms have time
to close. If you see **TOO FAST** even at 30 or less, check your sideways drift.

## Scoring

| Contact | Ship secured | Flight report |
| :---: | :---: | :---: |
| ![The arms close around the ship at speed 7](artifacts/daylight/contact.png) | ![Starship hangs beneath the truss in daylight](artifacts/daylight/secured.png) | ![A 100 percent catch with full points in all three categories](docs/manual/results.png) |

| Category | Maximum | How to earn full marks |
| --- | ---: | --- |
| AIM | 400 | Settle anywhere along the usable arm span. |
| SOFTNESS | 400 | Come in with a cyan down arrow and almost no sideways motion. |
| FUEL | 200 | Save at least one fifth of your starting reserve. One full block is plenty. |
| **TOTAL** | **1,000** | **100%** |

<details>
<summary><b>What happens on a perfect catch?</b></summary>

![Bananas rain down over the secured ship](artifacts/daylight/perfect.png)

**GO BANANAS!** The tower crew packed a little something extra.

</details>

## Pilot's log

**BEST** keeps a separate record for each mode until you switch off.
Pencil in your best catches on the back of the booklet before you do.

To make the booklet, print [both sides of one US Letter sheet](docs/manual/print.pdf)
in portrait at actual size. Flip on the **long edge**. Cut across the middle.
Fold each half down the center, then tuck pages 3–6 inside the cover.

---

**Workshop** &nbsp; [GB Studio project](project.gbsproj) ·
[Build and test](docs/DEVELOPMENT.md) · [Artwork](art-source/README.md) ·
[Current playtest](artifacts/daylight/verification.json) · [History](docs/DEVELOPMENT_HISTORY.md)

Inspired by SpaceX catch footage. Tested in emulation. Physical hardware is untested.
