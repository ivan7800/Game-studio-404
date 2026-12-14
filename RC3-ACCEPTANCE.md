# GAME-STUDIO-404 3.0 RC1 — acceptance status

Candidate, not stable or GOLD. Source version 3.0.0-rc.1. No automatic 3.0 release workflow; existing 2.0 publication remains version gated. PR candidate workflow builds installer, upgrades from published 2.0 RC1, tests installed modules, uninstalls while preserving data, packages exact source ZIP and SHA256SUMS.txt only after success. No main merge or release authorization.

Previous commit e0d7d81: Quality 684/684 per OS (https://github.com/ivan7800/Game-studio-404/actions/runs/49350610882); Godot smoke, export QA and installer succeeded. No inheritance of pass status to new candidate.

Known limitations: Windows and web exported runtime pending; Linux headless starter launch verified previously. No physical Windows 11/Linux Mint/Steam Deck acceptance, signature or independent human review. Framework has reusable state and physics models, not a complete game engine or campaign. No actual commercial game QA. Godot editor and templates separately installed. Release Guard preflight optional and web-only, not enforced in Publisher. SWARM data exchange, Portal snapshot only; Rust/world/external release adapters pending. Existing providers, licensing and vulnerability review pending. CI artifacts are not published release assets. Download only after the candidate workflow succeeds and verify checksums. No certified GOLD.

Next: validate exact commit, run installed candidate acceptance on physical Windows, add native Windows and browser exported runtime smoke, fix failures, approve PR explicitly and only then consider prerelease publication.
