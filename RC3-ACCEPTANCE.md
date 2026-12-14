# GAME-STUDIO-404 3.0 RC7 — final consolidation and security remediation

Candidate 3.0.0-rc.7; not released, not GOLD. Do not recommend RC6 or earlier for processing untrusted images. RC6 aeada70: Quality 699/699 on Windows and Ubuntu (49373760882); Godot physics 25/25 per template and lab 15/15 per OS (49373760987); installer candidate succeeded (49373762607); PR export suite passed (49373760894), separate push export failed with curl exit 56 (49373750684). Do not erase failed runs.

RC6 advisory audit failed (49373760885). Downloaded reports: Ubuntu artifact 16801096507 (42 Pillow 12.3.0 advisories, 3 Setuptools 79.0.1); Windows artifact 16799649011 (42 Pillow, 9 Setuptools 65.5.0). Counts are reported findings, not necessarily distinct vulnerabilities or proven application exploitability. Updated Pillow to 13.0.0 and Setuptools to 84.2.1 (later than advisory fix 84.1.0; available non-yanked version), pinned pip 26.3 (previous audit had no reported advisory for it), retained Playwright 1.57.0. The installed venv receives these pins via requirements.txt. Verify compatibility by CI; no claim of remediation until rerun. Sources https://pypi.org/project/pillow/13.0.0/ and https://pypi.org/project/setuptools/84.2.1/.

New audit uses actual isolated venv matching install procedure on Windows/Ubuntu with Python 3.11 and 3.12, plus separate audit-tool venv. No ignored advisories; reconcile every installed package/version with report, reject skipped/incomplete/duplicate entries. Licenses metadata only; review licenses, bundled browser/engine, native tools, OS and assets separately. Older ACCEPTANCE-RESULT.json and QA-RESULTS.txt are historical, not evidence for RC7.

## Release decision checklist (all must be reviewed on the exact candidate SHA)
- [ ] Quality: Windows and Ubuntu suites, no failures or skipped mandatory checks.
- [ ] Godot: native components/physics/lab checks and starter/lab exported runtime on Windows, Linux, Chromium.
- [ ] Dependency audit: all four matrix jobs complete with no known advisories reported and no missing packages. Resolve failures; do not suppress.
- [ ] Installer: 3.0 RC7 artifact, upgrade from public 2.0 RC1, uninstall, data retention and SHA256SUMS validation.
- [ ] Human Windows 11 installation, actual GUI, Godot editor and game launch, complete lab with keyboard/mouse and a real controller.
- [ ] Human Linux Mint and Steam Deck playthrough, controls, readability, sound, measured performance and stability, document actual configuration.
- [ ] Independent human tester and acceptor review, licenses, external provider/adapters scope, security and signature status.
- [ ] Explicit owner decision to merge/publish prerelease; do not imply stable/GOLD or automatically push. Existing web Publisher/Factory guard does not cover native releases, external Git, agents or branch rules.

No merge or release authorization. No automatic 3.0 publication. A passed dependency scan is not a full security certification. Document all residual risks before distribution.
