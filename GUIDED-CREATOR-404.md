# GAME-STUDIO-404 — GUIDED CREATOR EDITION
Manual de usuario en castellano · 3.3.0-rc.1 · candidata, no release certificada.

## Empieza aquí
1. Abre Configuración inicial. Selecciona Godot, Web o IA opcional. Lee el diagnóstico y abre la herramienta recomendada. Detectar un ejecutable no verifica su versión ni su autenticación.
2. Pulsa Aprender con un ejemplo. BLACK SIGNAL es un HTML local: recupera tres señales y vuelve a la salida evitando la entidad. Usa flechas, WASD o botones. Reinicia para repetir. Si falta el HTML, se abre la academia anterior.
3. Pulsa Nuevo videojuego e introduce un nombre único, sin URL de GitHub. Se crea una identidad local en el catálogo, no un repositorio remoto. Guarda la idea en la fase 1. Para Godot, usa Tecnología y revisa nombre, tipo y carpeta; para web 2D, en Prototipo se recupera la idea guardada y se propone un borrador editable.
4. Las herramientas de creación local pueden usar esa identidad. Git, TEAM, QA de publicación y SWARM pueden exigir un checkout limpio con remoto coincidente. En Proyectos → Añadir repositorio puedes vincular explícitamente un proyecto local a una URL real; no clona ni publica. La plantilla Godot sigue en la carpeta elegida, separada del catálogo.
5. Con el proyecto seleccionado, pulsa Continuar proyecto. Se recupera el último paso guardado. Cierra y vuelve a abrir la guía si cambias de proyecto.

## Las nueve fases
| Fase | Acción | Entrega que debes revisar |
|---|---|---|
| 1 Idea | Dirección de juego | Concepto, público y objetivo |
| 2 Diseño | Diseño de juego | Mecánicas, perspectiva, duración |
| 3 Tecnología | Asistente de plantilla | Proyecto local y requisitos comprobados |
| 4 Arte | Estudio multimedia, Abrir estudio artístico | Identidad, recursos exportados |
| 5 Narrativa y mundo | Diseño de mundos | Mapas, misiones y progresión |
| 6 Prototipo | Producción de juegos | Prototipo local jugable |
| 7 Producción | Centro de agentes | Tareas y entregas revisadas |
| 8 Pruebas | Control de calidad | Informes, errores y regresión |
| 9 Publicación | Versiones y GitHub | Plan de lanzamiento y autorización |

Anterior y Siguiente cambian el cursor, no aprueban entregas. En cada fase, escribe o pega el resultado y pulsa Guardar entrega. Tras una operación de ese mismo proyecto, vuelve a Inicio → Continuar proyecto → Traer último resultado. Ver entrega anterior permite leer y copiar el contexto guardado. La fase Prototipo utiliza directamente el texto de la idea (hasta 1600 caracteres, editable en el diálogo) para el generador 2D. Si cambias una entrega previa, las posteriores indican que debes revisar el contexto; si falta una entrega previa, se indica. No es una aprobación ni un bloqueo de calidad. Los archivos binarios y proyectos Godot se gestionan en sus herramientas originales. No se transfieren automáticamente todos los formatos.

## Herramientas y seguridad
- Herramientas avanzadas activa el modo Profesional. El selector lateral permite volver a Guiado o elegir Experto.
- El estudio artístico se abre en el navegador local. Selecciona o crea explícitamente su identidad; conserva los originales exportados y la copia de su espacio de trabajo. No hay sincronización automática con el catálogo.
- Codex, REA y OhMyGame son opcionales. Usa Smart Setup para revisar configuración. No compartas tokens ni autorices ejecuciones o gastos sin revisar el encargo.
- El cursor de navegación se guarda en GAME_STUDIO_HOME/guided-creator (por defecto, GAME-STUDIO-404 dentro de tu carpeta personal). Conserva una copia de ese directorio con el estudio cerrado. No edites JSON a mano; un archivo inválido no se sobrescribe automáticamente.
- Si falta un módulo, consulta la versión instalada y la documentación de la rama; no presupongas que una descarga antigua contiene esta candidata.
- Publicar requiere revisar rama, commit, pruebas obligatorias y autorización. No se publica automáticamente desde la guía.

## Estado y aceptación
La candidata incluye registro sin remoto, entregas de texto por fase y reutilización de idea para prototipo web. Prueba reproducible: tests/test_guided_handoff.py genera LA ESTACIÓN SIN MAREA, verifica la exportación y recorre los tres niveles con el motor Node (no un jugador humano). Pendientes: usabilidad humana, pruebas físicas Windows 11 y Linux Mint, aceptación CI del instalador completo y publicación. El instalador requiere preparar las dependencias artísticas bloqueadas antes de compilar; los motores y proveedores externos no se incluyen. No declarar GOLD sin evidencia. La documentación técnica anterior se conserva como referencia.
