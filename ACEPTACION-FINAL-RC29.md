# Aceptación final — RC29

Fecha: 2026-12-05. Candidata verificada, no GOLD.

## Evidencia confirmada de la release publicada
- Commit de release: 433a64fbefce9a7d3369d313fda1c5f55c051bc0.
- Quality: https://github.com/ivan7800/Game-studio-404/actions/runs/47559073409 — 541/541 en Windows y 541/541 en Linux, 0 errores, 0 fallos, 0 omitidas. Incluye comprobaciones gráficas Linux y Chromium.
- Aceptación de instalador y publicación: https://github.com/ivan7800/Game-studio-404/actions/runs/47559332937 — éxito.
- Release: https://github.com/ivan7800/Game-studio-404/releases/tag/v1.0.0-rc.29.
- Corrección web posterior: 673d0932a7a315d33ea395014f04319f36b99304; Quality y Pages superados. No modifica el instalador publicado.

## Últimas verificaciones automatizadas
El workflow Final acceptance RC29 comprueba descarga real a través del AutoUpdate instalado RC28, SHA-256 y marca de Internet, instalación del archivo obtenido con entradas de prueba, conservación de datos y desinstalación. No prueba ShellExecute interactivo ni SmartScreen físico.
También registra las dependencias Python resueltas y metadatos de licencia, y consulta avisos de vulnerabilidades con pip-audit en un entorno separado. Un resultado negativo no certifica ausencia de vulnerabilidades; no incluye Chromium, Python, Go, Node, sistemas operativos o proveedores externos. Consultar resultados en Actions, no asumir éxito.

## Comprobación manual en Windows 11 físico
1. Cerrar el programa, copiar los proyectos y recursos fuera del directorio de instalación. Instalar RC29 oficial o, si se dispone de RC28, utilizar Configuración > Comprobar actualizaciones > Descargar actualización > Instalar actualización; revisar huella y advertencia de firma. No desactivar SmartScreen ni otras protecciones.
2. Verificar acceso directo, versión, catálogo, configuración y recursos existentes.
3. Probar los 17 módulos, búsqueda Ctrl+K, resoluciones, escalado DPI y navegación con teclado.
4. Crear un proyecto de prueba, editar un mapa, probar la vista previa y el audio, guardar y exportar. Probar mando físico y una sesión sostenida.
5. Con autorización, probar Codex, REA y OhMyGame, sus permisos, costes, errores y recuperación. No enviar secretos al informe.
6. Ejecutar ACEPTACION-FINAL-WINDOWS.bat desde el directorio instalado. Compartir únicamente el informe revisado, sin secretos.
7. Revisar procedencia de recursos y licencias para el uso previsto. Firmar el instalador con certificado Authenticode válido y verificar la firma. Documentar recuperación tras interrupción y aceptación humana.

GOLD sigue bloqueada hasta completar los criterios de AUDITORIA-RC29.md. Las pruebas CI no sustituyen la comprobación en hardware físico ni la firma digital.
