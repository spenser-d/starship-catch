# Project-local engine plugin

`starship-flight/engine/` adds the `STARSHIP` scene type used for flight and
secured scenes. Its C sources implement propulsion, catch logic, camera updates,
the shoulder catch, HUD, Flight Deck, flight log, replay and celebration.
GB Studio compiles this plugin with the project.

`starship-flight/tests/` contains host adapters and the native/Python parity
check for earlier flight rules. For the current build, run [the pilot](../tools/check_pilot.py)
and [recorder](../tools/check_recorder.py) against the compiled ROM.
See [native gameplay](../tools/GAMEPLAY.md) for contact geometry and the
[development guide](../docs/DEVELOPMENT.md) for build and validation commands.
