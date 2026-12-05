# GAME-STUDIO-404 · 1.0.0-rc.11

## Instalación y actualización en Windows 11

1. Instala Python 3.11+ con Tcl/Tk y el lanzador `py`, Git para Windows y Node.js 22 para las pruebas del motor JavaScript. OhMyGame, Codex y GitHub CLI son opcionales para la gestión local; instálalos desde sus fuentes oficiales si vas a utilizar sus funciones. Para compilar OhMyGame desde código se requiere Node 22.19+ y Bun 1.4.5+.
2. Extrae el ZIP en una carpeta nueva (no sobre la anterior). Ejecuta `INSTALAR-WINDOWS.bat`, `COMPROBAR-WINDOWS.bat` y después `INICIAR-WINDOWS.bat`. No uses permisos de administrador ni cambies políticas de seguridad. Para diagnóstico, abre PowerShell en la carpeta y ejecuta:

```powershell
py -3 --version
git --version
.\.venv\Scripts\python.exe studio.py doctor
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

3. La aplicación conserva su catálogo y datos en `%USERPROFILE%\GAME-STUDIO-404`, o en la ruta de `GAME_STUDIO_HOME` si la has establecido. Mantén una copia externa de esa carpeta (puede contener datos sensibles) con la aplicación cerrada. La copia de configuración del panel solo incluye catálogo y ruta al launcher MCP; no sustituye una copia completa.
4. En Linux instala Python/Tk/venv, Git y las bibliotecas de Chromium que indique Playwright; usa `sh instalar-linux.sh` y `sh iniciar-linux.sh`.

## Primer proyecto: recorrido de extremo a extremo

| Paso | Acción | Evidencia necesaria |
|---|---|---|
| 1 | Proyectos: selecciona un repositorio y clónalo | SHA y rama; no sobrescribir una copia existente |
| 2 | Creative Engine: crea un brief | Brief guardado, original intacto |
| 3 | Asset Studio: importa un PNG propio | Procedencia, licencia, SHA-256, visor y derivado |
| 4 | Configuración: selecciona launcher oficial OhMyGame | `schema` y `list_projects` devuelven datos reales |
| 5 | MCP: solicita una imagen (solo con autorización de coste) | Resultado o job ID, revisa y guarda la imagen en workspace separado |
| 6 | Agent Engine: crea/aprueba tarea de prueba | Codex real autenticado; cambio en clon aislado y revisión de diff; sin push |
| 7 | REA | `codex mcp list` y prueba real de una herramienta con datos no sensibles; detección por sí sola no acredita integración |
| 8 | Quality Gate | Auditoría, scripts y dependencias con autorización; no hay bloqueos |
| 9 | Playtest | `PASS_SMOKE`, captura y build identity; revisión manual de campaña, controles, FPS y audio |
| 10 | Publisher | Prueba primero en un repositorio de pruebas de tu propiedad; plan revisado, SHA exacto, push no forzado, Actions y Pages comprobados |

No pruebes el publicador por primera vez con un juego de producción. Para los comandos MCP completos y el flujo de publicación consulta README. REA sigue sin integración directa certificada. La publicación y la generación de pago nunca son automáticas.

## Prueba de build y publicación

```powershell
.\.venv\Scripts\python.exe studio.py quality AFTERLIGHT-404 --trust-scripts --network-audit
.\.venv\Scripts\python.exe studio.py playtest AFTERLIGHT-404 --folder dist --trust-game --performance-ms 3000
```

Adapta `dist` a la carpeta real. En juegos sin compilación usa `--folder .` (solo archivos web versionados). El servidor local no ofrece listados ni archivos arbitrarios; los formatos no admitidos producen error HTTP. No coloques secretos en el directorio web. Los juegos que necesitan conexiones externas quedan pendientes de una prueba de integración separada. No modifiques el build después de probarlo; Publisher comprueba su huella en cada autorización. Este control no demuestra que la compilación provenga de ese commit. Revisa su procedencia y el historial saliente, que la auditoría estática no cubre.

## Solución de incidencias

| Síntoma | Acción segura |
|---|---|
| Falta `.venv` o falla pip | Revisa la salida de instalación. Renombra el entorno incompleto y reinstala en una carpeta nueva. |
| Chromium no arranca | Ejecuta ` .\.venv\Scripts\python.exe -m playwright install chromium` y comprueba políticas con el administrador. No desactives protecciones. |
| ERR_BLOCKED_BY_ADMINISTRATOR | Mantén el resultado como ERROR; ejecuta la prueba en un entorno autorizado. |
| Codex solo está disponible mediante shim npm | Usa el prompt manual y revisa cambios en una copia de trabajo separada. |
| MCP no responde o falla una generación | Revisa el estado/job en OhMyGame. No reenvíes automáticamente una solicitud que puede haber generado un coste. |
| Informe de build antiguo o cambiado | Regenera desde el commit, repite Playtest y crea otro plan. |
| Push desconocido | Consulta el SHA remoto y los registros antes de repetir. No uses force push. |

## Criterios para declarar la 1.0 definitiva

- Todas las pruebas automatizadas (incluidas las cuatro de Chromium) pasan en un entorno autorizado.
- Instalación y recorrido real en Windows 11 con los proveedores que se usarán.
- Prueba de Codex, REA y OhMyGame con un proyecto de prueba; revisión de permisos y costes.
- Prueba de GitHub remoto, Actions, Pages y recuperación mediante revert en un repositorio de pruebas.
- Revisión de seguridad de dependencias, credenciales, configuración y datos locales. Firma/instalador EXE si se distribuye comercialmente.
- Revisión humana de usabilidad, accesibilidad y jugabilidad de los juegos. No convertir cobertura de tests en una nota artística.

Estado de RC11: ver `QA-RESULTS.txt`. No se da por superada ninguna comprobación externa sin evidencia. Si no puedes validar algún componente, conserva su estado pendiente; no apruebes la publicación únicamente por el número de pruebas correctas.


## Registro de aceptación RC11

`COMPROBAR-WINDOWS.bat` ejecuta la batería automatizada con Python del entorno virtual. Conserva los archivos `acceptance-results/<id>/report.json` y `tests.log`. Si alguna prueba se omite, falla o produce error, no se declara aceptación automatizada completa. Una ejecución correcta de la batería tampoco verifica por sí sola el hardware, los proveedores externos o la publicación. Registra por separado cada prueba manual con fecha, versión, entorno, resultado y evidencia. Mantén RC11 hasta resolver las pendientes.

Para revisar una exportación sin ejecutarla:

```powershell
.\.venv\Scripts\python.exe verify_export.py "C:\ruta\prototipo"
```

La huella es una comprobación de integridad local, no una firma criptográfica de un editor de confianza. Una alteración simultánea del manifiesto y del contenido no queda protegida. Revisa solo prototipos propios o procedentes de una fuente de confianza.
