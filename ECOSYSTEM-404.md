# 404 ECOSYSTEM INTEGRATION — initial local adapter

GAME-STUDIO-404 remains the central studio. Other repos remain independent. Two actions in Projects: Inventario ecosistema 404 and Exportar inventario 404. CLI:

    python studio.py ecosystem inventory
    python studio.py ecosystem snapshot ./ecosystem-404.json
    python studio.py ecosystem review AFTERLIGHT-404 "Review gameplay" ./request.json

Inventory uses the local catalog, checks project folders, root engine markers, clean/dirty Git status, origin identity and commit. No remote calls, project code execution, clone, push, deployment or installation. A marker is not a compatibility test. Only use trusted local Git checkouts; Git status may consult local configuration. No credentials or file contents in exported snapshot; still review metadata before sharing. Snapshot is a new data-only JSON, not a Portal import contract. Existing SWARM bridge is reused; import/execution and approval remain manual.

Repository observations on 2026-12-14: Game-studio-404, SWARM-404-ENGINE, Portal-Apps-404 and AFTERLIGHT-404 found under ivan7800. SWARM includes examples/swarm-bridge-handoff.json. Portal contains index.html/package.json. AFTERLIGHT contains index.html/package.json. RUST-ENGINE-404, RELEASE-GUARD-404, WORLD-ENGINE-404 returned 404 under exact names; no assertion of nonexistence. These observations are not runtime checks; inventory always reports remote_status NOT_CHECKED. External adapters are pending. Do not copy code or create substitute repos implicitly.

Previous candidate 2086d4e: 675/675 per OS, Quality including Linux GUI smoke, export QA and installer succeeded. New tests require CI. No main merge or release.
