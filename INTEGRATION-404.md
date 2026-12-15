# Experience + OMEGA 2.2 — 3.1.0-alpha.2

Candidata de integración. Padres exactos: Experience 06be83216fb1303f672b5ef4780b812466b12cbf; Production Readiness 963eb5ac83cb0f8aa2daab35ff7356532c57247d. Las listas de archivos de PR #5 y #6 no se solapan. Esta rama integra ambos árboles sin modificar main ni las ramas originales. PR #2 y #3 quedan fuera: no duplicar sus puertas ni integrar Rust sin revisión.

## Uso

1. Abre el escritorio; registra/clona un proyecto de confianza mediante Mis proyectos.
2. Selecciona el proyecto, Inicio → Auditar proyecto → Production Readiness Center.
3. Elige resumen, seguridad/licencias, cumplimiento, rendimiento web, resistencia web, evidencias, recuperación o preflight existente. Elige un perfil JSON de examples cuando corresponda y adapta selectores/objetivos. No son pruebas universales.
4. Confirma confianza; las ejecuciones web requieren consentimiento adicional. Puedes exportar a un archivo nuevo HTML/JSON/Markdown fuera del repositorio. Revisa resultados y limitaciones.
5. Quality Gate y Publisher conservan su flujo existente. No se publica automáticamente.

CLI: python studio.py production inspect PROYECTO --trust-checkout. La web pública es documentación/descargas, no ejecuta Python/Godot. Academy conserva ocho cursos y amplía el curso 6 con instrucciones de la candidata.

El instalador incluye los módulos, ejemplos, manuales y pruebas de producción. Alpha 2: 801/801 por sistema, nueve workflows superados; piloto NIGHT-PATROL web superó rendimiento y resistencia, con derechos pendientes. Candidata autorizada para prerelease; validación física/independiente pendiente. Los perfiles requieren preparación manual, y copias de recuperación se crean por CLI. No se cambia el contrato de autorización de Publisher; v2.2 es capa de revisión, no segunda puerta. No GOLD.