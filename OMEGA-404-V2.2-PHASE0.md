# OMEGA-404 v2.2 — Fase cero: coordinación y línea base
Fecha: 2026-12-15. **Auditoría remota no destructiva; no aceptación ni GOLD.**
Base exacta main: `ac0c55f7bb3d50b1fb80e58dc27e9e7571c3ad66`. Árbol: `21f9a404e683449b4218367b6b46de2d910543c0`.

## 1. Línea base
- [Quality main](https://github.com/ivan7800/Game-studio-404/actions/runs/49483154707): logs consultados, Windows 706/706 y Ubuntu 706/706, cero fallos, errores u omisiones. GUI Linux ejecutada.
- [Godot](https://github.com/ivan7800/Game-studio-404/actions/runs/49483154557), [exportación](https://github.com/ivan7800/Game-studio-404/actions/runs/49483154782), [dependencias](https://github.com/ivan7800/Game-studio-404/actions/runs/49483154561): conclusión success en la misma base; alcance limitado a las pruebas existentes.
- [Pages](https://github.com/ivan7800/Game-studio-404/actions/runs/49381664281): success, base exacta. La web es presentación y descarga, no motor de escritorio.
- Release pública v3.0.0-rc.7, tag del candidato e10c23da4eb6abef94624b5d1aa727d36df2babf. No certificar la base como GOLD.
- Arquitectura: Python/Tk, CLI studio.py, runtime web JS, Godot 4.6 estable, framework GDScript 0.5.0, Git local/Publisher, workflows Actions. No se dispone de checkout físico del propietario, estado de worktrees externos ni acceso a otras sesiones/agentes. No se ejecutó una auditoría física ni visual independiente en esta fase.

## 2. Coordinación y conflictos
| PR / rama | Head consultado | Alcance / intersección | Acción |
|---|---|---|---|
| #5 feature/experience-3.1 | 95d0391009e70e7fdc23f163fc94bab8e66d38a0 | Wizard/Academy, gui.py, desktop_shell.py, studio.py, packaging, Pages y Quality | Cerrar pruebas primero; no editar sus archivos desde esta rama. Alpha inicial falló por validador de nombres de manual (OMEGA-2.1-QA.md); corregido en head, resultados pendientes al registrar. |
| #2 feature/gamedev-omega-404-v1 | d94e206ca1e32362359c66bc1c53cd09b87986fa | omega/gamedev/gate.mjs, example.json, README, test; 5 rutas, sin intersección directa con #5; solapa conceptualmente PRODUCTION-GATE y evaluación humana. | Revisar contrato y pruebas; no crear una segunda puerta de fases. Su evaluación de declaraciones no valida artefactos ni autentica revisores. |
| #3 feature/omega3-native-engine-rc1 | af657774e637a4654d23e1441bdd29f859ccc631 | 42 rutas, intersección con #5: README.md, desktop_shell.py, gui.py, installer/payload-files.txt. native_quality.py y native_build.py solapan calidad y build Rust. | No fusionar a ciegas: la base de ambos #2/#3 es c4ba423913c13d807658d2fd7f4261f6b4027b26, anterior a 3.0. Reconciliar ruta por ruta y revisar licencia/Cargo.lock antes de ejecución real. |
| main y ramas históricas | base indicada | feature/omega-2.1-qa, omega/game-anything-integration, swarm-bridge | Conservar; no borrar ni reescribir. |

Fuente: metadatos GitHub, listas completas de archivos de los tres PR y lectura de sus manuales y contratos. No implica conocimiento de actividad local no visible.

## 3. Inventario inicial y reutilización
Estados se refieren a capacidades concretas, no a certificación de un título. Evidencia CI de la base anterior; no se reejecutó cada módulo independientemente.
| Protocolo | Responsable / archivos | Dependencias | Estado y evidencia | Riesgo / acción |
|---|---|---|---|---|
| FUNCTIONAL | qa_scenarios.py, playtest.py, godot_framework.py, game_use.py | Chromium/Godot | IMPLEMENTACIÓN PARCIAL: escenarios web y pruebas de plantillas; no cobertura de campaña arbitraria. Quality/Godot CI | Alto: reutilizar aserciones y contrato semántico por juego. |
| PERFORMANCE | playtest.py (performance_ms, RAF media/p95), godot_build.py | Chromium | IMPLEMENTACIÓN PARCIAL: RAF no FPS real; faltan CPU/GPU, memoria, arranque y pruebas largas | Medio: métricas explícitas por plataforma y objetivos; no inferir rendimiento físico. |
| DEVICE | godot_build.py, framework404/input_404.gd, tests/godot_export_runtime.py | Godot 4.6, plantillas, Chromium | IMPLEMENTACIÓN PARCIAL: Windows/Linux/web runner; mando simulado, sin iPhone/Safari, Android, Steam Deck físico ni PWA | Alto: matriz entorno/simulado/físico y evidencias separadas. |
| CHAOS | omega_regression.py, framework404/save.gd, qa_scenarios.py | escenarios, framework | IMPLEMENTACIÓN PARCIAL: recuperación de slot y regresión acotada; faltan red/suspensión/concurrencia/recursos | Alto: fixtures aislados; no manipular datos del usuario. |
| SECURITY | dependency-security.yml, tests/dependency_inventory.py, tests/dependency_audit_result.py, playtest.py | pip-audit, venv | IMPLEMENTACIÓN PARCIAL: Python auditado, validación de entradas y red bloqueada en Playtest; faltan secretos/cadena de suministro/otros lenguajes y servicios | Alto: ampliar auditorías por tecnología; no ejecutar externos sin consentimiento. |
| LICENSE | asset_studio.py, creative.py, inventario de dependencias | recursos y metadatos | IMPLEMENTACIÓN PARCIAL: gestión de activos e inventario; no prueba de derechos comerciales | Alto: procedencia, licencia, restricciones y autorización explícita por recurso; bloquear desconocidos. |
| MONETIZATION | sin adaptador específico localizado | perfil de producto | PENDIENTE: solo aplicable si el proyecto declara compras/ads/recompensas | Alto: no incorporar monetización por defecto. |
| COMPLIANCE | publisher.py, quality_gate.py, revisión manual | normativa y plataforma | IMPLEMENTACIÓN PARCIAL: aceptación, no certificación jurídica | Alto: checklist aplicable, privacidad, accesibilidad y revisión humana; sin dictamen automático. |
| TELEMETRY | playtest.py, omega_evidence.py, informes locales | almacenamiento local | IMPLEMENTACIÓN PARCIAL: logs/capturas, sin telemetría de usuarios | Alto: local, opt-in, minimización, sin identificadores personales ni servicios externos por defecto. |
| RECOVERY | Git, framework404/save.gd, autoupdate.py | checkout y guardados | IMPLEMENTACIÓN PARCIAL: slots, versiones y descarga verificada; falta restauración integral | Alto: copias y restauración probadas en entornos desechables. |
| PLAYABILITY | game_use.py, HORROR LAB, omega/gamedev (PR #2) | navegador/motor/personas | IMPLEMENTACIÓN PARCIAL; DUPLICADO POTENCIAL con rúbrica #2 | Alto: revisión humana y evidencia, no asignar diversión por CI. |
| PRODUCTION-GATE | omega_qa.py, omega_evidence.py, omega_regression.py, omega_release_guard.py, publisher.py, factory.py; #2 gate.mjs; #3 native_quality.py | Git, manifest SHA, informes | IMPLEMENTACIÓN PARCIAL; DUPLICADO POTENCIAL. En main se confirmó por lectura que Publisher exige checked_acceptance en prepare/publish; Factory reutiliza Publisher. Guard solo web. | Crítico: extender contrato único, no debilitar diez checks obligatorios ni sustituir guard por puntuación. Integración nativa pendiente. |

La documentación histórica OMEGA-2.1-QA.md / RELEASE-GUARD-404.md contiene limitaciones de fases antiguas (integración voluntaria); la lectura del código actual publisher.py confirma que la aceptación web ya es obligatoria. Corregir documentos cuando se consolide la arquitectura, sin reescribir historia.

## 4. Piloto NIGHT-PATROL-404
Repositorio accesible, main exacto cd498df73fa0ea5a9b7da91a5c74f5f092ef653e. Árbol no truncado: solo PUBLICACION.md, QA-PUBLICACION-RC2.md y .github/workflows/web-pages.yml (más carpeta de workflow). No project.godot, EXPORTAR-WEB.sh, tests ni recursos en main; cero runs asociados a ese SHA en la consulta. has_pages=true no demuestra juego desplegado.
- Workflow declara Godot 4.5.1 fijo con hashes, distinto del adaptador BUILD-404 para 4.6 estable. No actualizar motor a ciegas. El workflow hace referencia a archivos ausentes, por tanto no puede compilar ese árbol.
- QA-PUBLICACION-RC2.md registra pruebas de ZIP, 197 comprobaciones estáticas y simulaciones; son declaraciones históricas sobre paquete, no evidencia reejecutada ni runtime WASM. Derechos heredados pendientes, según ese informe.
- BLOQUEADO: transferencia de fuente/recursos completos y autorización de redistribución, build real; PENDIENTE: navegación pública, físicas, controles, FPS, dispositivos y aceptación. No modificar piloto ni iniciar publicación hasta resolver derechos y alcance.
- Si se dispone del paquete autorizado, usar copia aislada; inventariar hashes, fijar motor compatible, build no publicado, ejecutar escenarios semánticos y guardar evidencia. Publicación solo con aprobación.

## 5. Integración propuesta (no implementada aún)
1. Esperar resultados de #5 y resolver regresiones. No solicitar merge mientras pruebas obligatorias pendientes. Mantener versión RC7 intacta.
2. Actualizar inventario y base tras fusión autorizada; revisar #2 y #3 antes de importar funciones. Comparar contratos y fixtures; reutilizar rúbrica y etapas #2 solo como capa de planificación humana, no como una puerta de publicación paralela. Adaptador Rust #3 únicamente tras licencias, lockfile, seguridad y ejecución verificada.
3. Production Readiness Center como evolución de Quality Gate: resumen y próximo paso, no doce módulos adicionales. Selección de candidato exacto, estado, evidencias, incidencias, matriz por plataforma, informes JSON/Markdown/HTML escapados. Mantener la separación implementación/verificación.
4. Extender los contratos existentes de QA, regresión y evidencia de forma versionada y compatible. EVIDENCE verifica hashes, no procedencia; INDEPENDENT exige separación real o bloquea aceptación. NO APLICABLE exige justificación aprobada y no exime checks obligatorios existentes. Distinguir preflight y verificación posterior al despliegue. Ninguna puntuación anula bloqueos.
5. Adaptadores por tecnología detectados pasivamente: web, Godot y herramientas nativas cuando estén disponibles. Ejecutar solo con consentimiento, aislamiento y contrato compatible. Sin nuevas dependencias innecesarias.
6. Implementar funcionalidad, rendimiento, dispositivos, resiliencia, seguridad, licencias y recuperación en commits independientes con regresión. Telemetría/monetización solo si aplicable; privacidad local. Integrar UI y publicación al final con pruebas completas.
7. Validar piloto cuando esté desbloqueado y realizar aceptación física/humana independiente. No merge sin autorización explícita; no cambiar permisos, force push, reset ni publicar sin aprobación.

## 6. Limitaciones y siguiente paso
Inventario de arquitectura inicial basado en lectura de repositorio y contratos, no exhaustivo de cada función, ni análisis de seguridad legal completo. No se han ejecutado juegos externos, alterado PR ajenos, instalado motores ni validado hardware. Fase cero documentada; producción todavía pendiente. Siguiente punto de control: resultados de Experience y decisión de fusión. Después, actualizar base y cerrar la matriz de requisitos detallada antes de tocar Quality Gate/Publisher.
