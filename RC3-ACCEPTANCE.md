# GAME-STUDIO-404 3.0 RC4 — production acceptance

Candidate 3.0.0-rc.4, not published or GOLD. RC3 baffde9 passed 691/691 tests per OS and 15/15 Horror Lab checks per OS; Quality run 49358661113, Godot run 49358661084; installer artifact https://github.com/ivan7800/Game-studio-404/actions/runs/49358661057/artifacts/16794081440. RC4 does not inherit these passes.

RC4 adds explicit editor/game launch from Godot Command Center (and CLI: python studio.py godot launch PROJECT --mode editor --trust-game). Checks Godot 4 and regular project file, starts process without shell, does not certify window readiness. Explicit trust required, not a sandbox.

RC4 export CI preserves starter coverage, adds a separate Horror Lab QA fixture on Windows/Linux/Web. Native packages execute --qa-lab and require the exact 15-check marker; web fixture automatically runs the scenario at startup and stays open for screenshot. This QA-specific web copy is not the normal playable release; regular user exports use original project without auto-test. Both fixture sets have build hashes and runtime reports. No human gameplay, physical GPU/audio/mando acceptance or commercial release.

Pending: mandatory Publisher release guard (requires coherent GUI/Factory integration, no bypass), controller input and art/navigation expansion, security/license review, physical acceptance, digital signature, external adapters. No main merge or public release.
