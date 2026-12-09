# Project-local engine plugin

`starship-flight/engine/` adds the `STARSHIP` scene type used for flight and
secured scenes. Its C sources implement propulsion, catch logic, camera updates,
HUD rendering, the pinned tower indicator, and banana particles.

`starship-flight/tests/` contains host adapters and the native/Python parity
check. See the [development guide](../docs/DEVELOPMENT.md) for build and validation
commands. The engine plugin is included when GB Studio compiles this project.
