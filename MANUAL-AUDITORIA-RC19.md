# RC19 — OMEGA Quality Audit 404

Candidata de estabilización. No es GOLD. No modifica los videojuegos registrados ni publica en GitHub. Se conserva la arquitectura RC18 y el motor OhMyGame externo fijado a la revisión indicada en `studio.py`.

## Hallazgos y cambios

| Hallazgo | Corrección | Alcance |
|---|---|---|
| El empaquetador anterior recorría el árbol con exclusiones: archivos locales imprevistos podían llegar al EXE. | Inventario explícito `installer/payload-files.txt`, validación de rutas, duplicados, existencia y enlaces. | La lista es una frontera de empaquetado, no una prueba de confianza en el contenido de cada archivo. Revisarla al añadir fuentes. |
| El manifiesto de desinstalación no verificaba el formato de todas las huellas antes de operar. | Valida nombres canónicos y SHA-256, excluye marcador y entorno virtual del inventario de archivos normales. | Un manifiesto local no es una firma. |
| Una ruta de proyecto podía pasar el filtro inicial si era una junction de Windows. | Comprobación adicional de junction y atributos de reparse point en proyecto y contenedor. | Windows real pendiente; no es una frontera contra un proceso local malicioso. |
| Desinstalar un entorno virtual con enlaces exige cautela. | Aborta antes de borrar si detecta enlaces en `.venv`; no sigue enlaces para borrar. | Si el usuario creó un venv enlazado, necesita revisar manualmente el directorio. |

## Dependencias y licencias

El código propio se distribuye con el LICENSE MIT existente. El motor OhMyGame sigue separado y conserva su licencia Apache-2.0 y sus avisos. Pillow 12.3.0 (MIT-CMU) y Playwright 1.57.0 (Apache-2.0) son las dependencias directas fijadas en `requirements.txt`. En este entorno, sus dependencias transitivas instaladas son greenlet 3.5.1 (MIT AND PSF-2.0), pyee 13.0.1 (MIT) y typing-extensions 4.16.0 (PSF-2.0). La resolución transitiva en otras máquinas puede variar. No se incluye Chromium ni un intérprete Python en el EXE. Sus licencias y las de dependencias externas deben revisarse si se redistribuyen binarios. No se ha certificado un inventario completo de dependencias del motor externo ni realizado una consulta de vulnerabilidades en línea. El `pip check` del entorno compartido señala una incompatibilidad de MoviePy con Pillow, pero MoviePy no es una dependencia declarada del Studio; comprobar `pip check` en el venv propio.

## Comprobar y aceptar en Windows 11

1. Conserva una copia de `%USERPROFILE%\GAME-STUDIO-404` o del directorio `GAME_STUDIO_HOME` antes de actualizar.
2. Verifica SHA-256 del EXE. Es un binario sin Authenticode, no confundas integridad con autenticidad. No desactives protecciones del equipo.
3. Ejecuta el instalador, acepta solo las dependencias que necesitas y comprueba escritorio, Inicio y Aplicaciones instaladas.
4. Comprueba los proyectos y recursos existentes, y ejecuta `python acceptance.py` desde el venv con Python, Git, Node y Chromium instalados. Los resultados se guardan en `acceptance-results`. El workflow Quality guarda las evidencias en Actions.
5. Comprueba actualización y desinstalación en un perfil de prueba. No borres las carpetas de versiones anteriores hasta verificar la nueva versión. El workflow Windows installer acceptance comprueba instalación y actualización sin Chromium; no sustituye una sesión física de Windows 11.
6. Configura OhMyGame, Codex y REA autorizados; verifica un proyecto de prueba y un recurso multimedia con presupuesto explícito. No uses las credenciales de producción para probar.
7. Prueba playtesting con Chromium, un mando físico, la campaña y la publicación GitHub sobre un repositorio de pruebas, no sobre un juego de producción.

## Criterios de GOLD

- Suite automatizada completa en Windows y Linux, sin fallos ni omisiones.
- Instalación, actualización y desinstalación reales verificadas sin pérdida de datos.
- MCP y Codex reales, con comprobación del workspace, costes y permisos; REA opcional documentado.
- Calidad visual, audio, rendimiento y jugabilidad de al menos un proyecto de referencia, verificados manualmente.
- Dependencias y licencias revisadas, análisis de vulnerabilidades y firma del instalador si se distribuye a terceros.
- Publicación controlada y evidencia remota comprobada, sin eludir los controles.

Los informes locales prueban únicamente las comprobaciones ejecutadas. No se promete seguridad absoluta. Ningún fallo de navegador se transforma en un aprobado. No se desactivan políticas de seguridad para conseguir una prueba verde.
