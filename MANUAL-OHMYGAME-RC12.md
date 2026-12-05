# GAME-STUDIO-404 PRO — RC12: integración OhMyGame

## Instalación Windows 11

1. Extrae la RC12 en una carpeta nueva. No borres la RC11 ni los datos existentes (`GAME_STUDIO_HOME`, por defecto `%USERPROFILE%\GAME-STUDIO-404`). Haz una copia de seguridad de esos datos antes de cambiar de versión. Usa una sola instancia de Studio.
2. Ejecuta `INSTALAR-WINDOWS.bat`, `COMPROBAR-WINDOWS.bat` y `INICIAR-WINDOWS.bat`. Requiere Python 3.11+ con Tk, Git, Node y conexión para instalar dependencias. En Linux se conservan los lanzadores existentes.
3. Abre OhMyGame instalado de confianza. Si prefieres instalar desde fuente, el botón de instalación de Studio requiere Node >=22.19.0 y Bun >=1.4.5, clona el upstream y selecciona el commit `12f7e671c7db48ec2e55f2d1d1e81435d21e82ed` (identificado por el comentario del ZIP entregado, versión beta.5.14). No actualiza ni sobrescribe una instalación previa con otra revisión; no se ha probado la descarga de ese commit. Puedes usar tu instalación existente mediante su launcher oficial, verificando el contrato.
4. OhMyGame: Settings → MCP Server (Legacy) → Enable → Connect. Guarda en un archivo JSON privado fuera del repositorio los campos `command`, `args` y `env` tal como los muestra la aplicación. No pegues tokens ni publiques el archivo. Usa el ejecutable directo, no un BAT/CMD. El launcher es código externo que se ejecuta con tus permisos; esta integración no es un sandbox.
5. En Studio: Configuración → Configurar launcher MCP. Selecciona el JSON. Crea en OhMyGame un proyecto creativo **separado**, con carpeta fuera de GAME_STUDIO_HOME, sin Git. No abras la copia original del juego para generar.

## Flujo diario

En Studio selecciona el videojuego del catálogo, abre Creative Engine → OhMyGame: integración RC12. Operaciones:

- `descubrir`: lista IDs, carpetas y schemas anunciados. No genera recursos. Puede iniciar OhMyGame si su launcher así lo dispone.
- `modelos`: ID exacto del proyecto OhMyGame, carpeta y JSON de argumentos (ej. `{"media":"image"}`). Examina la respuesta y comprueba proveedor, disponibilidad, dimensiones y precio en el proveedor. No implica que sea gratuito.
- `generar`: selecciona ID, carpeta, herramienta (`generate_image`, `generate_audio`, `generate_video`, `generate_3d_asset` o `animate_3d_asset`) y archivo de argumentos conforme al schema anunciado. Confirma los posibles costes. Se comprueba `open_project` y `get_project` antes de enviar una única llamada. Los resultados se guardan en un recibo local.
- `historial`: consulta los recibos del videojuego 404; `recibo`: vuelve a abrir el resultado completo de un recibo.
- `recuperar`: consulta `get_job` por el ID reconocido, sin enviar una nueva generación. Repite manualmente si sigue pendiente. Los trabajos dejan de existir al cerrar OhMyGame.
- `importar`: indica un recibo con resultado, la ruta relativa del archivo (incluida `.ohmygame/media/generated/...` de la beta.5.14) y derechos de uso. La selección manual se copia a la biblioteca `PENDING_REVIEW`, con hash SHA-256 y procedencia. No certifica que el recurso corresponda al trabajo ni sus derechos. Verifica los píxeles, audio, animación y licencia antes de integrarlo en el juego. No modifica ni publica repositorios.

### Ejemplo CLI (PowerShell desde la carpeta RC12)

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py ohmygame_bridge.py discover C:\Privado\launcher.json --trust-launcher
& $py ohmygame_bridge.py inspect C:\Privado\launcher.json --project-id ID_REAL --workspace C:\Arte404 --args-file examples\mcp-image-model.json --trust-launcher
# Solo después de comprobar el modelo y aceptar los costes:
& $py ohmygame_bridge.py generate C:\Privado\launcher.json AFTERLIGHT-404 generate_image --project-id ID_REAL --workspace C:\Arte404 --args-file examples\mcp-image-request.json --trust-launcher --allow-paid
& $py ohmygame_bridge.py history AFTERLIGHT-404
& $py ohmygame_bridge.py receipt AFTERLIGHT-404 ID_RECIBO
& $py ohmygame_bridge.py recover C:\Privado\launcher.json AFTERLIGHT-404 ID_RECIBO --trust-launcher
& $py ohmygame_bridge.py import AFTERLIGHT-404 ID_RECIBO '.ohmygame/media/generated/ARCHIVO_REAL.png' --rights 'Condiciones verificadas del proveedor'
```

Sustituye rutas, IDs y argumentos por los reales. Los ejemplos JSON no ejecutan nada por sí mismos. La CLI `mcp_session.py` antigua se conserva por compatibilidad; usa `ohmygame_bridge.py` para tener recibos de RC12.

## Estados y recuperación

- `PREPARING`: se está preparando la sesión; si queda así tras un cierre, revisa el historial.
- `NOT_SUBMITTED`: no se llegó a la fase de solicitud de generación.
- `SUBMISSION_UNKNOWN`: se intentó o estaba a punto de intentar la solicitud; puede haber cargos. Revisa OhMyGame y el proveedor antes de autorizar otra. No se reenvía automáticamente.
- `RUNNING`: el formato exacto de respuesta beta.5.14 contiene un identificador de trabajo. Recupera mediante `get_job`.
- `RESULT_RECEIVED`: respuesta recibida sin identificador pendiente reconocido. No implica que el arte sea correcto, esté licenciado o sea un resultado satisfactorio.

Los recibos están bajo `GAME_STUDIO_HOME/creative/<proyecto>/mcp-runs/`. No incluyen la configuración del launcher; sí pueden contener respuestas del proveedor con información privada. Conserva una copia privada. El control de identidad y rutas reduce errores accidentales, no protege de un servidor, plugin o workspace malicioso. No uses carpetas de terceros no confiables.

## Alcance y criterios pendientes

RC12 añade integración de generación, inspección, historial y recuperación. No incorpora aún juego autónomo `game_use` (RC13), canvas integrado, coordinación multiagente avanzada ni instalador EXE. No se ha arrancado Electron ni contactado proveedores reales, Codex/REA o GitHub. La prueba GUI en Linux solo navega por los módulos, no valida Windows. El servidor de pruebas reproduce el contrato observado en `src/daemon/external-mcp.ts`, `src/daemon/agent-tools.ts`, `src/shared/project-layout.ts` y `docs/external-agents.md` del ZIP suministrado. No es el daemon de producción. No se incluye ni redistribuye código de OhMyGame; sigue aplicando su licencia Apache 2.0 al motor externo.
