# GAME-STUDIO-404 3.0 RC2 — acceptance

Candidate 3.0.0-rc.2, not published, stable or GOLD. Previous RC1 a74f963 passed 687/687 Python tests per OS and installer upgrade/uninstall, Godot smoke and export QA. Candidate artifact: https://github.com/ivan7800/Game-studio-404/actions/runs/49354044705/artifacts/16792580211. These results belong to RC1 only.

RC2 adds exported runtime checks: Windows runner launches the actual Game.exe headless and checks exit, engine log and movement marker; Chromium serves the exact exported WebAssembly package over loopback HTTP, blocks external requests, checks marker, visible canvas, errors, and records screenshot. The export fixture performs the same movement check automatically on web startup. Linux export startup remains in the previous job. Runtime checks are separate from archive integrity. No full gameplay, physical GPU, controller or human artistic acceptance. Candidate workflow still upgrades from published 2.0 RC1, because 3.0 RC1 is not publicly released. No automatic 3.0 release.

Still pending: mandatory Publisher release guard, actual game integration, editor launch, external providers/adapters, independent human acceptance, physical Windows/Linux/Steam Deck, vulnerability/license audit and digital signature. No GOLD. Do not treat pending CI as success.
