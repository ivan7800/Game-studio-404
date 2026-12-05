# Publicación oficial · RC20

El código original de RC20 se conserva. Los archivos adicionales de publicación son este documento, la web estática en `docs/` y los workflows de distribución y Pages. La web es una presentación, no ejecuta la aplicación de escritorio.

La distribución de GitHub Actions recompila el EXE x64 sin firma y genera un ZIP de ese commit. Las huellas de esa distribución son propias de su compilación, no necesariamente iguales a las de la entrega local anterior. La release es candidata y no se sustituye automáticamente si ya existe. No contiene OhMyGame ni modelos de IA; se respetan las licencias externas.

Los resultados históricos están en `ACCEPTANCE-RESULT.json` y `QA-RESULTS.txt`; la ejecución remota de CI tiene sus propios informes. Las rutas genéricas de la máquina de pruebas en el informe histórico son evidencias del entorno, no configuración del usuario.

Para publicar la presentación: Settings → Pages → Build and deployment → Source: GitHub Actions, si el repositorio aún no tiene Pages habilitado. Después ejecutar el workflow Publish presentation site. Para crear la prerelease, ejecutar Publish RC20 prerelease si no se disparó al publicar el código. Los workflows usan únicamente el token integrado de GitHub con permisos específicos.
