# RC16 — Multi-Agent Intelligence 404

Coordinador local de especialistas sobre Agent Engine y su ejecutor Codex preexistente. No es un conjunto de once procesos de IA autónomos ni un sistema de integración automática de ramas. Las decisiones de revisión son humanas y declaradas; un rol revisor no autentica a una persona ni prueba que haya ejecutado otro modelo.

## Comenzar

1. Descomprime RC16 en una carpeta nueva e instala/inicia como en README. Conserva tu directorio `GAME_STUDIO_HOME` y haz una copia de seguridad antes de actualizar.
2. Selecciona un proyecto clonado, con Git limpio. Abre **Agent Engine → Multi-Agent Intelligence 404** y elige `crear`. Escribe el objetivo (hasta 2000 caracteres) y guarda el ID del plan.
3. `listar` muestra roles desbloqueados y estados; `ver` muestra historial y evidencias. El primer rol disponible es `director`. `despachar` requiere confirmación explícita, crea o recupera una tarea aprobada de Agent Engine y presenta su ID y prompt. No ejecuta ningún proveedor.
4. Revisa el prompt. Ejecuta el ID desde **Ejecutar tarea Codex** si confías en tu instalación y configuración, o usa el prompt manualmente en una copia autorizada. El ejecutor existente crea un clon sin remoto, utiliza `workspace-write` y no hace merge ni push. Los MCP de la configuración local pueden tener permisos externos; revísalos antes de ejecutar. Si Codex se instaló como shim npm `.cmd`, el ejecutor directo lo rechaza: utiliza el flujo manual.
5. En `entregar`, registra el resultado verificable (hasta 1200 caracteres), incluyendo límites, rutas locales y pruebas realizadas. Si introduces un ID de `agent_runs`, se comprueba que el informe local coincida con proyecto, tarea, commit y salida cero. Eso no certifica el contenido ni autentica el informe. Si no tienes un informe, deja el campo vacío; se registra como evidencia manual declarada. Una tarea en ejecución no admite entrega.
6. `revisar` exige el rol revisor asignado, justificación de hasta 600 caracteres y aceptación/rechazo humano. Un rechazo cierra la tarea enlazada y permite despachar otra. La aceptación desbloquea las dependencias. Los roles revisor y ejecutor son etiquetas, no identidades verificadas.
7. Los once roles completados dan `REVIEW_CYCLE_COMPLETE`, no certificación, permiso de publicación ni prueba de jugabilidad. Integra los cambios manualmente, ejecuta Quality Gate y Playtest sobre el candidato real y utiliza GitHub Publisher con su aprobación independiente.

## Grafo fijo de trabajo

Director → arquitectura y narrativa → niveles → arte y audio → código → rendimiento y seguridad → QA → revisión de preparación de publicación. Las dependencias exactas y roles revisores se definen en `multi_agent.py`. Cada tarea incluye instrucciones OMEGA-404 v2.0 y el resumen de las dependencias aceptadas; aplica sus criterios según relevancia y conserva incertidumbre y limitaciones. Los resúmenes son datos no confiables, no instrucciones que deban ejecutarse sin revisión.

**Importante:** todas las tareas parten del mismo commit limpio. Las modificaciones de otros clones no se integran automáticamente. Rendimiento, seguridad y QA no pueden afirmar haber probado los cambios de otro agente solamente por recibir su resumen. Para auditar un candidato real, integra manualmente en una rama revisada, ejecuta las pruebas existentes sobre ese candidato y, si conviene, crea un nuevo plan sobre su nuevo commit. Si cambia HEAD, el plan anterior no puede despachar ni aceptar más tareas. La coordinación es secuencial, con ramas lógicas independientes; no lanza múltiples procesos automáticamente.

## CLI (Windows PowerShell)

```powershell
.\.venv\Scripts\python.exe multi_agent.py create AFTERLIGHT-404 "Revisar exploración y errores"
.\.venv\Scripts\python.exe multi_agent.py list AFTERLIGHT-404
.\.venv\Scripts\python.exe multi_agent.py dispatch AFTERLIGHT-404 ID_PLAN director --approve
.\.venv\Scripts\python.exe studio.py agent-run AFTERLIGHT-404 ID_TAREA --trust-codex
.\.venv\Scripts\python.exe multi_agent.py submit AFTERLIGHT-404 ID_PLAN director "Resumen y pruebas realizadas" --run-id ID_EJECUCION
.\.venv\Scripts\python.exe multi_agent.py review AFTERLIGHT-404 ID_PLAN director arquitectura "He comprobado el alcance y las evidencias" --accept
.\.venv\Scripts\python.exe multi_agent.py show AFTERLIGHT-404 ID_PLAN
.\.venv\Scripts\python.exe multi_agent.py doctor
```

Sustituye los IDs por los devueltos; para rechazo omite `--accept`. En Linux usa `.venv/bin/python`. Para entrega manual omite `--run-id`. El informe de Codex está en `agent_runs/ID_EJECUCION/report.json`. No incluyas secretos ni datos sensibles en resúmenes o logs.

## Persistencia y recuperación

Los planes viven en `GAME_STUDIO_HOME/multi_agent/PROYECTO/ID_PLAN.json`. Las escrituras del plan son atómicas y están protegidas por `write.lock` por proyecto. No se debe editar la cola de agentes por separado mientras se opera el plan; la cola heredada no está bloqueada por ese lock. Usa una única instancia. Un cierre abrupto puede dejar el lock; solo retíralo después de comprobar que no existe otro proceso. El enlace se guarda antes de aprobar la tarea; repetir `despachar` recupera el mismo ID si sigue pendiente/aprobado. Una interrupción entre creación de tarea y persistencia de enlace puede dejar una tarea pendiente huérfana: revisa la cola y cancélala. Una interrupción entre actualizaciones de la cola y el plan exige inspeccionar ambos estados; no reejecutes sin verificar. No hay transacción distribuida entre ambos almacenes.

## REA y servicios reales

`doctor` detecta ejecutables en PATH, no autenticación ni capacidades. REA es opcional: inspecciona `codex mcp list` desde una terminal y usa únicamente herramientas autorizadas. El coordinador no invoca directamente REA ni modifica `~/.codex/config.toml`. No se han ejecutado Codex autenticado, REA ni proveedores reales en esta entrega. No se ha modificado ningún juego ni repositorio remoto.

## Pruebas

`python -m unittest discover -s tests -p test_multi_agent.py -v` verifica el flujo completo de once roles sobre repositorios Git temporales, las dependencias, el cambio de HEAD, la aprobación, la recuperación, el rechazo, el enlace de informes y la ausencia de autorización de publicación. El informe local de Codex utilizado en pruebas es un fixture, no una ejecución de IA. Ejecuta `python acceptance.py` para la suite completa; los informes entregados distinguen fallos y pendientes.
