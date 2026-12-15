# ART DEPARTMENT-404 — RC1 v0.9 (candidate)

Cumulative branch based on unified v0.8 commit e19b6c8ab009f53724d57f907dabc49bbab0612d. Contains all preceding visual labs in history; no merges to main, no changes to previous branches, TEAM-404 or official installer. Do not merge stacked PRs independently and then squash the same work again. After acceptance and coordination with TEAM, compare against updated main and prepare one consolidated PR; no automatic publication.

## Local launch (Windows 11 or Linux Mint, trusted checkout)
Node 22/npm and Python 3.11 required; no admin or API keys. Commands from repo root:

```text
python docs/visual-prompt-engine/visual-engine/release/prepare.py --generate-locks
python docs/visual-prompt-engine/visual-engine/release/launch.py --check
python docs/visual-prompt-engine/visual-engine/release/launch.py --open
```

On Linux use python3 if python is unavailable. Preparation downloads pinned npm packages, creates candidate lockfiles if absent and installs with npm ci --ignore-scripts; audit high. Review and commit actual generated locks before release; once committed omit --generate-locks. The launcher checks versions and bundles, serves only the art module on 127.0.0.1:8765, rejects unexpected Host, hidden paths, Python files and directory listings. No privileged installer, desktop shell, public server or network provider invocation. Stop with Ctrl+C. Browser storage depends on origin; keep the same port and export backups first.

## NIGHT PATROL-404 pilot
Source: actual ART-BIBLE.md blob f3ab977463155b39eb2552c4638dfe64ecf70528 from game repo main; fixture uses its palette and constraints, not actual game data or approved studio identity. Chromium generates a fog PNG, VFX preset and radar SVG, imports real bytes into inventory, checks SHA-256, separation between projects, backup restoration and rejection of stale-revision handoff. No writes to the game repository. CI uploads draft assets and machine-generated report on success. Human art direction and in-game acceptance remain pending.

## RC acceptance checklist
- [ ] Corrected cumulative RC regression observed successful; historical v0.8 run 49603119471 failed because orchestration-test.mjs was absent. Do not waive that suite.
- [ ] RC matrix Windows runner and Ubuntu runner observed successful.
- [ ] Candidate package-lock.json files reviewed, committed and npm ci rerun from exact commit.
- [ ] Installed dependency license inventory and security audit reviewed; verify distribution terms.
- [ ] Pilot artifact and measured report inspected; human visual review and actual game integration approved.
- [ ] Browser storage quotas, full workspace + inventory backups and recovery checked on real machines.
- [ ] Physical Windows 11 / Linux Mint and low-end device performance tested.
- [ ] Native desktop packaging, installer upgrade and rollback verified; launcher alone is not installer.
- [ ] TEAM/SWARM contract validated, real provider pilot explicitly authorized, independent acceptance recorded.
- [ ] Motion Canvas TSX compiled and rendered if advertised; no video export implemented.
- [ ] Zero known critical/high defects; no unresolved mandatory tests.
- [ ] Consolidated PR reviewed against current main and authorized release.

Statuses: implemented != verified; queued != passed. This is RC preparation, not accepted RC or GOLD. CI is configured to generate actual lockfile and pilot artifacts; no results claimed before execution. No external provider cost or publication.

## RC1 reconciliation record

Historical v0.8 integrated run 49603119471 failed after 153 successful base assertions with MODULE_NOT_FOUND for orchestration-test.mjs. The visual branch had forked before Art Department v0.7 commit bc557d2. Restored five orchestration files and the upstream QA/browser changes; reconciled three overlapping navigation pages without removing Visual Engine links. Unified dashboard now includes coordination (11 links). The old PR #17 run remains failed; corrected RC must rerun the complete suite. No original branches changed.

Local launcher verification: exact launch.py Git blob 06be4a9c5416d187169f6f22f88afec16c2cfc9a copied from GitHub and checked by git hash-object; Python 3.13.5, 15/15 assertions passed using synthetic filesystem/package fixtures and real loopback HTTP. Missing files/version/bundle, exit code 2, valid page, module MIME, headers, wrong Host, Python source, hidden file, traversal, symlink containment and directory listing. This is not a real package install or browser regression. npm registry lookup failed locally with EAI_AGAIN; CI lockfiles/pilot artifacts still pending at verification. No GOLD.
