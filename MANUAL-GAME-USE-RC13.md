# GAME USE 404 — RC13

## Preparación
1. Instala/arranca GAME STUDIO 404 y OhMyGame Desktop con el launcher MCP de confianza (manual RC12). Usa la revisión fijada beta.5.14.
2. En OhMyGame crea/importa una **copia independiente** de un juego, sin `.git`, fuera de los datos 404. Configura su preview y comprueba que funciona en OhMyGame. El laboratorio no importa ni arranca automáticamente un proyecto de GitHub. No pruebes datos reales ni credenciales.
3. Registra el juego en GAME STUDIO y consulta el ID exacto con Creative Engine → OhMyGame: integración RC12 → descubrir.
4. Copia y adapta `examples/game-use-scenario.json`. La secuencia de ejemplo es genérica; Enter y ArrowRight no tienen por qué ser correctos para tu juego.
5. En Playtest → GAME USE 404: escenario MCP, selecciona el proyecto, ID, workspace y escenario; autoriza explícitamente el launcher y código del juego. OhMyGame puede abrir ventanas, ejecutar código y usar red. No es aislamiento de seguridad. No usa generación de pago automáticamente.

CLI desde la carpeta de la aplicación (PowerShell, entorno instalado):

```powershell
.\.venv\Scripts\python.exe game_use.py C:\ruta\launcher.json AFTERLIGHT-404 examples\game-use-scenario.json --project-id ID_REAL --workspace C:\ruta\copia-creativa --trust-launcher --trust-game
```

## Escenarios
Cada ejecución abre una sesión nueva, verifica identidad del proyecto, ejecuta hasta 20 pasos, registra cada acción y cierra la sesión en un bloque de limpieza. Sin reintentos automáticos. Si la apertura o cierre queda incierto, revisa y cierra la ventana desde OhMyGame manualmente.

- `inspect`: estado, elementos, canvas, consola, solicitudes fallidas y gameState si está disponible.
- `act`: 1–5 acciones por paso; `press` (`key`, `duration` opcional 0–5000 ms), `click` (`target`: selector/testId/text/role y nombre opcional/coordenadas), `touch` (`x`,`y`), `wait` (`milliseconds`), `resize` (`viewport`). No incluye ejecución de JavaScript arbitrario.
- `capture`: JPEG del estado actual, validado con Pillow, dimensiones y SHA-256; límite 1,4 MB. Capturas mayores pueden fallar por los límites MCP existentes.
- `check`: `text_contains` con `value`, `no_console_errors`, `no_failed_requests`, `not_blank` (heurística de OhMyGame; exige captura posterior al último act/inspect). Los checks de consola/red usan solo el snapshot devuelto, potencialmente truncado; no son un historial exhaustivo. Un dato ausente se considera UNKNOWN.

Los informes viven en `GAME_STUDIO_HOME/creative/<proyecto>/game-use/<id>/` (por defecto `~/GAME-STUDIO-404`). Guarda el escenario, estado inicial, estados posteriores, imágenes y `report.json`. Contienen información potencialmente privada: revisa antes de compartir. No se suben a GitHub.

`CHECKS_PASSED` solo significa que las comprobaciones declaradas han pasado; `RECORDED_ONLY` no evalúa resultados; `CHECKS_FAILED`, `CHECKS_INCONCLUSIVE` e `INCOMPLETE` no son aceptación. Los informes nunca autorizan publicar. Las acciones se pueden repetir con un escenario igual pero el estado del juego, tiempo y aleatoriedad pueden variar. El laboratorio no incluye IA que decide acciones por sí sola, grabación de vídeo ni multijugador todavía. Las pruebas incluidas simulan el servidor según el código original; falta la aceptación con Electron real y Windows.
