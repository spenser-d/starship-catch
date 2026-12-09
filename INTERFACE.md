# Starship Catch integration contract

Main agent owns project selection, builds, shared registry, flight scene and assembly.
Agents own only their assigned files. Never select another project or build/run a shared emulator.

Native resource generation uses Python modules in tools/, importing common.py.
Main invokes generators and registers output. Use installed GB Studio 4.3.2 event schemas;
inspect actual event files before relying on helper argument shapes (correct helpers if needed via message).

IDs and numeric variable IDs are in tools/common.py. mode 0 Normal / 1 Hard.
phase: 0 menu, 1 intro, 2 flight, 3 secured, 4 failed, 5 results, 6 paused.
outcome: 0 active, 1 secured, 2 failed. reason enum supplied by gameplay agent.
Position x/y fixed point (1/16 pixel), px/py integer pixels. Actor ship anchor
must correspond to source sprite TOP LEFT (metasprite offsets adjusted by main).
World 160x384. Original 160x144 coast occupies y=240..383.
Ship start source origin (112,40), target source origin (72,272).
Catch lug source y13 => support world y285. arms source origin (43,272).
Ship pivot (8,24), exhaust source origin ship+(0,46).
Camera centered x80; y clamp(ship origin y+48,72,312).
Arms progress 0..24; full closure ~24 frames. Normal auto closes based on approach.
Flight physics / fuel freeze outside phase2. Main calls gameplay.tick() once per frame.
Gameplay owns attempt state, catch/scoring outputs; presentation reads them.
All three score components are integers: align0..400, soft0..400, fuel0..200.
1000/100% is attainable with efficient real thrust usage; never round 999 to100%.

ART AGENT: tools/build_art.py plus art-source/** and PNGs under assets/backgrounds,
assets/sprites. Output flight.png (160x384 with rear OPEN arms baked at43,272),
title.png, intro_ship.png, intro_tower.png (all160x144), ship.png (five16x48 frames),
exhaust.png (four16x32), arms.png (four48x24 closure stages), bananas.png
(four8x8 rotation frames). Keyed green transparency for native sprite import.
Do not author .gbsres metadata; main handles it. Ship original geometry remains.
Provide arm rear variants/patch sheet so main can animate background later.

GAMEPLAY AGENT: tools/gameplay.py exports init_attempt(), tick(), render() returning
native event lists. Also simulation/check script and tuning notes in tools/.
init resets attempt variables but preserves mode and session best. tick does not wait.
render updates ship/exhaust positions/frames, arms frame, camera; no HUD text.
Main owns player hiding, control loop, wait1, pause. Frame pose0left2..4right2.
Runtime refinement: STARSHIP project-local engine scene performs flight physics
and rendering once per hardware frame; Python tick/render remain the reference.
Initialization scripts unlock before the control loop. HUD runs in its own
thread. Secured scene uses STARSHIP too; phase7 runs native banana particles for
120frames then returns tophase3. Its actors1..12 are bananas0..11; flightactors
1rear_tip,2ship,3exhaust,4frontarms. Camera globals in native C are subpixelcenter.

PRESENTATION AGENT: tools/presentation.py exports title_script(), intro_ship_script(),
intro_tower_script(), hud_init(), hud_update(), results(), pause(). Native event lists.
Start/A launches title to intro_orbit, then directly to flight. The opening is
unskippable. Legacy intro_ship/intro_tower resources are unused by the opening.
Flight uses phase8 for moving entry, then hands off in place to phase2.
entry_pending gates first-mission entry; retries initialize immediate flight.
results handles secured settle, perfect banana effect, session best display,
retry directly to flight or menu to title. Script transitions use IDS.
Banana actors IDs uid('banana-0')..uid('banana-11'), same8x8 sprite, scene coords pixels.
Use shared timer/temp values only outside flight; HUD cannot clobber physics temps.
Retry transition reloads flight scene. No gameplay mutation besides phase/mode/intro flags.
Main integrates actor resources. Ensure results menu works for failure and success.
