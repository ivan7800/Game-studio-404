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
