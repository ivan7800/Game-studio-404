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

## HANDOFF-404 — fase 2A

Añade `team404_handoff.py` y `examples/team404-handoff.json`. Borradores locales direccionados por SHA-256; confirma su texto antes de crear una tarea. No hay segunda cola: usa `agents.create(... expected_commit=...)` y deja el estado `pending`. La misma referencia recupera una tarea existente en lugar de duplicarla. Se usa el lock del planificador existente; no operar la cola antigua simultáneamente.

    python team404_handoff.py prepare PROYECTO director "Revisar guardado" --confirm-local
    python team404_handoff.py show PROYECTO SHA_HANDOFF
    python team404_handoff.py stage PROYECTO SHA_HANDOFF --confirm-task

Revisa y aprueba por separado la tarea en Agent Engine. Después de finalizar y revisar la tarea, prepara el siguiente borrador:

    python team404_handoff.py prepare PROYECTO architect "Diseñar solución" --previous SHA_HANDOFF --task ID_TAREA --note examples/team404-handoff.json --confirm-local

Adapta la nota a resultados reales. Cuatro campos: realizado, recursos (referencias textuales no abiertas ni verificadas), pendientes y primera comprobación. El estado completed de la cola es una declaración, no prueba de ejecución o independencia. Los datos se encapsulan en JSON no confiable, sin ejecutar archivos ni transferir datos automáticamente. El orden inicial es Director → Arquitecto → Desarrollador, con mismo commit limpio. QA puede preparar borrador tras la entrega del Developer, pero no se crea tarea QA/Release desde este adaptador hasta implementar la vinculación a una candidata integrada y medida; no se presupone que los clones contienen los cambios. Si cambian HEAD, biblioteca o lecciones, bloquea staging y requiere revisar nuevo contexto. Sin migración automática, reintentos de implementación, registro de ejecuciones ni recuperación de bloqueo abrupto todavía. No publica ni aprueba tareas. Las once nuevas pruebas usan repositorios locales desechables; no equivalen a ejecución de agentes de IA reales. CI pendiente.
