# RC20 — Final Acceptance

No es GOLD. Esta entrega no añade motores ni publica cambios. Incorpora un diagnóstico reproducible que funciona sobre un juego de prueba temporal y no modifica los proyectos existentes.

## Windows 11
1. Conserva una copia de tus datos en `%USERPROFILE%\GAME-STUDIO-404` o `GAME_STUDIO_HOME`.
2. Verifica el SHA-256 del instalador y comprueba su procedencia. No está firmado; no desactives protecciones del equipo.
3. Instala RC20 con Chromium si quieres probar juegos. Abre el Studio desde su acceso directo y comprueba tus proyectos.
4. Desde el directorio de instalación (la ruta `InstallLocation` de la entrada de desinstalación), ejecuta `ACEPTACION-FINAL-WINDOWS.bat`. Crea `final-acceptance/<id>/report.json` en la carpeta de datos. Incluye la prueba de navegador, disponibilidad de herramientas y dependencias. El código de salida 0 solo indica que los requisitos básicos probados han pasado.
5. Ejecuta también `COMPROBAR-WINDOWS.bat` para la suite completa, cuyo resultado queda separado del diagnóstico.
6. Para descubrimiento MCP autorizado, desde la carpeta del programa: `.venv\Scripts\python.exe final_acceptance.py --mcp-config "C:\ruta\mcp.json" --trust-mcp`. Utiliza exclusivamente un launcher de confianza. Solo lista herramientas; no genera recursos ni llama a proveedores de pago. La configuración puede contener secretos: no la compartas.
7. Devuelve los informes de ambos procesos, sin claves ni logs de proyectos privados. Revisa antes de compartir cualquier evidencia. La huella de código vincula el diagnóstico con el inventario del paquete, no es una firma digital.

## Validación manual
| Control | Evidencia necesaria |
|---|---|
| Windows 11 | Instalación, accesos directos, actualización, desinstalación y datos intactos |
| Chromium | Prueba del fixture y cuatro casos de la suite completa |
| OhMyGame | Descubrimiento y workspace verificado, playtest real y un recurso aprobado con presupuesto explícito |
| Codex | Una tarea real en una copia sin remoto, revisada por el usuario |
| REA | Verificación de contrato real si se pretende activar; opcional |
| GitHub | Repositorio de pruebas, publicación autorizada, Actions y Pages comprobados |
| Arte, audio, mando y rendimiento | Sesión física de un videojuego representativo |
| Dependencias | pip check en venv aislado, auditoría CVE en línea y revisión de licencias |
| Distribución | Firma Authenticode antes de distribuir a terceros |

No se promociona automáticamente a GOLD. El workflow Windows verifica instalación, accesos directos, actualización y desinstalación en un runner; no sustituye un PC físico. Los workflows requieren subir el repositorio y ejecutarlos, no se han ejecutado remotamente desde aquí.
