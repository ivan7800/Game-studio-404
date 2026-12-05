# GitHub Project Manager — RC22

En **Proyectos**:

- **Importar repositorios:** pega hasta 100 URL HTTPS de GitHub separadas por espacios o punto y coma. Revisa nombres y confirma. Solo se añade al catálogo; las carpetas existentes y duplicados se protegen. Clona después con el botón existente si lo necesitas.
- **Estado Git local:** selecciona un proyecto clonado y de confianza. Muestra HEAD, rama, cambios preparados/no preparados, conflictos, archivos sin seguimiento, ramas y etiquetas locales. No ejecuta fetch ni checkout; no inspecciona submódulos. Hasta 100 ramas/etiquetas.
- **Crear rama local:** pega el SHA completo de HEAD mostrado anteriormente y un nombre de rama. Confirma la operación. No cambia la rama activa ni sube nada. Si HEAD cambia se rechaza.
- **Consultar GitHub remoto:** instala GitHub CLI y autentícate con `gh auth login` si es necesario. Requiere consentimiento explícito; consulta metadatos, ramas, releases, Actions y Pages mediante GET, incluso sin clonar. Las respuestas nulas no demuestran ausencia de recursos. Consulta limitada a primeras páginas.

El publicador existente conserva sus aprobaciones. No se automatizan push, merge, checkout, instalaciones de IA ni costes. No publiques informes que contengan nombres de repositorios privados. Las herramientas Git locales y gh deben ser de confianza. RC22 sigue siendo candidata, no GOLD. El instalador conserva el directorio de datos.
