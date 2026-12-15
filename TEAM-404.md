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

## HANDOFF-404 — fase 2B: candidata integrada y revisión QA/Release

La fase 1 (08e3aae) superó 815/815 en cada sistema; Quality 49516550505, nueve workflows verdes. Nueva herramienta independiente `team404_candidate.py` para web versionada con index.html en la raíz. Tras revisar y completar Developer en Agent Engine, el propietario integra sus cambios manualmente en un commit descendiente distinto del original, con checkout limpio y origen coincidente. No migra la configuración base ni fusiona automáticamente. Comprueba la cadena previa, mide el inventario real web, guarda una referencia SHA-256 de candidata y genera borrador QA con commit/build medidos.

    python team404_candidate.py prepare PROYECTO SHA_HANDOFF_DEVELOPER ID_TAREA_DEVELOPER NOTA.json --confirm-local
    python team404_candidate.py review PROYECTO SHA_CANDIDATA PAQUETE_ACEPTACION SHA_MANIFIESTO 0.1.0-alpha.1 --confirm-local

QA ejecuta y recoge pruebas fuera de este adaptador; utiliza EVIDENCE-404 y RELEASE-GUARD existentes. Review vuelve a medir y reconstruir la candidata, ejecuta guard.evaluate, exige regresión con base del equipo e inventario candidato exacto, y bloquea Release si el gate devuelve BLOCKED. Si pasa, devuelve borrador Release, no permiso de publicación. El hash del paquete debe provenir de una referencia independiente; la integridad no autentica la ejecución. El build base se toma del informe, no se mide de nuevo. No es preflight de Publisher; conserva esa puerta sin cambios. No acepta builds nativos ni carpetas generadas ignoradas; la cola anterior no puede garantizar ejecución contra los mismos bytes fuera del checkout, por eso QA/Release siguen en revisión manual sin staging ni invocación. Cambios del contexto/lecciones exigen nueva revisión. Nueve pruebas nuevas con Git real y paquetes sintéticos, CI pendiente. No prueba independencia ni ejecución de IA, no publica. Próximo: persistencia de resultados/decisiones, reintentos, actualización revisada de contexto, integración de ejecutores.

## MEMORY-404 + LESSONS-404 — fase 3A

Fase 2B (79306d4) Quality 49517901318: 835/835 por sistema, sin fallos, errores ni omisiones. Se incorpora `team404_memory.py`. Historial local por proyecto con registros SHA-256: estado de tareas revisadas, informes de ejecución existentes (referencia y huella), revisión QA mediante el adaptador de candidata, decisiones y propuestas de lecciones. No copia los logs completos, el workspace ni credenciales. Un informe local no autentica ejecución ni independencia; un registro manual no cuenta como ejecución. Las decisiones no cambian la cola ni autorizan publicaciones. Se puede consultar historial tras cambiar HEAD.

    python team404_memory.py record-task PROYECTO SHA_HANDOFF "Resumen real" --confirm-local
    python team404_memory.py record-task PROYECTO SHA_HANDOFF "Resumen real" --run-id ID --report-sha SHA_INFORME --confirm-local
    python team404_memory.py record-qa PROYECTO SHA_CANDIDATA PAQUETE SHA_MANIFIESTO 0.1.0-alpha.1 --confirm-local
    python team404_memory.py history PROYECTO
    python team404_memory.py decision PROYECTO SHA_RESULTADO REQUEST_CORRECTION "Motivo" --confirm-local
    python team404_memory.py propose-lesson PROYECTO SHA_DECISION "Leccion concreta" --confirm-local
    python team404_memory.py apply-lesson PROYECTO SHA_PROPUESTA SHA_ANTES --confirm-local

La aplicación exige la huella previa de lessons.md, archiva los bytes anteriores y reemplaza el contexto local de forma atómica; las nuevas lecciones se leen como datos, no como instrucciones. Cambiar lessons.md invalida los borradores/candidatas anteriores y exige revisión. No sobrescribe registros, no elimina historia y no activa proveedores ni horarios. El historial es un conjunto de snapshots acotados, no un registro firmado/inmutable: no detecta necesariamente eliminación de eventos sin referencias ni autentica autores. Si se interrumpe entre actualizar el contexto y registrar el evento, requiere revisión manual. No se implementa todavía migración de base ni reintento automático de tareas. Las once nuevas pruebas incluyen Git real, informes sintéticos explícitos y una prueba de integración simulada del adaptador QA; no son ejecuciones de agentes. CI pendiente.

## Fase 4A — proveedores supervisados

Nuevo `team404_providers.py`. Codex reutiliza `agent_runner.run` únicamente para Developer con tarea existente aprobada, commit limpio y prompt vigente. El plan muestra el prompt completo, ruta de ejecutable, timeout y SHA-256; confirma esa referencia y la configuración local antes de ejecutar. No aprueba tareas ni instala/conecta modelos. El ejecutor heredado usa clone sin remoto y workspace-write, pero una configuración MCP externa puede tener otros permisos: revísala, junto a costes y credenciales, antes de autorizar. La ruta no certifica el binario ni limita consumo monetario. El resultado queda en review, con ID y SHA del informe para importación explícita en MEMORY-404. No realiza merge/push. Director, Arquitecto, QA y Release siguen en flujo manual; no afirmar ejecución autónoma.

    python team404_providers.py codex-plan PROYECTO SHA_HANDOFF --timeout 600
    python team404_providers.py codex-run PROYECTO SHA_HANDOFF SHA_PLAN --timeout 600 --confirm-run --trust-local-config

SWARM utiliza el contrato real `404-ecosystem-v1`, contrastado con `ivan7800/SWARM-404-ENGINE` commit `0635a37daa75a6c667abd0f5fbcce830d98027d4`, archivo ecosystem-bridge.mjs. Exportación local de repositorio, commit y objetivo explícito, sin copiar memoria o archivos fuente. El propietario importa el JSON manualmente en SWARM y devuelve su paquete de auditoría. La recepción requiere referencia SHA-256 de los bytes y comprueba candidata medida, solicitud y respuesta; conserva cobertura y hallazgos como datos no verificados, en registro SWARM_REVIEW. No duplica tareas QA ni concede aceptación. El formato heredado no firma ni vincula por nonce la solicitud/respuesta.

    python team404_providers.py swarm-request PROYECTO SHA_CANDIDATA "Revisar seguridad web" --confirm-local
    python team404_providers.py swarm-receive PROYECTO SHA_SOLICITUD RESPUESTA.json SHA_RESPUESTA --confirm-local

Nueve pruebas nuevas con repositorios desechables, ejecución Codex simulada por mock de runner y paquete SWARM sintético. No se ha invocado proveedor real ni conectado cuentas. CI pendiente. Próximo: validar integración, comprobar roundtrip real SWARM y ejecutor local autorizado, interfaz y piloto. Alpha 2 permanece sin cambios.

## Fase 5A — Command Center 3.2 Alpha 1

Fase 4A (0f3f96d), Quality 49519981532: 855/855 por sistema, nueve workflows verdes. Nueva candidata 3.2.0-alpha.1, sin publicación. Agent Engine → TEAM-404 Command Center. Selecciona un proyecto registrado y limpio. Configura el equipo desde área Equipo; vuelve a abrir el centro para cada operación. Cinco áreas y 21 operaciones: Equipo, Tareas, Candidata/QA, Proveedores y Memoria. Los resultados se muestran en el panel principal y se pueden copiar. Las referencias SHA/ID y notas JSON todavía se aportan manualmente. Utiliza examples/team404-handoff.json como plantilla; no se generan evidencias automáticamente. La creación de tareas queda pendiente de aprobación en la cola original. Codex exige confirmación adicional de configuración/MCP y posibles costes. No se conectan cuentas, no se realizan fusiones ni publicaciones. La GUI usa el worker y el tema existente; no crea nuevo motor ni ventana web. Academy curso 5 actualizado para la candidata. El instalador incluye toda la biblioteca, adaptadores, pruebas y manual. Cinco pruebas unitarias y smoke Tk real aislado añadidos. CI e instalador de 3.2 pendientes; piloto de proveedor real y aceptación física pendientes. La web y release pública 3.1 Alpha 2 no se modifican.

## 3.2 Alpha 2 — UX 1

Alpha 1 (657ed587) permanece congelada en PR #8: 860/860 por sistema, nueve workflows verdes, piloto 49528375601 con alcance superado (ejecutable determinista, no IA real; SWARM real sobre un JS de fixture, Chromium antes/después, Release correctamente bloqueado). Alpha 2 se desarrolla en rama separada. Selector local de transferencias, candidatas guardadas y resultados/decisiones/lecciones; búsqueda por texto y selección explícita. Filtra por rol y estado donde procede, completa ID de tarea y referencia anterior de lección, no crea ni aprueba tareas al seleccionar. Las candidatas listadas son registros históricos, no verificadas en vivo; los adaptadores vuelven a validar al ejecutar. Máximo 200 referencias por selector, fallback manual. Editor de nota integrado con cuatro campos y recursos opcionales; conserva importación JSON. SHA de manifiesto, respuesta externa y plan Codex siguen siendo referencias manuales deliberadas; no se obtienen del propio paquete como prueba independiente. No añade proveedores ni publicación. Cinco pruebas unitarias nuevas y smoke Tk ampliado; CI pendiente. Tablero Kanban, historial visual ampliado, configuración guiada de proveedores y aceptación real siguen pendientes.

## 3.2 Alpha 2 — UX 2 / KANBAN-404

La CI anterior 49531046796 detectó una regresión en test_note_bounds: read_note llamaba lstrip sobre Path. Corregido conservando Path y texto JSON. Nuevo tablero KANBAN-404 en Command Center: cinco columnas Borradores, Pendientes, Trabajo, Revisión, Cerradas; distingue aprobada/en curso y completada/cancelada. Filtra por agente y objetivo, actualiza desde la cola real y abre las operaciones existentes con referencias rellenadas. Solo navegación; no cambia estados ni arrastra tarjetas para aprobar, ejecutar o publicar. QA y Release siguen como borradores manuales, y las revisiones de candidatas guardadas no se confunden con tareas ejecutadas. El cambio de cualquier campo desmarca las autorizaciones. Cinco tests nuevos y smoke Tk de navegación desde tarjeta real; CI pendiente. Alpha 1 y main intactos. Próximo: historial visual de resultados/errores y configuración de proveedores.

## 3.2 Alpha 2 — UX 3 / ACTIVITY-404

UX 2 (42b9397), Quality 49531954959: 870/870 por sistema, sin fallos, errores ni omisiones, nueve workflows verdes; smoke Tk del selector/Kanban superado. ACTIVITY-404 añade visor de MEMORY-404 desde Command Center: cronología de tareas, revisiones QA, auditorías SWARM, decisiones y lecciones, búsqueda, filtro de atención, detalle de referencias SHA y navegación a formularios de decisión/lección con autorización desmarcada. Cuenta eventos y referencias de ejecución locales únicas (dedup por ID; referencias contradictorias identificadas y excluidas del recuento de errores). Una revisión manual no es ejecución; los eventos de atención no son bugs abiertos únicos ni resultados autenticados. Las lecciones con aplicación histórica registrada no ofrecen repetirla desde el visor; no certifica que el contexto actual contenga la lección. No abre logs externos, no ejecuta proveedores, no modifica cola ni memoria al navegar. Las referencias a evidencias históricas no se revalidan como evidencia actual; solo integridad del evento. Seis nuevas pruebas unitarias y ampliación smoke Tk, CI pendiente. Próximo: productividad basada en mediciones comparables, asistente de proveedores y aceptación integral. Alpha 1 y main intactos.

## 3.2 Alpha 2 — UX 4 / PRODUCTIVITY-404

UX 3 (d10d566), Quality 49533696038: 876/876 por sistema, nueve workflows verdes, navegación Tk Activity superada. PRODUCTIVITY-404 registra comparaciones locales por pares desde Command Center. Selecciona dos tareas distintas del mismo proyecto, rol y base, con snapshot completed y decisión ACCEPT_DRAFT: manual sin informe de ejecutor, asistida con referencia local REVIEW_REQUIRED y exit 0. La ausencia de informe no demuestra trabajo sin IA; la presencia de informe no autentica IA. El operador registra minutos medidos (preparación, ejecución humana, revisión y pruebas, incluyendo correcciones), subconjunto de correcciones y tiempo de herramienta separado, y justifica comparabilidad y método. No hay cronómetro automático ni verificación de tiempos o calidad equivalente. Las referencias históricas y registros SHA-256 se revalidan; no reutiliza tareas para inflar totales; duplicado exacto idempotente. Diferencia manual menos asistido conserva valores negativos, sin extrapolación; sin pares muestra NOT_MEASURED. No se contabiliza el piloto determinista como ahorro real. Los registros quedan en GAME_STUDIO_HOME/team404/PROYECTO/productivity/; límite 200 pares, sin telemetría ni cambios de cola. Seis nuevas pruebas con fixtures explícitos y smoke Tk de estado vacío y consentimiento; CI pendiente. Próximo: asistente de proveedores y aceptación integral. Alpha 1 y main intactos.

## 3.2 Alpha 2 — UX 5 / PROVIDER CENTER-404

Command Center → Proveedores → PROVIDER CENTER-404 · Diagnóstico. Comprueba presencia local de Git, Node, npm, ejecutable Codex directo y contexto Git del proyecto mediante los adaptadores existentes. Incluye instrucciones de configuración manual y contrato SWARM. No ejecuta Codex, no consulta credenciales, no establece conexión remota ni modifica configuración. Versión y autenticación no comprobadas; piloto real pendiente. Dos pruebas unitarias añadidas; ejecución CI y aceptación integral pendientes. No publicación.

## UX 5B — comprobación local de versión

UX 5A (6e1dedb): cuatro workflows push consultados superados, Quality 49541358842. Nueva operación de versión Codex con doble consentimiento, comando fijo --version sin shell, timeout de cinco segundos, salida filtrada y estados explícitos. No autentica el binario ni comprueba sesión, red o costes. Solo ejecutar instalaciones de confianza. Tres pruebas mock nuevas; no constituyen ejecución real de Codex. CI de esta revisión pendiente. Aceptación integral, piloto real y publicación pendientes.
