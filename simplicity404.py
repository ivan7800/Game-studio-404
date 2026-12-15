"""UX-404 presentation model. No commands, provider calls, writes or release authority."""
import re
import unicodedata

MODES = ("Guiado", "Profesional", "Experto")
HOME = (
    ("wizard", "Nuevo videojuego", "Crea una plantilla local con el asistente."),
    ("Proyectos", "Mis proyectos", "Selecciona un juego o incorpora un repositorio."),
    ("Creative Engine", "Estudio creativo", "Abre el departamento artístico o prepara recursos y sonido."),
    ("Agent Engine", "Equipo de IA", "Organiza tareas y especialistas con autorización."),
    ("Quality Gate", "Auditar videojuego", "Revisa evidencias y errores antes de publicar."),
    ("GitHub Publisher", "Publicar videojuego", "Prepara y revisa una publicación."),
)
# Stable module IDs and descriptions are deliberately separate from user-facing names.
GUIDES = {
    "Inicio": ("Empieza aquí", ("Crea un videojuego o selecciona uno existente.", "Abre una de las seis tareas principales.", "Consulta Ayuda si no sabes qué opción elegir."), ("Proyectos", "Game Factory", "Configuración")),
    "Proyectos": ("Continuar un juego", ("Selecciona el proyecto en la cartera lateral.", "Añade un repositorio o clona una copia si no está disponible.", "Comprueba su estado Git antes de editar."), ("Game Director", "Quality Gate")),
    "Game Director": ("Decidir qué vamos a construir", ("Selecciona el proyecto activo.", "Abre Dirección de juego y revisa objetivos.", "Guarda un plan antes de ejecutar cambios."), ("Game Designer", "Game Factory")),
    "Game Factory": ("Preparar un prototipo", ("Selecciona un proyecto o usa el asistente de inicio.", "Abre el creador y describe la idea.", "Revisa el borrador y prueba el prototipo local."), ("Game Designer", "Godot Center", "Playtest")),
    "Game Designer": ("Diseñar la experiencia", ("Define mecánicas y objetivo del jugador.", "Prepara mapas y progresión.", "Revisa el diseño antes de implementarlo."), ("World Builder", "Combat Intelligence")),
    "World Builder": ("Construir escenarios", ("Selecciona el proyecto y abre el editor visual.", "Edita una copia de trabajo del mapa.", "Prueba el borrador y guarda solo si te convence."), ("Asset Studio", "Playtest")),
    "Combat Intelligence": ("Diseñar enemigos", ("Selecciona el proyecto.", "Define enemigos y sus reglas.", "Simula y ajusta dificultad antes de integrar."), ("Game Designer", "Playtest")),
    "Godot Center": ("Crear y probar en Godot", ("Crea o selecciona una plantilla local.", "Verifica Godot y abre el proyecto.", "Prueba y revisa las evidencias antes de exportar."), ("Game Factory", "Quality Gate")),
    "Game Runtime": ("Probar una experiencia jugable", ("Selecciona el proyecto.", "Abre el motor de juego y configura el prototipo.", "Exporta y prueba la copia local."), ("World Builder", "Playtest")),
    "Creative Engine": ("Crear recursos visuales y sonoros", ("Selecciona el proyecto activo.", "Pulsa Abrir estudio artístico; crea o selecciona la identidad artística y revisa sus recursos.", "Usa la herramienta recomendada; guarda tus recursos y revisa antes de incorporarlos."), ("Asset Studio", "Creative Canvas", "World Builder", "Audio & Atmosphere", "OMEGA Lab")),
    "Creative Canvas": ("Organizar ideas y recursos", ("Selecciona el proyecto.", "Abre el tablero y relaciona recursos.", "Guarda el borrador y revisa su coherencia."), ("Creative Engine", "Asset Studio")),
    "Asset Studio": ("Gestionar gráficos y animaciones", ("Selecciona el proyecto.", "Importa un recurso a revisión o abre el editor multimedia.", "Comprueba la integridad y previsualiza antes de aprobar."), ("Creative Engine", "World Builder")),
    "Audio & Atmosphere": ("Crear sonido y ambiente", ("Selecciona el proyecto.", "Define un perfil de sonido y atmósfera.", "Previsualiza y revisa los niveles."), ("Creative Engine", "Playtest")),
    "Agent Engine": ("Organizar el equipo de IA", ("Selecciona el proyecto.", "Abre TEAM-404 y prepara un encargo.", "Revisa la tarea y autoriza por separado cualquier ejecución real."), ("Configuración", "Quality Gate", "Game Director")),
    "Playtest": ("Probar la experiencia", ("Selecciona una copia jugable del proyecto.", "Abre una prueba local y define el escenario.", "Revisa el informe y reproduce los errores."), ("Quality Gate", "OMEGA Lab")),
    "OMEGA Lab": ("Investigar fallos y arte", ("Selecciona la herramienta según el tipo de prueba.", "Arena, Bug Hunter y Balance usan un piloto separado.", "Revisa evidencias; no equivalen a aprobación del juego."), ("Quality Gate", "Playtest")),
    "Quality Gate": ("Comprobar si el juego está listo", ("Selecciona el proyecto.", "Abre Production Readiness o Quality Gate y ejecuta la revisión.", "Corrige bloqueos y vuelve a probar; no publiques solo porque una prueba pase."), ("Playtest", "OMEGA Lab", "GitHub Publisher")),
    "GitHub Publisher": ("Preparar publicación", ("Selecciona el proyecto y revisa su estado Git.", "Inspecciona el plan y las evidencias de calidad.", "Autoriza explícitamente solo la versión que has revisado."), ("Quality Gate", "Proyectos")),
    "Configuración": ("Preparar el equipo", ("Empieza por Smart Setup.", "Revisa qué programas y proveedores faltan.", "Configura solo lo necesario; las pruebas externas requieren autorización."), ("Inicio", "Agent Engine")),
}
RULES = (
    ("Quality Gate", ("auditar", "auditoria", "calidad", "error", "errores", "bug", "bugs", "fallo", "fallos", "regresion", "rendimiento", "pruebas")),
    ("Creative Engine", ("arte", "grafico", "graficos", "criatura", "criaturas", "personaje", "personajes", "niebla", "sprite", "sprites", "efectos", "animacion", "animaciones", "escenario", "escenarios", "textura", "texturas", "portada")),
    ("Audio & Atmosphere", ("audio", "musica", "sonido", "sonidos", "atmosfera")),
    ("World Builder", ("mapa", "mapas", "nivel", "niveles", "mundo")),
    ("Game Designer", ("mision", "misiones", "historia", "narrativa", "mecanicas", "campana")),
    ("Agent Engine", ("agente", "agentes", "codex", "swarm", "equipo", "especialistas")),
    ("GitHub Publisher", ("publicar", "publicacion", "release", "lanzamiento", "distribuir")),
    ("Game Factory", ("crear", "prototipo", "nuevo", "empezar")),
    ("Proyectos", ("importar", "clonar", "repositorio", "continuar", "proyecto")),
    ("Configuración", ("configurar", "instalar", "proveedor", "proveedores", "diagnostico")),
)
def recommend(goal):
    """Conservative keyword matching. Multiple intents remain visible, never execute."""
    if not isinstance(goal, str) or not goal.strip() or len(goal)>1000:
        raise ValueError("Escribe un objetivo de 1 a 1000 caracteres.")
    words = set(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", goal.casefold()).encode("ascii","ignore").decode()))
    scores = [(len(words.intersection(terms)), module) for module, terms in RULES]
    ranked = [module for score,module in sorted(scores,key=lambda x:-x[0]) if score]
    return tuple(ranked[:3]) or ("Game Director",)

def guidance(module):
    return GUIDES.get(module, GUIDES["Inicio"])

# The guided mode shows a short subset of existing actions, not replacement operations.
GUIDED_ACTIONS = {
    "Proyectos": ("Añadir repositorio", "Clonar copia local", "Estado Git local"),
    "Game Factory": ("AI Game Creator 404", "Abrir prototipo creado", "Plan IA del prototipo"),
    "Creative Engine": ("Abrir estudio artístico", "Crear brief artístico", "Premium Multimedia Studio"),
    "Asset Studio": ("Importar recurso a revisión", "Asset Studio 404", "Multimedia Engine 404"),
    "Agent Engine": ("TEAM-404 Command Center", "Visor de tareas y planes"),
    "Quality Gate": ("Production Readiness Center", "Quality Gate 404", "Historial de calidad"),
    "Playtest": ("Playtest web", "Historial de pruebas"),
    "OMEGA Lab": ("Auditar arte del proyecto", "Arena · piloto"),
    "GitHub Publisher": ("GitHub Publisher 404", "Historial de versiones"),
    "Configuración": ("Smart Setup 404", "Comprobar requisitos", "Diagnóstico de escritorio"),
}
def visible_actions(module, labels, mode, expanded=False):
    """Preserve existing action identity and order; never leave an action-only page empty."""
    labels = tuple(labels)
    if mode != "Guiado" or expanded:
        return labels
    wanted = GUIDED_ACTIONS.get(module)
    selected = tuple(x for x in labels if wanted and x in wanted)
    return selected or labels[:3]

# Each walkthrough explains an existing screen and a result the user must inspect.
# Advancing is navigation only, never evidence of completion.
TOURS = {
    "Nuevo videojuego": (
        ("wizard", "Define el proyecto", "Abre el asistente de creación existente. Elige nombre, tipo de juego y carpeta nueva; revisa el resumen antes de crear.", "Una plantilla local creada tras tu confirmación."),
        ("Godot Center", "Comprueba la plantilla", "Selecciona la plantilla que acabas de crear. Comprueba los requisitos de Godot y abre el proyecto si tienes Godot instalado.", "Proyecto abierto o diagnóstico de lo que falta."),
        ("Playtest", "Prueba el prototipo", "Cuando tengas una copia jugable compatible, selecciona su proyecto registrado y prepara una prueba local. No des por válida una plantilla sin probarla.", "Un resultado de prueba real o un bloqueo identificado."),
    ),
    "Mis proyectos": (
        ("Proyectos", "Selecciona el juego", "Elige un proyecto registrado. Si no está registrado, usa Añadir repositorio. Clonar es una operación aparte.", "El nombre correcto aparece como proyecto activo."),
        ("Proyectos", "Comprueba la copia local", "Abre Estado Git local. Revisa la rama, los cambios y si falta clonar el repositorio.", "Estado de trabajo conocido; no se cambia ninguna rama."),
        ("Game Director", "Define la siguiente mejora", "Abre Dirección de juego y prepara un objetivo acotado antes de editar.", "Una propuesta revisada por ti."),
    ),
    "Estudio creativo": (
        ("Creative Engine", "Define el estilo", "Selecciona el juego y pulsa Abrir estudio artístico. Comprueba que la identidad artística coincide, o créala expresamente; define su estética y restricciones.", "Un brief revisado; todavía no son imágenes generadas."),
        ("Asset Studio", "Prepara los recursos", "Abre el editor multimedia o importa un archivo a revisión. Usa los recursos existentes antes de duplicarlos.", "Un recurso previsualizado y comprobado."),
        ("Quality Gate", "Revisa antes de integrar", "Comprueba los recursos y las evidencias del juego. No confundas una exportación con una aprobación artística.", "Resultados revisados y problemas anotados."),
    ),
    "Equipo de IA": (
        ("Agent Engine", "Prepara el equipo", "Selecciona el proyecto y abre TEAM-404 Command Center. Configura únicamente el equipo que necesitas.", "Equipo local configurado o requisitos pendientes."),
        ("Agent Engine", "Prepara un encargo", "Describe un objetivo y revisa el borrador antes de crear la tarea pendiente.", "Tarea pendiente; ningún proveedor ha sido ejecutado por este tutorial."),
        ("Quality Gate", "Revisa la entrega", "Solo tras autorizar y ejecutar por separado una tarea, inspecciona el resultado y sus evidencias.", "Resultado revisado o tarea todavía pendiente."),
    ),
    "Auditar videojuego": (
        ("Quality Gate", "Inicia una revisión", "Selecciona el proyecto y abre Production Readiness o Quality Gate. Comprueba el alcance y ejecuta la revisión que corresponda.", "Informe real con resultados y bloqueos."),
        ("Playtest", "Reproduce los fallos", "Prueba la copia local compatible. Conserva los pasos y evidencias de los errores.", "Errores reproducidos o límites de la prueba anotados."),
        ("Quality Gate", "Repite tras corregir", "Después de corregir los fallos, vuelve a ejecutar las pruebas pertinentes y compara los informes.", "Regresión comprobada; no equivale por sí sola a GOLD."),
    ),
    "Publicar videojuego": (
        ("Proyectos", "Comprueba la versión", "Selecciona el proyecto y revisa Estado Git local. Identifica la rama, commit y cambios pendientes.", "Versión exacta identificada."),
        ("Quality Gate", "Revisa los bloqueos", "Comprueba informes actuales, pruebas obligatorias y aceptación independiente.", "Decisión de aceptación respaldada por evidencias."),
        ("GitHub Publisher", "Prepara el lanzamiento", "Abre GitHub Publisher y revisa el plan. Solo autoriza explícitamente una publicación cuando se cumplan los requisitos.", "Plan revisado; este recorrido no publica nada."),
    ),
}
def walkthrough(name):
    if name not in TOURS:
        raise ValueError("Recorrido desconocido")
    return TOURS[name]
def move_step(index, delta, length):
    if type(index) is not int or type(delta) is not int or type(length) is not int or length<1 or not 0<=index<length or delta not in (-1,1):
        raise ValueError("Paso inválido")
    return max(0,min(length-1,index+delta))
