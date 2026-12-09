# Presentation integration notes

`presentation.py` exports the seven event-list builders from INTERFACE.md.
It does not mutate native resources or call the plugin. The main assembler
embeds each returned list exactly once so native event IDs remain unique.

The opening lasts 105 + 105 + 30 frames, plus short release gates. Close-shot
exhaust actor origin is (72,108); the ship itself is baked into the composition.
Press A or Start to skip. Held skip/menu input is consumed before flight.
The flight scene must initialize physics after entry and own its release gate.

The HUD is a nonmodal three-row bottom overlay at tile y15. It updates every
eight simulation ticks and reads gameplay's derived fuel, speed, drift, height
and closure variables. Text draw uses native GB Studio's instant draw command;
it waits for rendering but never requests user input.

Gameplay owns session records and the reason1..7 enum. Results consumes those
outputs. The integrator must bake the secured ship and closed arms into the
background and hide their objects before calling results(); this reserves OAM
for12 small bananas. The burst checks score==1000 exactly, staggers emissions,
uses a parabolic trajectory and four rotating frames, and hides every particle
before results navigation. Gameplay remains frozen throughout.

Validated locally: Python syntax/import; all355 generated native events resolve
to installed4.3.2 commands; event IDs are unique. A host-side event interpreter
checked all menu routes, normal/skip intro timing and release, pause/resume,
retry/menu, all seven failure messages, score999 versus1000 gating, and all12
banana actor emissions. These are source-level checks, not ROM playback proof.
Main-agent ROM/emulator verification remains required for layout, visual timing,
palette/scanline limits, rendered variable substitution, and actual sound.
