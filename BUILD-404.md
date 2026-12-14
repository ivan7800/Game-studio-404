# BUILD-404 — export adapter v0.5.0

Godot 4.6 stable, x86-64 Windows/Linux and web without threads. Versioned initial profile, not a claim of latest engine. Install official matching export templates from Godot editor. The standard template locations are checked; portable installations/custom templates not supported by this initial adapter.

    python studio.py build404 configure ./Demo
    python godot_build.py templates ./Demo --exe PATH_TO_GODOT --trust-game
    python godot_build.py export ./Demo ./DemoWindows windows --exe PATH_TO_GODOT --trust-game
    python godot_build.py export ./Demo ./DemoLinux linux --trust-game
    python godot_build.py export ./Demo ./DemoWeb web --trust-game
    python godot_build.py verify ./DemoWindows

Configure creates three presets only when no preset file exists. Existing presets never overwritten; manually add compatible 404 presets if needed. Destination must be new and outside source. Windows EXE and Linux executable require accompanying PCK and other exported files; distribute entire directory. Web requires serving via HTTP(S), not file://. Web threads disabled, not PWA. No signing or deployment.

Execution requires explicit consent: trusted engine, templates and project only, preferably disposable environment. Import creates Godot cache/UID metadata; source snapshot taken afterwards, excludes .git and .godot. Output manifest hashes and magic bytes checked. Failed output retained for diagnostics; never considered published. EXPORTED only attests successful process plus expected files and stable snapshot, not functional acceptance. SELF_CONSISTENT verifies local report and inventory, not external authenticity. Do not share source/output logs with secrets. No concurrent writers.

CI: pinned official engine + TPZ checked by published SHA-256, three release exports from Linux, Linux executable startup via headless smoke marker; Windows executable and web runtime not launched in this initial workflow. Artifacts available via Actions, not GitHub releases. Tests are on starter projects, not finished games. No version bump to installer. Existing release guards remain unchanged.

References: https://docs.godotengine.org/en/4.6/tutorials/export/exporting_projects.html and https://github.com/godotengine/godot-builds/releases/tag/4.6.1-stable.
