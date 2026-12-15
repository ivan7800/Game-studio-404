# Production Readiness Center — Fase 2A (núcleo inicial)

Este es un adaptador de presentación y exportación para los contratos existentes de GAME-STUDIO-404. No es una segunda puerta de lanzamiento, ni una implementación completa de OMEGA v2.2.

## Uso desde el código fuente

    python production_readiness.py inspect AFTERLIGHT-404 --trust-checkout
    python production_readiness.py inspect AFTERLIGHT-404 --trust-checkout --output ./estado.html

Solo proyectos registrados en el catálogo; exige checkout de confianza. Detecta estado Git local, coincidencia de origen y marcadores en raíz con ecosystem404. No accede a GitHub, no ejecuta código de juego ni comprueba rendimiento. Una carpeta ausente, sucia o con origen incorrecto bloquea la evaluación. La herramienta conserva los doce protocolos como pendientes: no atribuye resultados no ejecutados.

Para revisar un candidato web con sus informes originales existentes:

    python production_readiness.py review-web PROYECTO CARPETA VERSION BUNDLE HASH_MANIFIESTO QUALITY_ID PLAYTEST_ID --trust-checkout --output ./revision.json

Reutiliza omega_release_guard.preflight; este verifica los informes de Publisher, el commit y build reales, la frescura, el paquete de aceptación y la comparación de regresión. El panel no vuelve a implementar esas reglas. Un bloqueo se propaga. Un READY_FOR_HUMAN_REVIEW de v2.1 no cambia el estado global a listo para publicar, porque los controles v2.2 y la aceptación humana están pendientes. No autentica procedencia ni independencia. No crea planes de push ni realiza push.

Salida 0 significa únicamente informe generado; consulta status. Salida 2 indica entrada inválida o revisión no disponible. Exportación exclusiva JSON, Markdown o HTML estático escapado en ruta nueva, fuera de repositorios administrados. Revisa metadatos antes de compartir. No usar checkout/evidencia no confiables ni con escritores concurrentes.

## Integración pendiente

La rama de Experience 3.1 superó CI en 06be83216fb1303f672b5ef4780b812466b12cbf, Quality 49486164736 (721/721 por sistema), installer 49486164799, Godot 49486164801, export 49486164723 y security 49486164735. Sigue en PR #5 sin merge. Este commit no altera gui.py, studio.py, los workflows, el contrato de aceptación ni el instalador. Tras aprobación y consolidación de ramas, añadir acción a Quality Gate, CLI principal, empaquetado y tutorial Academy. Revisar PR #2 antes de cualquier nuevo contrato de fases; PR #3 para adaptadores nativos. No duplicar puntuaciones ni puertas de publicación.

Las pruebas nuevas incluyen Git local desechable y fixtures de la respuesta del preflight, no ejecución de juegos de terceros. La validación de RELEASE-GUARD real sigue siendo responsabilidad de sus pruebas existentes. Pendientes: evaluación específica por protocolo, registro de evidencias humanas, rendimiento, dispositivos, licencias, resiliencia, GUI, piloto NIGHT-PATROL-404 y aceptación. No GOLD.

## Fase 2B — Revisión de evidencias e incidencias

Se añade una vista conservadora de declaraciones por protocolo, sobre el almacén EVIDENCE-404 ya existente. Preparar `production-review.json` usando `examples/production-review.json` (identidad ficticia; sustituir todos los datos por los reales). Copiar al mismo directorio los informes o capturas originales revisados, sin secretos. Usar `omega_evidence.py capture` con tipo `manual` o `acceptance`, la identidad del candidato y nombres explícitos. Guardar la huella del manifiesto fuera del paquete. Después:

    python production_readiness.py review-evidence PROYECTO VERSION HASH_BUILD PAQUETE HASH_MANIFIESTO --trust-checkout --output ./evidencias.html

El comando exige un checkout registrado y limpio, identidad de proyecto/commit/build/versión coincidente en las declaraciones y referencia independiente del manifiesto. El hash del build es suministrado, no medido. REFERENCE_MATCH confirma integridad de archivos, no autenticidad. Cada protocolo puede adjuntar hasta ocho referencias a archivos incluidos; nunca al propio documento de revisión. Registra origen humano/automatizado/simulado, entorno físico/virtual/emulado/desconocido, revisor, fecha con zona, alcance, dispositivo, sistema, herramienta, comando, duración y razón. Una simulación no puede declararse física. Las incidencias resueltas requieren evidencia; ninguna declaración prueba por sí sola su resolución. Un fallo o bloqueo declarado y las incidencias críticas/graves abiertas bloquean el resumen; VERIFICADO y NO APLICABLE siguen pendientes de revisión efectiva, y nunca conceden publicación. No reemplaza preflight web ni acredita aceptación independiente. Exporta JSON, Markdown y HTML escapado. No se modifican las rutas de publicación ni los contratos de v2.1.

CI anterior (5bae673): 717/717 por sistema, Quality 49488627579, exportación 49488627685, seguridad 49488627613, Godot 49488627558 e instalador 49488627636 superados; el instalador existente no incorpora todavía este módulo. Nuevas pruebas de la capa de evidencia usan paquetes EVIDENCE-404 reales con datos sintéticos, no un juego comercial. Pendiente CI del nuevo commit, integración UI y pruebas por protocolo.

## Fase 3A — PERFORMANCE, DEVICE y repetibilidad inicial

CI del commit c831acb: Quality 49490545052, 730/730 por sistema, cero fallos/errores/omisiones. Godot 49490545057, export 49490545048, dependencias 49490544946 e instalador 49490545010 completados con éxito; instalador todavía no incorpora v2.2.

`examples/production-performance-web.json` es un perfil ilustrativo: adapta ruta, aserciones semánticas, objetivos y plataformas a un título real. No son resultados ni objetivos universales. Ejecutar solo juegos propios revisados:

    python production_readiness.py measure-web PROYECTO PERFIL.json --trust-checkout --trust-game --output ./rendimiento.html

Reutiliza Playtest sin modificar sus contratos ni Publisher. Ejecuta 1–3 sesiones nuevas de Chromium headless 1280x720 con escenarios validados y muestras RAF de 1–5 segundos. Verifica commit, build, origen (mediante el resumen existente), limpieza e identidad antes y después; comprueba el informe original y registra SHA-256 del informe y captura disponible. Compara tiempo de navegación, bytes del inventario web y p95 RAF con objetivos explícitos; falta de muestras bloquea el resultado. WITHIN_OBJECTIVES significa solo que esas medidas y aserciones cumplieron los objetivos del perfil; no convierte el protocolo completo en VERIFICADO. Fallo, exceso o resultado inconcluso bloquea el resumen. No es FPS real, consumo CPU/GPU/memoria ni rendimiento sostenido.

DEVICE-404: objetivos configurables Windows 11, Mint, Deck, Safari/iPhone, Android, Chrome/Edge/Firefox, táctil, mando, PWA y Godot WASM, entre otros. Solo se ejecuta Chromium headless en este adaptador; demás objetivos PENDIENTE, ningún dispositivo físico verificado. CHAOS-404: repetición de escenarios en sesiones nuevas; aún no inyecta fallos de red, suspensión, guardados ni otros eventos. Para pulsaciones repetidas, el escenario debe contener acciones y aserciones relevantes. No se modifican archivos del juego a propósito. Los juegos se ejecutan con permisos locales de confianza, no en un sandbox; sin conexiones externas autorizadas por Playtest. No combinar como si fueran una única prueba con otro candidato.

Pruebas nuevas: validación de perfil, umbrales, ausencia de muestras, consentimiento, checkout limpio, más ejecución real de Chromium con fixture semántico, repetición y objetivos excedidos. No se ha ejecutado todavía esta nueva CI. La siguiente fase requiere ampliar dispositivos, inyección controlada de fallos y revisión humana; no se declara completada la fase 3.

## Fase 3B — CHAOS-404: desconexión y recarga controladas

CI del commit 3960fd0: 741/741 en Windows y Ubuntu ([Quality](https://github.com/ivan7800/Game-studio-404/actions/runs/49491623540)), restantes workflows superados. Nuevo perfil `examples/production-chaos-web.json` (selectores ilustrativos). Ejecuta solo juego propio revisado:

    python production_readiness.py chaos-web PROYECTO PERFIL.json --trust-checkout --trust-game --output ./resistencia.html

Reutiliza el servidor allowlist y escenario de Playtest, con contexto Chromium nuevo, sin cookies ni almacenamiento del usuario. Calendario acotado: offline/online con aserciones antes, durante y después; o recarga con aserciones antes/después. Observa navigator.onLine o respuesta HTTP de recarga y conserva informe y captura hash. No oculta errores de consola/red; una prueba de desconexión con errores esperados puede fallar conservadoramente. Los estados CHAOS_PASS/FAIL/INCONCLUSIVE no son PASS_SMOKE ni PASS_SCENARIO y no pueden sustituir la evidencia normal de Publisher/Regression. No modifica la red del SO, ni implica cierre abrupto, suspensión, red lenta, corrupción de datos o compatibilidad física. La prueba de almacenamiento usa fixture desechable y no datos reales. Pendiente CI del nuevo commit y ampliaciones restantes. No publicación ni GOLD.

## Fase 4A — SECURITY-404 y LICENSE-404: revisión de fuentes

CI del commit e4f32c1: 749/749 por sistema, cero fallos/errores/omisiones ([Quality](https://github.com/ivan7800/Game-studio-404/actions/runs/49494144276)); los nueve workflows de la candidata completaron con éxito. Instalador aún de la base RC7, sin integración v2.2.

    python production_readiness.py audit-source PROYECTO --trust-checkout --output ./seguridad.html

Reutiliza `quality_gate.static_scan` y `npm_metadata` en checkout registrado, limpio y de confianza. Detecta posibles secretos, recursos vacíos, duplicados, problemas de cobertura y metadatos de dependencias; no ejecuta npm ni consulta servicios de red. Los valores de secretos no se incorporan al informe. Falsos positivos/negativos son posibles. No analiza historial ni binarios.

Inventario de recursos versionados por extensión, hasta 1500 archivos, 128 MiB por recurso y presupuesto de lectura 512 MiB. No analiza recursos incrustados ni archivos generados/ignorados. Registro opcional versionado `ASSET-RIGHTS-404.json` (plantilla `examples/asset-rights-404.json`, datos ficticios): proyecto, ruta y SHA-256 por recurso, procedencia, titular, licencia, permisos declarados de redistribución/uso comercial, atribución y documentos versionados con huella. Los permisos desconocidos, denegados, cambios de hashes, documentos faltantes y entradas obsoletas bloquean la revisión. El perfil inicial es conservador para distribución comercial; una declaración documentada no concede derechos, no autentica documentos ni acredita cumplimiento. El resumen no reproduce los textos arbitrarios de procedencia ni contenidos de documentos. Verificar los términos y autorización de cada titular antes de distribución. No hay certificación de licencias, análisis legal, exportación de recursos, aprobación ni cambio de Publisher. La recuperación de datos, telemetría y pruebas de dispositivos permanecen pendientes. CI del nuevo commit pendiente.

## Fase 4B — RECOVERY-404: copia y restauración de bytes versionados

Nuevo módulo independiente `production_recovery.py`. Copia local privada, explícita y no cifrada; no comparte datos, no programa tareas ni modifica el repositorio. Requiere checkout registrado, limpio y de confianza con origen coincidente. Guarda únicamente bytes de archivos Git versionados, sin historial, permisos, archivos ignorados, datos personales ni garantía de restauración funcional del juego. Un repositorio puede contener información sensible: revisa los archivos y usa una carpeta privada con permisos adecuados; el modo 0700 solo es significativo cuando el sistema lo respeta.

    python production_recovery.py capture PROYECTO RUTA_NUEVA --trust-checkout --confirm-private-copy
    python production_recovery.py verify RUTA_COPIA SHA_MANIFIESTO
    python production_recovery.py restore RUTA_COPIA SHA_MANIFIESTO RUTA_RESTAURADA_NUEVA --confirm-private-copy
    python production_readiness.py review-recovery PROYECTO RUTA_COPIA SHA_MANIFIESTO RUTA_RESTAURADA --trust-checkout --output ./recuperacion.html

Guarda la referencia SHA-256 del manifiesto fuera de la copia. Límite 3000 archivos, 128 MiB por archivo, 512 MiB de datos. Rechaza enlaces, rutas no portables, colisiones de nombres entre plataformas, inventarios modificados o extra y destinos existentes o dentro de repositorios gestionados. No borra ni sobrescribe archivos. Si falla durante la creación, conserva la carpeta incompleta; no la reutilices como copia válida. Verifica los bytes restaurados antes de informar coincidencia; el panel vuelve a comprobar el árbol restaurado y la identidad del commit. No es copia integral del repositorio ni comprobación de arranque. Solo directorios de confianza sin escritores concurrentes.

Recibos locales JSON con duración, número de archivos, bytes y huella de manifiesto: punto inicial de diagnóstico TELEMETRY-404, no telemetría de usuarios ni servicio remoto. Pendiente política de retención, almacenamiento cifrado, guardados reales, restauración funcional, cumplimiento y revisión humana. Se añaden doce pruebas con repositorios desechables, incluyendo restauración real de archivos y rechazo de manipulación. No se ha ejecutado aún la CI de esta ampliación. No cambios de Publisher, instalador ni UI.

## Fase 4C — COMPLIANCE-404 y consolidación inicial

CI de c488657: 772/772 por sistema, cero fallos, errores u omisiones ([Quality](https://github.com/ivan7800/Game-studio-404/actions/runs/49497455757)), nueve workflows superados. Validación de recuperación y seguridad en fixtures; sin aceptación comercial ni física.

    python production_readiness.py plan-compliance PROYECTO PERFIL.json --trust-checkout --output ./revision.html

Perfil ilustrativo `examples/production-compliance.json`: plataformas, canales, modalidad de distribución y ocho características declaradas yes/no/unknown. Genera tareas de revisión base, específicas de plataforma y canal y condicionales para datos, cuentas, analítica, compras, publicidad, servicios online, contenido de usuarios y público infantil. Unknown bloquea la planificación; no propone exclusión definitiva cuando no hay una característica. No habilita servicios ni concede derechos. No es asesoramiento legal ni verificación de políticas actuales. Revisar requisitos oficiales y jurisdicciones aplicables con un responsable humano.

El informe consolida una auditoría estática ejecutada de nuevo en el checkout exacto y el plan de cumplimiento; preserva los bloqueos de seguridad/licencias. No importa informes PASS arbitrarios ni reemplaza RELEASE-GUARD. Los demás resultados (rendimiento, resistencia, recuperación, aceptación) siguen siendo informes separados; integración global y GUI pendientes. El PR #2 GAMEDEV-OMEGA conserva su rúbrica de planificación y aceptación humana: no se importa ni duplica su puerta de fases. Nueve pruebas nuevas, CI pendiente. No cambia main, instalador ni publicación.
