# GAME-STUDIO-404 · OMEGA EDITION 2.0 RC1 (candidata)

Centro local de gestión de videojuegos, en castellano. **Candidata de integración a la versión 1.0**, con escritorio e instalación local mediante entorno virtual; no es un fork completo ni un instalador comercial firmado. El motor creativo OhMyGame se instala por separado desde el repositorio oficial. El panel prepara briefs, verifica el contrato MCP por stdio y guarda recursos en revisión. No importa automáticamente proyectos al motor. La CLI MCP de v0.9 permite solicitar generación real a OhMyGame, previa autorización; requiere un proveedor configurado y no incluye modelos ni créditos.

## Hardening & Distribution — OMEGA 3.0 RC11 (candidata)

Preflight del paquete antes de ejecutar el bridge, verificación exacta del lanzador Rust RC1 y comparación SHA-256 con los recursos originales. [Guía de aceptación y distribución RC11](MANUAL-DISTRIBUTION-RC11.md). RC10 superó 691/691 pruebas en Windows y Ubuntu; RC11 requiere su propio CI.

## Final Acceptance — OMEGA 3.0 RC10 (candidata)

Corrección del diagnóstico estático Windows y comprobación real del bridge Release: 35 casos de integración (proyectos, generación de mundos/terror, variantes y paquetes). Requiere Rust compilado; no ejecuta partidas. [Matriz de aceptación RC10](ACCEPTANCE-NATIVE-RC10.md).

## Unified Installer & Update Center — RC9 (candidata)

Gestión opcional de Rust: extracción local del ZIP RC1 fijado por SHA-256, registro de versiones y huellas, selección de revisiones anteriores y diagnóstico. No distribuye el ZIP ni ejecuta binarios automáticamente. El actualizador de GAME STUDIO permanece independiente. [Manual RC9](MANUAL-NATIVE-COMPONENTS-RC9.md).

## OMEGA Intelligence & Quality Center — RC8 (candidata)

Auditoría estática, ejecución autorizada del recolector Rust, verificación de evidencias, prompts Codex y paquete local para revisión de release. No conecta un servicio Release Guard ni certifica GOLD. [Manual RC8](MANUAL-NATIVE-QUALITY-RC8.md).

## Build & Export Center 404 — OMEGA 3.0 RC7 (candidata)

Compilación local Rust Debug/Release con Cargo --locked, evidencias por etapa, exportación de escena o campaña Release, configuración de ventana y sonido, verificación de inventario y hashes. Requiere autorización explícita y Rust instalado. No certifica ejecución. [Manual RC7](MANUAL-NATIVE-BUILD-RC7.md).

## Horror Studio 404 — OMEGA 3.0 RC6 (candidata)

Presets de cordura, linterna, amenaza y ambiente; escenarios modulares Horror con reliquias y refugios, mensajes declarativos y variantes no destructivas. Estimaciones estáticas, no partida real. [Manual RC6](MANUAL-NATIVE-HORROR-RC6.md).

## Unified Intelligence & Narrative Studio — OMEGA 3.0 RC5 (candidata)

Perfiles de IA, NPC neutrales, conversaciones y objetivos con flags, reglas declarativas y plantilla de objetivo desde una revisión GDD. Editor de parches JSON con exportación no destructiva; validación nativa pendiente. [Manual RC5](MANUAL-NATIVE-NARRATIVE-RC5.md).

## Unified Multimedia & Material Studio — OMEGA 3.0 RC4 (candidata)

Inspección de GLB/PNG/WAV de la biblioteca, transferencia explícita GLB/PNG a Rust y variantes de materiales primitivos sin sobrescribir. Audio solo inspección por las pistas fijas del runtime. [Manual RC4](MANUAL-NATIVE-MEDIA-RC4.md).

## Unified World Builder — OMEGA 3.0 RC3 (candidata)

Desde Diseño de mundos → Visual Level Editor, construye salas modulares con deshacer y previsualiza/exporta el borrador a Rust Explorer, con altura de paredes configurable. La vista isométrica usa las cajas del JSON exportado, no ejecuta Bevy. [Manual RC3](MANUAL-UNIFIED-WORLD-RC3.md).

## Unified Project Exchange — OMEGA 3.0 RC2 (candidata)

Conversión local explícita de mapas World Builder v1 independientes a escenas Explorer 3D de Rust, sin sobrescribir originales. Las adaptaciones requieren consentimiento y se rechazan las mecánicas no compatibles. [Manual RC2](MANUAL-NATIVE-EXCHANGE-RC2.md).

## Engine Manager 404 — OMEGA 3.0 RC1 (candidata)

Nuevo módulo opcional **Motor nativo Rust** en el escritorio. Selecciona una copia local compilada, comprueba el protocolo, crea demos, valida proyectos y abre el editor en una ventana independiente. El motor web sigue intacto. No se distribuye Rust Engine ni se certifica su compilación. [Manual de integración](MANUAL-NATIVE-ENGINE-RC1.md).

## OMEGA Lab

Nueva área de escritorio con Arena, Bug Hunter y Balance sobre un juego piloto; auditoría raster de proyectos reales; puentes opcionales Game-Anything y OpenGame; Lean Context para evidencia Git. Consulta [manual OMEGA](omega/README.md) y [auditoría](AUDITORIA-OMEGA-2.md). Node.js 22 recomendado para el piloto. La publicación 2.0 RC1 requiere CI e instalador verificados; consulta [Releases](https://github.com/ivan7800/Game-studio-404/releases). No es GOLD ni una certificación artística o de proveedores.

## Intercambio SWARM-404 (código fuente posterior a RC29)

En **Agent Engine → Intercambio SWARM-404** exporta solicitudes fijadas a un commit e importa candidatos de auditoría como tareas QA pendientes, con revisión humana y comprobación del checkout limpio. Consulta [MANUAL-SWARM-BRIDGE.md](MANUAL-SWARM-BRIDGE.md). El EXE/ZIP RC29 ya publicado permanece intacto y no incluye este módulo.

## RC29 — OMEGA Full Audit

Refuerzo de rutas y recursos, validación previa a la desinstalación y restauración del registro si falla la activación. Consulta [AUDITORIA-RC29.md](AUDITORIA-RC29.md). La certificación GOLD exige aceptación física, proveedores y firma; no se deduce de CI.

## RC28 — Premium UI 404

Buscador de herramientas Ctrl+K (solo navega), dashboard con accesos directos, estado local diferenciado, columnas adaptativas, tablas desplazables y filtros multimedia. Consulta [MANUAL-PREMIUM-UI-RC28.md](MANUAL-PREMIUM-UI-RC28.md).

## RC27 — AutoUpdate 404

Configuración → Comprobar actualizaciones, Descargar actualización e Instalar actualización. Solo el repositorio oficial, HTTPS, SHA-256 y confirmación explícita. Consulta [MANUAL-AUTOUPDATE-RC27.md](MANUAL-AUTOUPDATE-RC27.md).

## RC26 — Multimedia Engine 404

Biblioteca de recursos → Multimedia Engine 404: edición pixel, atlas y fotogramas, APNG, forma de onda y edición WAV PCM. En Diseño de mundos → Probar con multimedia puedes seleccionar sprites y atmósfera para la copia jugable. Consulta [MANUAL-MULTIMEDIA-ENGINE-RC26.md](MANUAL-MULTIMEDIA-ENGINE-RC26.md).

## RC25 — Live Game Preview 404

En **Diseño de mundos → Abrir Visual World Builder → Probar borrador**, prepara una copia jugable del nivel sin guardar el mapa, modificar el repositorio ni publicar. Utiliza el motor dual existente; consulta [MANUAL-LIVE-PREVIEW-RC25.md](MANUAL-LIVE-PREVIEW-RC25.md). La vista previa se abre en el navegador predeterminado, no incrustado en Tk.

## RC24 — Visual Level Editor 404

En **Diseño de mundos → Abrir Visual World Builder** se amplía el editor: rectángulos, habitaciones, relleno contiguo, movimiento de entidades, capas de colisión y alcance, historial reversible y guardado no destructivo. Consulta [MANUAL-LEVEL-EDITOR-RC24.md](MANUAL-LEVEL-EDITOR-RC24.md). Conserva el contrato de mapa v1.

## RC23 — AI Game Creator 404

En Producción de juegos → AI Game Creator 404, describe una idea y revisa la propuesta. Genera tres mapas, GDD, perfiles de combate y exportación web independiente por reglas y plantillas; no es un LLM local. Consulta [MANUAL-AI-CREATOR-RC23.md](MANUAL-AI-CREATOR-RC23.md). No toca el repositorio ni ejecuta proveedores.

## RC22 — GitHub Project Manager

Importación asistida de URL, estado Git local, ramas locales sin checkout y consultas de solo lectura a GitHub mediante gh. Consulta [MANUAL-GITHUB-MANAGER-RC22.md](MANUAL-GITHUB-MANAGER-RC22.md). Se corrige el fallo de consola CP1252 del instalador durante la descarga de Chromium.

## RC21 — Smart Setup 404 (empieza aquí)

En **Configuración → Smart Setup 404** detecta Git, Node, Bun, Codex y REA; valida el launcher de OhMyGame y exporta un informe sin secretos. Las pruebas MCP y Chromium son opcionales y requieren confirmación. Consulta [MANUAL-SMART-SETUP-RC21.md](MANUAL-SMART-SETUP-RC21.md). No se instala ningún proveedor automáticamente.

## RC20 — Final Acceptance

Ejecuta `ACEPTACION-FINAL-WINDOWS.bat` o `python final_acceptance.py`. Consulta [MANUAL-ACEPTACION-RC20.md](MANUAL-ACEPTACION-RC20.md). Los resultados no autorizan publicación ni certifican GOLD.

## RC19 — OMEGA Quality Audit 404

Versión de estabilización: inventario explícito del instalador, validación de manifiestos antes de desinstalar y rechazo de enlaces en rutas de proyectos y entornos instalados. Repite la suite con `python acceptance.py` y consulta [MANUAL-AUDITORIA-RC19.md](MANUAL-AUDITORIA-RC19.md). No se declara GOLD sin aceptación real.

## RC18 — Windows Installer 404

Instalador EXE nativo x64 por usuario, con Python opcional por WinGet, dependencias aisladas, Chromium opcional, accesos directos de escritorio/Inicio y desinstalación desde Aplicaciones instaladas. Conserva el directorio de datos externo y versiones anteriores. El EXE no está firmado y se ha compilado desde Linux; la aceptación real en Windows sigue pendiente. Consulta [MANUAL-INSTALADOR-RC18.md](MANUAL-INSTALADOR-RC18.md). Los BAT y el procedimiento Linux se conservan.

## RC17 — Professional Desktop Experience

Nuevo escritorio nativo Tk/ttk con 17 apartados agrupados, cartera de juegos, búsqueda y filtros locales, proyecto activo, accesos directos, centro de tareas y planes, biblioteca visual y visor de evidencias de calidad, playtest y publicación. La configuración conserva únicamente la ruta al JSON del launcher MCP. Los motores y sus autorizaciones no cambian. Consulta [MANUAL-DESKTOP-RC17.md](MANUAL-DESKTOP-RC17.md).

**Candidata, no versión estable:** aceptación en Windows, Chromium, Codex, REA y OhMyGame reales pendiente. `QA-RESULTS.txt` y `ACCEPTANCE-RESULT.json` reflejan la ejecución RC20; los resultados de RC anteriores son históricos.

## RC16 — Multi-Agent Intelligence 404

Coordinación local de once especialistas sobre Agent Engine: grafo de dependencias, commit base, tareas Codex aprobadas, evidencias declaradas y revisión humana. OMEGA-404 v2.0 en los prompts; REA opcional sin invocación directa. Sin integración automática de ramas, ejecución autónoma ni autorización de publicación. Consulta [MANUAL-MULTI-AGENT-RC16.md](MANUAL-MULTI-AGENT-RC16.md).

## RC15 — Creative Canvas 404

Tablero local por proyecto con tarjetas arrastrables, estados editoriales, conexiones, referencias SHA-256 a planes RC14 y recursos de biblioteca, vista previa raster, persistencia atómica y exportación JSON. No sincroniza el canvas externo de OhMyGame ni modifica los juegos. Consulta [MANUAL-CANVAS-RC15.md](MANUAL-CANVAS-RC15.md).

## RC14 — Premium Multimedia Studio

Diez perfiles de producción, planes con SHA-256, generación MCP de intento único con aprobación explícita, revisión raster, WAV PCM y GLB parcial, y checklist manual de vídeo. Conserva RC13 y reutiliza su biblioteca. Consulta [MANUAL-MULTIMEDIA-RC14.md](MANUAL-MULTIMEDIA-RC14.md). No incluye modelos ni genera recursos sin proveedor externo.

## RC13 — GAME USE 404

Nuevo laboratorio MCP para escenarios de juego reproducibles: abrir, pulsar teclas, clicar, tocar, esperar, redimensionar, inspeccionar y capturar. Guarda estados JSON, JPEG con SHA-256 y comprobaciones explícitas en el directorio de datos. Requiere OhMyGame Desktop abierto y un proyecto de prueba independiente. No certifica jugabilidad ni sustituye Quality Gate/Playtest web. Véase [MANUAL-GAME-USE-RC13.md](MANUAL-GAME-USE-RC13.md).

## RC12 — OhMyGame Deep Integration

Actualización incremental: conserva todos los módulos y datos de RC11. Consulta **MANUAL-OHMYGAME-RC12.md** para instalación, conexión, operaciones y límites. El nuevo botón está en **Creative Engine → OhMyGame: integración RC12**. El motor y los proveedores siguen siendo externos. El contrato ha sido contrastado con el ZIP fuente beta.5.14 y probado con un servidor simulado; la aplicación Electron y las generaciones reales siguen pendientes de aceptación.

## Historial de aceptación RC11

**Estado: candidata, no versión estable certificada.** No se añaden nuevos módulos. Se corrigen la interpretación de nombres Git sin pérdida de caracteres, el análisis de texto UTF-16/32 con BOM, la detección de texto ilegible y la limpieza de archivos temporales al fallar una escritura JSON. Se añade verificación de integridad de exportaciones y un comprobador de aceptación.

1. En Windows, extrae el ZIP en una carpeta nueva. Instala Python 3.11+ (Tcl/Tk y lanzador `py`), Git y Node.js 22 para las pruebas de JavaScript. Ejecuta `INSTALAR-WINDOWS.bat`, `COMPROBAR-WINDOWS.bat` e `INICIAR-WINDOWS.bat`.
2. En Linux, usa `sh instalar-linux.sh`, `.venv/bin/python acceptance.py` y `sh iniciar-linux.sh`.
3. El comprobador guarda `report.json` y `tests.log` en `acceptance-results/<id>/`, con recuento de fallos, errores y pruebas omitidas. No ejecuta proveedores de pago, agentes reales ni publicaciones remotas. Un estado `AUTOMATED_PASS` no certifica la versión estable.
4. Para verificar un prototipo exportado: `python verify_export.py RUTA_EXPORTADA` (usa el Python del entorno virtual). Verifica los hashes y el inventario exacto, no una firma ni la seguridad del código.
5. Completa las pruebas reales en [MANUAL-ACEPTACION.md](MANUAL-ACEPTACION.md) y registra las evidencias. No publiques los juegos durante la aceptación inicial.

QA de RC11: 278/282 pruebas correctas en Linux, cuatro fallidas por `ERR_BLOCKED_BY_ADMINISTRATOR` de Chromium. Las 12 pruebas nuevas pasan; la GUI se abre mediante Xvfb y los dos motores superan las pruebas JavaScript. Windows, proveedores externos y navegador real siguen pendientes. Consulta `QA-RESULTS.txt` y `ACCEPTANCE-RESULT.json`.

## Game Director (RC10)

Coordinador local de GDD, mapas y combate: resuelve revisiones únicas, informa de ausencias o ambigüedades, fija un plan con SHA-256, exporta el prototipo completo y prepara una campaña Factory DRAFT. Las selecciones de audio y sprites son explícitas. No ejecuta agentes ni realiza llamadas de pago ni publica. Consulta [MANUAL-DIRECTOR.md](MANUAL-DIRECTOR.md). La validación en navegador y servicios externos continúa pendiente.

## Real-Time Game Engine (RC9)

Cada exportación incluye los dos motores: por turnos y acción continua. Selecciona el modo en el navegador (cambiar reinicia la partida). Acción: simulación fija a 30 Hz, movimiento diagonal normalizado, colisión con muros y actores, IA por estados con BFS, ataques con cadencia, cámara suave y controles mantenidos de teclado, puntero y mando estándar. [Manual de acción](MANUAL-ACTION.md). No es un motor de físicas general; la prueba de campaña usa Node.js, no una partida visual.

## Visual Render Engine (RC8)

Atlas pixel art original de referencia con dos paletas, cuatro poses, agua animada, sombras de contacto, iluminación radial, partículas, avisos de ataque y fundidos. Los recursos importados tienen prioridad. Interruptores de presentación y preferencia de movimiento reducido. [Manual de renderizado](MANUAL-RENDER.md). No es arte comercial final ni un motor 3D.

## Game Runtime Engine (RC7)

Exporta mapas, perfiles de combate, sprites y atmósferas a un prototipo HTML 2D por turnos, sin modificar los repositorios. Incluye una demo de dos mapas con sonidos originales procedurales, colisiones, jefes, checkpoints y controles. Desde Game Runtime o `python runtime.py demo AFTERLIGHT-404`. Consulta [MANUAL-RUNTIME.md](MANUAL-RUNTIME.md). No certifica un videojuego real ni reemplaza las pruebas físicas de mando y audio.

## Audio & Atmosphere Engine (RC6)

Editor JSON de perfiles sonoros, buses, capas y eventos, fundidos lineales y distancia Manhattan; análisis WAV PCM, huellas de recursos, referencia a mapas y briefs OhMyGame. Exportación no destructiva, sin mezcla ni reproducción de audio. [Manual de atmósfera](MANUAL-ATMOSPHERE.md).

## Enemy & Combat Intelligence (RC5)

Perfiles de enemigos y jefes con fases, simulación determinista por turnos sobre mapas World Builder, patrulla, ruido, persecución, aviso, ataque, recuperación y retorno; duelo estacionario de estadísticas, revisiones y exportación JSON. Contrasta los perfiles con el GDD. No integra IA en el motor de un videojuego. Consulta [MANUAL-COMBAT.md](MANUAL-COMBAT.md).

## Visual World Builder (RC4)

Editor visual de mapas ortogonales de 5×5 a 80×80, cuatro tiles, seis tipos de entidades, patrullas por puntos, zoom, deshacer, revisiones y exportación JSON. Valida conectividad mediante BFS y referencias contra una revisión GDD. Los mapas no se integran automáticamente en los juegos; consulta [MANUAL-WORLD-BUILDER.md](MANUAL-WORLD-BUILDER.md) para el contrato y los límites.

## Professional Game Designer (RC3)

El nuevo módulo **Game Designer** ofrece seis pestañas de edición JSON para concepto, mecánicas, enemigos, jefes, niveles y capítulos. Guarda revisiones independientes, valida referencias, accesibilidad de niveles y rutas hacia finales, fases de jefes y advertencias de progresión. Exporta un GDD Markdown y crea briefs artísticos o campañas Factory con el contenido y huella de la revisión. No altera repositorios ni genera juegos por sí solo. Consulta [MANUAL-DESIGNER.md](MANUAL-DESIGNER.md) para el esquema, CLI, límites y flujo de aceptación.

## Game Factory (RC2) — flujo asistido de producción

Abre el módulo **Game Factory** y selecciona un videojuego clonado, con `main` limpio. Crea una campaña de desarrollo con objetivo y criterios de aceptación; el sistema guarda el commit inicial y el historial local. Es una campaña de trabajo, no un editor de campañas narrativas del juego.

1. Aprueba el plan para crear una tarea aprobada de agente. Puedes crear briefs artísticos relacionados con la campaña sin generar medios ni consumir créditos.
2. Ejecuta Codex con consentimiento explícito o trabaja manualmente con la tarea enlazada. Examina el resultado en la copia de trabajo y sus pruebas. No se integra automáticamente.
3. Integra los cambios revisados manualmente en `main` local y crea un commit descendiente del inicial. Registra el candidato con una nota de revisión.
4. Ejecuta Quality Gate (autoriza scripts y consultas de red por separado), y luego Playtest sobre el build adecuado. El flujo no avanza si hay controles requeridos sin superar. Si cambias el candidato, regístralo de nuevo: los informes y planes vinculados se invalidan en Factory.
5. Revisa manualmente campaña, controles, rendimiento, derechos, procedencia del build, historial saliente y controles no aplicables. Prepara un plan; confirma el SHA completo y autoriza la publicación. Publisher revalida el remoto, los informes y el build. Un push confirmado no acredita todavía el despliegue Pages.

Consulta [MANUAL-FACTORY.md](MANUAL-FACTORY.md) para CLI, estados, recuperación y límites. No hay un enjambre autónomo, mezcla automática de commits ni generación multimedia desatendida. Los informes locales no son una frontera de seguridad. Las operaciones independientes de los módulos originales no quedan bloqueadas por Factory; evita utilizarlas concurrentemente sobre el mismo proyecto.

## Candidata 1.0 — empieza aquí

Consulta [MANUAL-ACEPTACION.md](MANUAL-ACEPTACION.md) para instalación, diagnóstico, recuperación y pruebas reales. **No es una versión final certificada.** Playtest ahora limita el servidor local a extensiones web y archivos versionados si se sirve la raíz del proyecto; para builds generados indica una carpeta dedicada, por ejemplo `--folder dist`. No sirvas una carpeta con archivos privados. Se rechazan rutas ocultas, enlaces y nombres sensibles conocidos. No es un aislamiento de seguridad y no detecta secretos incrustados en JS/JSON permitidos. El fingerprint SHA-256 cubre los archivos que el servidor puede servir (máximo 20.000 archivos / 512 MiB), no el historial Git ni el origen de la compilación. Si la huella observada al finalizar Playtest o al preparar/publicar difiere de la inicial, se requiere una nueva prueba; no detecta cambios transitorios restaurados antes de verificar. Los informes Playtest anteriores a RC1 son incompatibles con Publisher: repite la prueba. Se bloquean y registran conexiones WebSocket; los juegos con servicios externos requieren revisión de integración adicional.

## Integración avanzada (0.9.0)

### Codex: ejecución de una tarea aprobada
Crea la tarea desde Agent Engine, apruébala y usa **Ejecutar tarea Codex** o:

```powershell
.\.venv\Scripts\python.exe studio.py agent-run AFTERLIGHT-404 ID_DE_TAREA --trust-codex
```

Requiere un ejecutable directo de Codex en PATH (no BAT/CMD), sesión autenticada y una configuración local de confianza. Si solo tienes el shim npm, utiliza el prompt manual y ejecuta Codex por separado. Se clona el commit aprobado en una carpeta nueva bajo `agent_runs`, se elimina `origin`, se crea una rama de tarea y se ejecuta `codex --ask-for-approval never exec --sandbox workspace-write --json -`. El prompt se transmite por stdin. No hay merge, push ni integración automática. El informe y el log quedan en esa carpeta; no compartas los logs sin revisar su contenido. `REVIEW_REQUIRED` indica que el proceso terminó con código cero, no que la tarea esté aprobada. No se garantiza el aislamiento de MCP externos habilitados en tu configuración: revísalos y desactiva los que no sean de confianza antes de ejecutar. REA sigue pendiente de integración real; puedes consultar su presencia con `codex mcp list` desde tu terminal. No se cambia `~/.codex/config.toml`.

### OhMyGame MCP: generación explícita
En OhMyGame activa el servidor MCP en Settings y guarda los datos del launcher oficial en un JSON local `{ "command": "RUTA_EJECUTABLE", "args": [], "env": {} }`, utilizando los argumentos y variables exactos que muestra la aplicación. Mantén ese archivo privado. Consulta las herramientas y proyectos antes de seleccionar el workspace. Ejemplos PowerShell:

```powershell
.\.venv\Scripts\python.exe mcp_session.py launcher.json schema --trust-launcher
.\.venv\Scripts\python.exe mcp_session.py launcher.json list_projects --trust-launcher
.\.venv\Scripts\python.exe mcp_session.py launcher.json inspect_media_models --workspace "C:\Arte404" --project-id ID_REAL --args-file modelo.json --trust-launcher
.\.venv\Scripts\python.exe mcp_session.py launcher.json generate_image --workspace "C:\Arte404" --project-id ID_REAL --args-file imagen.json --trust-launcher --allow-paid
```

`modelo.json` y `imagen.json` contienen objetos JSON acordes con los esquemas reales que devuelve `schema`; por ejemplo, `{"prompt":"Sprite original..."}` solo si coincide con los argumentos requeridos. Usa un proyecto OhMyGame independiente, fuera de los datos del estudio y de cualquier repositorio Git. Se comprueba `get_project` tras `open_project`. Cada comando genera una única llamada; si devuelve un job ID consulta `get_job` o `wait_job` con el JSON de argumentos que corresponda, manteniendo el mismo proyecto. Nunca repitas una generación tras timeout sin revisar el estado en OhMyGame. Importa los resultados a la biblioteca manualmente, con derechos y procedencia. No se han consumido créditos en las pruebas.

### Animación y rendimiento
En Asset Studio selecciona **Animar spritesheet** o:

```powershell
.\.venv\Scripts\python.exe studio.py animate AFTERLIGHT-404 ID_RECURSO 4 3 --fps 12 --count 12
.\.venv\Scripts\python.exe studio.py playtest AFTERLIGHT-404 --trust-game --performance-ms 3000
```

La animación exporta APNG en orden de lectura, conserva el original y rechaza fotogramas vacíos; no es un editor temporal completo. El muestreo opcional registra intervalos de requestAnimationFrame y su percentil 95 en el informe. No equivale a FPS reales de renderizado, ni a medición sostenida en hardware. No está validado en un juego real por la restricción del navegador de este entorno.

### Referencias y límites
- Contrato upstream: https://github.com/WhiteTowerAI/ohmygame/blob/main/docs/external-agents.md y https://github.com/WhiteTowerAI/ohmygame/blob/main/integrations/skills/ohmygame-studio/SKILL.md
- Codex CLI: https://developers.openai.com/cookbook/examples/codex/build_iterative_repair_loops_with_codex
- Pruebas nuevas: servidor stdio de prueba real (proveedor simulado), exportación APNG real y clon Git real con proceso Codex simulado. No se ha autenticado Codex, REA, GitHub ni OhMyGame real. No es una versión comercial definitiva.

## Windows 11
1. Instala Python 3.11 o superior (incluyendo Tcl/Tk) y Git para Windows. Para el motor, instala también Node.js >=22.19 y Bun >=1.4.5 desde sus canales oficiales. Reinicia la terminal para renovar PATH.
2. Extrae el ZIP en una carpeta nueva. Ejecuta `INSTALAR-WINDOWS.bat` (descarga paquetes y Chromium), luego `INICIAR-WINDOWS.bat`. Instala en `.venv` sin permisos administrativos ni cambios en políticas de PowerShell. No migres ni copies `.venv` desde otra carpeta.
3. Pulsa **Comprobar requisitos**. Selecciona un proyecto y **Clonar copia local**. El catálogo inicial usa nombres de repositorios conocidos; la existencia y permisos de cada repositorio se verifican al clonar. Puedes añadir otros.
4. **Auditar / inventario** genera JSON con rama, commit, cambios locales, scripts, workflows, nombres de posibles archivos sensibles, lista de recursos, SHA-256 y duplicados. No ejecuta scripts de los juegos ni prueba jugabilidad.
5. **Instalar motor OhMyGame** descarga la revisión fijada de RC12, registra el commit e instala con lockfile; requiere internet y ejecuta dependencias de terceros, solo en una máquina de confianza. **Abrir motor OhMyGame** ejecuta su modo Electron. Revisa el código antes de confiarle credenciales o proyectos. No desactives protecciones del equipo.
6. Dentro de OhMyGame, configura Codex en Settings → Agents y proveedores multimedia en Settings → Providers & Models. Para conectar un agente externo mediante MCP, sigue la guía oficial enlazada más abajo. REA no está integrado todavía. Trabaja sobre copias autorizadas, nunca sobre repositorios originales sin autorización.

## Terminal
```powershell
py -3 studio.py doctor
py -3 studio.py list
py -3 studio.py clone AFTERLIGHT-404
py -3 studio.py audit AFTERLIGHT-404
py -3 studio.py setup-engine
py -3 studio.py launch-engine
py -3 -m unittest discover -s tests -v
```
En Linux, ejecuta `sh instalar-linux.sh` y `sh iniciar-linux.sh`; instala `python3-tk` y `python3-venv` si faltan. Para CLI, usa `.venv/bin/python` en Linux y `.\.venv\Scripts\python.exe` en PowerShell en lugar de `py -3` en todos los ejemplos. El panel es multiplataforma, pero el motor upstream no tiene distribución Linux oficial según su README. Su ejecución Linux no está validada.

Datos: `~/GAME-STUDIO-404` (configurable con variable `GAME_STUDIO_HOME`). El catálogo y los informes se guardan fuera del código. No hay servidor web propio ni telemetría propia; no almacenamos claves. La publicación controlada desde v0.7 requiere autorización explícita. Git puede usar la autenticación local existente. No uses informes como escáner de secretos; solo se detectan determinados nombres de archivo. El inventario omite directorios de dependencias, compilación y enlaces simbólicos. Las rutas pueden incluir nombres privados: no publiques informes sin revisarlos. No ejecutes clones desconocidos. No hay actualización automática del motor ni garantía de integridad de dependencias más allá de los mecanismos upstream.

## Arquitectura y próximos pasos
Panel Python/Tk → Git local / inventario → copias aisladas. OhMyGame (React/Electron/Fastify) es un proceso separado. Sus funciones artísticas, agentes, previsualización y playtesting son upstream; dependen de proveedores, plugins y configuración. La publicación Cloud upstream requiere su servicio, no equivale a GitHub Pages.

Pendientes: selección explícita de workspace y llamadas MCP con aprobación, plugin 404, integración REA, pruebas reales en Windows y con GitHub, aprobación de PR e instalador firmado. Ver `prompts/QUALITY-GATE-404.md` para el procedimiento inicial con Codex.

## Origen y licencia
OhMyGame, WhiteTowerAI, Apache-2.0: https://github.com/WhiteTowerAI/ohmygame — no se redistribuye código upstream en este ZIP. Se conserva la marca original para identificar el motor separado. El código original del panel se ofrece bajo MIT (ver LICENSE). No se incluyen claves, modelos, ni recursos gráficos generados. Los términos de los proveedores y derechos de recursos requieren revisión aparte.

Referencias: https://github.com/WhiteTowerAI/ohmygame/blob/main/package.json ; https://github.com/WhiteTowerAI/ohmygame/blob/main/SECURITY.md ; https://github.com/WhiteTowerAI/ohmygame/blob/main/CONTRIBUTING.md ; https://github.com/WhiteTowerAI/ohmygame/blob/main/docs/external-agents.md .

## Creative Engine 404 (v0.2.0)

1. Selecciona un proyecto. Pulsa **Crear brief artístico** y elige `sprite`, `animation`, `environment`, `creature`, `audio`, `model3d` o `cover`. El brief registra el commit si tienes un clon local y crea un `PROMPT.md` listo para utilizar en un agente. Cada brief es independiente.
2. Abre OhMyGame. Crea o selecciona un espacio de trabajo separado y autorizado. Copia el prompt allí, o úsalo en Codex con el servidor MCP oficial. No trabajes sobre la copia original. El brief exige confirmar costes y proveedor antes de generar. El motor y sus proveedores no están incluidos en el ZIP.
3. Exporta el recurso que quieras revisar. **Importar recurso a revisión** copia el archivo a la biblioteca local, registra origen y condiciones de uso y calcula SHA-256. No copia recursos al juego ni los marca como aprobados. Se admiten PNG, JPEG, WebP, GIF, WAV, OGG, MP3, FLAC, GLB, MP4 y WebM, hasta 100 MiB por archivo. SVG, scripts y otros formatos no se admiten. La comprobación de cabecera es superficial: no valida el contenido completo ni detecta malware. No abras recursos no confiables.
4. **Biblioteca / integridad** detecta modificaciones de archivos desde su importación. Los recursos permanecen `PENDING_REVIEW`. No prueba calidad artística ni concede derechos comerciales. El dato de licencia es declarado por el usuario, no verificado.

### Descubrir herramientas MCP reales

Sigue https://github.com/WhiteTowerAI/ohmygame/blob/main/docs/external-agents.md . En OhMyGame, Settings → MCP Server (Legacy) → Enable → Connect, copia los valores del launcher que muestra la aplicación. Crea manualmente un JSON **local, fuera del repositorio** con estas tres propiedades (el ejemplo es esquemático; sustituye los valores por los de tu instalación):

```json
{
  "command": "RUTA_AL_EJECUTABLE_REAL",
  "args": [],
  "env": {}
}
```

En Windows utiliza el ejecutable directo, sus argumentos y sus variables de entorno exactamente como los indica OhMyGame; no utilices un archivo BAT/CMD. El JSON puede ejecutar código con tus permisos: revisa su contenido, no uses uno de origen desconocido ni lo publiques. Selecciona el JSON desde **Comprobar MCP OhMyGame** o ejecuta:

```powershell
py -3 studio.py mcp-probe C:\ruta\mcp-local.json --trust-launcher
```

Se negocia `initialize` por stdio, se envía `notifications/initialized` y se consulta `tools/list` (incluida paginación). `DISCOVERY_OK` significa que aparecieron los nombres esperados, no que se hayan ejecutado herramientas. `PARTIAL` muestra cuáles faltan. Nunca se llama a `tools/call` ni se generan cargos. Los argumentos de configuración y errores remotos no se muestran. Para que Codex use el motor, ejecuta además el comando `codex mcp add` exacto que muestra OhMyGame; el panel no modifica `~/.codex/config.toml` ni REA. El servidor upstream debe estar habilitado y disponible para las llamadas reales.

```powershell
py -3 studio.py brief AFTERLIGHT-404 creature "Enemigo original con silueta clara"
py -3 studio.py stage AFTERLIGHT-404 C:\arte\enemy.png --origin "Proveedor y modelo" --rights "Pendiente de verificar"
py -3 studio.py assets AFTERLIGHT-404
```

Datos bajo `GAME_STUDIO_HOME/creative/<proyecto>/briefs/` y `assets/`. Para actualizar desde 0.1.0, extrae el ZIP en una carpeta nueva: conserva `GAME_STUDIO_HOME` y no borres tus datos. La GUI inicia el motor como proceso separado y registra su salida en `engine/desktop.log`; confirma el arranque en la ventana de OhMyGame. Evita abrir varias instancias simultáneamente.

### QA y límites

34 pruebas locales superadas en Linux, Python 3.13, incluyendo Git real, manipulación de metadatos, integridad, protocolo MCP con un subproceso simulado, paginación, errores y timeout. La interfaz Tk y el motor Electron no se han probado físicamente en Windows. El servidor MCP de OhMyGame real, Codex, REA y los proveedores de generación no se han ejecutado en esta sesión. El repositorio remoto GAME-STUDIO-404 todavía no está disponible; no se ha publicado ni se han modificado los juegos.

## v0.3.0 — Agent Engine
Cola local de tareas con roles, commit base, aprobación manual, historial y preparación de instrucciones para Codex. Usa los botones del panel o `python agents.py --help`. Ejemplo: `python agents.py create AFTERLIGHT-404 qa "Revisar controles"`. Clona antes de crear tareas que vayan a ejecutarse. Aprueba con `transition PROYECTO ID approved "motivo"`, luego `handoff PROYECTO ID`. Copia el resultado a Codex abierto en la copia local. La herramienta no ejecuta agentes ni publica automáticamente; los estados y evidencias son declarados por el usuario, no certificaciones. MCP conserva el descubrimiento de v0.2. REA solo se detecta en PATH, no se invoca. Usa una única instancia del gestor para evitar escrituras concurrentes. Windows y servicios reales pendientes de validar.

## v0.4.0 — Asset Studio
El instalador v0.8 instala Pillow en el entorno virtual local. Después inicia el lanzador habitual, selecciona un proyecto, importa una imagen a revisión y abre Asset Studio 404. Permite previsualizar, medir dimensiones y transparencia, contar colores RGBA hasta 257, verificar cuadrículas de sprites y detectar celdas vacías. Escala x2 sin interpolación, recorta márgenes transparentes y voltea horizontalmente creando derivados separados con referencia SHA-256 al original. Reutilizar copia a la biblioteca de otro proyecto sin cambiar sus derechos ni aprobar su uso. No modifica los juegos. Solo imágenes estáticas; no analiza audio, 3D ni animaciones GIF. El recorte puede cambiar el pivote: revisar antes de integrar. La interfaz Tk se ha abierto en una pantalla virtual Linux; no se ha probado en pantalla física ni Windows. Las pruebas no certifican calidad artística ni derechos de uso.

## Playtest Engine 404 (v0.5.0)

El instalador v0.8 instala las dependencias y Chromium. Si omitiste el navegador, ejecuta el Python de `.venv` con `-m playwright install chromium`.
Desde la interfaz, selecciona el proyecto y pulsa Playtest web. Alternativamente:

```powershell
py -3 studio.py playtest AFTERLIGHT-404 --folder . --trust-game
```

Para un build estático existente usa `--folder dist`. No ejecuta npm ni construye el juego. Solo ejecuta código de confianza: el bloqueo de solicitudes externas es una medida de reducción de riesgo, no un aislamiento de seguridad completo. Guarda captura e informe JSON fuera del repositorio, en `GAME_STUDIO_HOME/playtests`. PASS_SMOKE no certifica jugabilidad. Los juegos que dependen de servicios externos pueden resultar inconclusos o fallar. No mide FPS ni simula mandos. El navegador del entorno de desarrollo bloqueó la navegación local con ERR_BLOCKED_BY_ADMINISTRATOR; las cuatro pruebas de navegador quedan pendientes de validación en un entorno autorizado. Consulta QA-RESULTS.txt.

## Quality Gate 404 (v0.7.0)

Desde la interfaz, selecciona un repositorio clonado y pulsa **Quality Gate 404**. En CLI:

```powershell
py -3 studio.py quality AFTERLIGHT-404
py -3 studio.py quality AFTERLIGHT-404 --trust-scripts --network-audit
py -3 studio.py quality-compare AFTERLIGHT-404 ID_ANTERIOR ID_NUEVO
```

La primera orden es estática y no instala paquetes, ejecuta scripts npm ni consulta servicios de red. Revisa archivos versionados y no ignorados, posibles secretos por patrón y nombre, archivos vacíos, duplicados exactos de recursos pequeños, archivos grandes y metadatos de dependencias del package.json raíz. Los valores detectados no se incluyen en el informe. Los informes JSON se guardan en `GAME_STUDIO_HOME/quality/<proyecto>/<id>/report.json`, con identificador de commit y resultados separados. Usa los ID de las carpetas para comparar dos auditorías. La comparación identifica hallazgos por código, ruta, línea y dependencia; mover líneas puede producir altas y bajas.

`--trust-scripts` ejecuta los scripts npm test/build existentes, sin instalación automática y sin aislamiento: pueden escribir archivos, ejecutar otros programas o comunicarse con Internet. Úsalo solo en proyectos de confianza con dependencias ya instaladas. `--network-audit` consulta el registro npm configurado y puede transmitir metadatos de dependencias; comprueba el registro y sus credenciales antes. Solo se admite el lockfile de npm raíz. No se guarda la salida cruda de npm, que podría contener datos sensibles. Los scripts se interrumpen como máximo al superar 300 segundos por comando; procesos hijos podrían sobrevivir. No se inicia otro chequeo autorizado si cambia el commit o aparece un cambio no ignorado. Los informes deben conservarse localmente, pues contienen rutas y nombres de paquetes.

| Estado | Significado | Código CLI |
|---|---|---:|
| `STATIC_PASS` | No hay bloqueos ni advertencias de revisión en los controles ejecutados. No implica certificación. | 0 |
| `BLOCKED` | Hallazgo bloqueante, repositorio sucio o prueba fallida. | 1 |
| `REVIEW_REQUIRED` | Hallazgos a revisar, cobertura parcial o comprobación externa con error. | 2 |

Todas las salidas incluyen `publish_authorized: false`. Las pruebas manuales y Playtest permanecen independientes. Se analizan hasta 20.000 rutas, 2 MiB por texto y 100 MiB acumulados; los binarios no se escanean buscando secretos, se omite el historial de Git y los archivos ignorados no versionados. Las imágenes duplicadas se buscan solo hasta 2 MiB por archivo y dentro del presupuesto. No se valida la arquitectura, calidad artística ni jugabilidad; no es una auditoría de seguridad exhaustiva. El módulo no elimina ni revoca credenciales ni publica repositorios. No usar la puntuación de una prueba como equivalencia a una nota de calidad global.

## GitHub Publisher 404 (v0.7.0)

Requiere Git, acceso autorizado al remoto HTTPS y, opcionalmente, GitHub CLI (`gh auth login`, `gh auth setup-git` si quieres configurar Git con gh). No guardamos tokens. El repositorio debe ser de confianza; Git y los scripts locales no están aislados. No se modifican las protecciones de ramas ni las opciones Pages. El panel gráfico permite inspeccionar cambios, consultar estado, preparar un plan y publicar con autorización y SHA completo. Los mismos controles se aplican en CLI; no crea commits.

1. `python studio.py publish-inspect AFTERLIGHT-404` muestra rama, SHA, estado y estadísticas del diff. Revisa cambios, crea los commits deseados manualmente y usa `git fetch origin` desde el clon si es necesario. Debe existir `main` remoto; si diverge, resuelve manualmente (preferiblemente PR).
2. `python studio.py quality AFTERLIGHT-404 --trust-scripts --network-audit` (solo si confías en el código y aceptas consultas de red). Copia el ID de la carpeta del informe. Se requiere STATIC_PASS, sin advertencias bloqueantes, cobertura acotada y test/build/dependencias PASS cuando son aplicables según los metadatos npm. Otros motores requieren revisión manual.
3. `python studio.py playtest AFTERLIGHT-404 --folder dist --trust-game` (adapta la carpeta a tu juego). Debe obtener PASS_SMOKE, sin errores ni solicitudes externas bloqueadas, y mantener el mismo HEAD y árbol limpio antes/después. Copia el ID de la carpeta. Repite pruebas previas a v0.7 porque no tenían los campos finales exigidos.
4. Revisa manualmente campaña, controles, FPS, arte, audio, licencias, historial de commits salientes (la detección de secretos NO cubre historial), pruebas no aplicables y que el build corresponda al commit. `python studio.py publish-prepare AFTERLIGHT-404 ID_QUALITY ID_PLAYTEST --manual-reviewed` crea un plan local, sin push. Los IDs tienen 32 caracteres hexadecimales. Los informes deben tener menos de 24 horas.
5. Revisa el plan (SHA completo, SHA remoto base, destino, huellas de informes). Para autorizar ese commit concreto: `python studio.py publish-main AFTERLIGHT-404 ID_PLAN --confirm-sha SHA_COMPLETO`. Revalida los datos y realiza un push normal de ese SHA a refs/heads/main. No se añade ni confirma código automáticamente, no se hace force push, no se suben tags ni submódulos. Un servidor con protección de rama puede rechazarlo; respeta el rechazo y utiliza PR. Si el recibo es UNKNOWN_CHECK_REMOTE o NOT_CONFIRMED, consulta antes de preparar otro plan. Una operación interrumpida puede haber llegado al servidor.
6. `python studio.py publish-status AFTERLIGHT-404` consulta SHA remoto, hasta 100 ejecuciones Actions del commit y metadatos Pages mediante gh. UNKNOWN significa consulta no disponible, no ausencia de despliegue. Un workflow exitoso no certifica el resto de workflows ni la web; confirma el despliegue y abre la URL real. Para Pages basado en Actions, el endpoint de último build puede no estar disponible. Las releases se gestionan manualmente desde el enlace del informe.

Recuperación: identifica el commit problemático, revisa `git revert SHA` (para merges requiere elegir cuidadosamente el padre), vuelve a probar y publica el nuevo commit por el mismo flujo o mediante PR. No uses `reset --hard` ni force push para recuperar main compartido.

Límites: el control local no es una frontera de seguridad ni firma los informes; un usuario/proceso con acceso a los archivos puede alterarlos. Las comprobaciones de limpieza no cubren artefactos ignorados, configuración Git maliciosa ni cambios transitorios; por eso se requiere revisión de procedencia del build. Existe una ventana entre la consulta remota y el push: Git rechaza actualizaciones no fast-forward, pero no ofrece una comparación estricta con el SHA remoto aprobado mediante push normal. Se mantiene la protección remota como autoridad. No se crean releases, repositorios, ramas o workflows automáticamente. No se valida acceso web público ni se certifica jugabilidad.

Referencias: https://cli.github.com/manual/gh_api y https://docs.github.com/en/rest/pages/pages.

## Desktop Premium (v0.8.0)

- Navegación lateral en ocho módulos: Proyectos, Creative Engine, Agent Engine, Asset Studio, Playtest, Quality Gate, GitHub Publisher y Configuración. El dashboard muestra los proyectos registrados y las copias locales encontradas; no consulta GitHub.
- Configuración guarda únicamente la ruta al JSON de launcher MCP. El ejecutable sigue requiriendo consentimiento explícito antes de probarlo. Configura los proveedores, Codex y REA mediante sus herramientas oficiales: el diagnóstico de presencia no implica autenticación ni conexión funcional.
- Copia de configuración crea un JSON nuevo en `GAME_STUDIO_HOME/backups/` con catálogo y preferencias. No copia secretos, el contenido del launcher, recursos ni proyectos; las rutas y URLs pueden ser privadas. No hay restauración automática. Para recuperar manualmente, revisa los campos `catalog` y `desktop`, cierra la aplicación, conserva una copia de los archivos actuales y usa los objetos correspondientes para reconstruir `catalog.json` y `desktop.json`.
- Consulta informes y registros mediante Abrir carpeta de datos. El registro del motor se conserva en `engine/desktop.log`. No se añade telemetría ni un registro global de todas las acciones.
- GitHub Publisher permite preparar planes y publicar desde el diálogo gráfico con IDs de informes, revisión manual y SHA explícito. No sustituye a los controles del módulo ni confirma un despliegue de Pages.
- Instalación: `INSTALAR-WINDOWS.bat` o `sh instalar-linux.sh`. Para omitir temporalmente Chromium, llama a `py -3 install.py --no-browser` o `sh instalar-linux.sh --no-browser`; Playtest seguirá pendiente. La descarga de Chromium utiliza la caché estándar de Playwright del usuario. Si `.venv` queda incompleto, renómbralo manualmente y reintenta. No desactives protecciones del equipo.
- Actualización: extrae cada ZIP en una carpeta distinta y conserva `GAME_STUDIO_HOME`. No se sobrescriben los juegos ni se migran entornos virtuales automáticamente.

### Validación v0.8
96 pruebas ejecutadas: 92 correctas y 4 fallidas por `ERR_BLOCKED_BY_ADMINISTRATOR` en el Chromium del entorno. Las diez pruebas nuevas son correctas; las llamadas de instalación se probaron con dobles de prueba, sin descarga completa. La navegación de los ocho módulos se probó con Tk y Xvfb (`xvfb-run -a python -c 'import gui; gui.run(smoke=True)'`). No se ha ejecutado el instalador Windows, el motor artístico real, la integración REA ni la publicación remota. No es una release 1.0.

## RC20 — Final Acceptance

Diagnóstico aislado, evidencia local y criterios de aceptación explícitos. No certifica GOLD. Véase MANUAL-ACEPTACION-RC20.md.
