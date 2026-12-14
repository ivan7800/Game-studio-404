# GAME-STUDIO-404 3.0 RC5 — mandatory release acceptance

Candidate 3.0.0-rc.5, not published or GOLD. RC4 commit 50c1f55 passed Quality, Godot smoke, export QA and installer; artifact https://github.com/ivan7800/Game-studio-404/actions/runs/49363645794/artifacts/16794369530. New commit must revalidate.

Publisher now requires explicit acceptance bundle directory, independently held manifest SHA-256 and version. Existing Quality and Playtest checks remain. Prepare and publish re-run RELEASE-GUARD preflight, bind acceptance to exact project, commit, build and report hashes, and refuse legacy schema-1 plans. Before push it revalidates again after remote checks. Factory delegates to Publisher; GUI and both CLI entrypoints ask for mandatory references. Existing plans must be recreated. No force push, no auto approval. Example:
    python studio.py publish-prepare Demo QUALITY_ID PLAYTEST_ID --manual-reviewed --bundle PATH --manifest-sha SHA256 --version 1.0.0-rc.1
    python factory.py prepare Demo CAMPAIGN_ID --note "Reviewed" --bundle PATH --manifest-sha SHA256 --version 1.0.0-rc.1

Acceptance bundle creation still manual via omega_evidence.py capture; requires QA, baseline and candidate scenario reports and evidence. See RELEASE-GUARD-404.md. Use trusted directories and separate reviewer/tester. Integrity and declarations are not signatures or proof of authentic execution. This guard covers the existing web Publisher/Factory flow, not native release, Git CLI, external agents, GitHub branch rules or all third-party publication routes. Existing strict 24h Quality/Playtest requirement applies. No branch protection changed. No certification of GOLD. Tests use synthetic local evidence fixtures only.

Pending: physical gamepad and visual/audio/Windows/Linux/Steam Deck acceptance, dependency/license audit, native release guard, external provider/adapters, human independent review and digital signature. No main merge or publication.
