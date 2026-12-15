# TEAM-404 — Phase 1 / five-role library

Status: IMPLEMENTED; CI pending. No new queue, autonomous execution, provider invocation, publishing, task approval or scheduling. Alpha 2 remains public and unchanged. The five roles map onto existing Agent Engine IDs, while Multi-Agent Intelligence's eleven-role workflow remains intact. No changes to studio.py, gui.py, installer or release workflow.

## First use

From the checkout of this branch, with the studio's existing Python environment and a registered clean local Git project whose origin matches the catalog:

```powershell
python team404.py library
python team404.py init PROYECTO --provider manual --confirm-local
python team404.py status PROYECTO
python team404.py prompt PROYECTO director "Revisar el sistema de guardado" --confirm-local
```

`library` outputs all five copy-ready prompts. The generated JSON from `prompt` contains the role prompt, project/commit, its SHA-256 and the compatible queue role. It creates no agent task. `--provider codex` or `--provider swarm` records a preference only, never installs, connects or starts a provider. The sole active mode is manual draft preparation. No passwords, keys, or credentials in inputs.

Private local storage: GAME_STUDIO_HOME/team404/PROYECTO/{team.md,team.json,lessons.md}. Project configuration is exclusive, bound to exact base commit and library version; no overwrite. team.md contains every role prompt, checked against the versioned library and SHA-256. lessons.md is bounded and read as untrusted JSON data, not authority. If HEAD changes, new draft preparation blocks; no automatic migration yet. Initializations interrupted before completion require human inspection; no automatic deletion. Use trusted folders without concurrent writers; POSIX 0700 is not a Windows ACL or encryption guarantee.

Each prompt includes TRABAJO, NUNCA HACER, ENTRADA, SALIDA, CRITERIOS DE FINALIZACIÓN and DETENTE Y PREGÚNTAME; OMEGA v2.2 and earlier protections are preserved. The Director is the proposed sole interlocutor in the eventual workflow; this CLI lets a human inspect any draft, not an enforced conversation router.

## Next stages

3.3: link draft review to the existing Agent Engine queue with explicit consent and validated handoffs, attempt/run logs and lessons. Avoid sending untrusted memory to executors without review. QA must be bound to the integrated candidate, not merely common original baseline. 3.4: verify real Codex/SWARM adapters on disposable fixtures. 3.5: measure actual human time and supervised pilot. No estimate of saved hours yet, no claim of separate independent agents. Human approval remains mandatory for consequential operations.
