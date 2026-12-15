"""UX-404 presentation model. No commands, provider calls, writes or release authority."""
import re
import unicodedata

MODES = ("Guiado", "Profesional", "Experto")
HOME = (
    ("wizard", "Nuevo videojuego", "Crea una plantilla local con el asistente."),
    ("Proyectos", "Mis proyectos", "Selecciona un juego o incorpora un repositorio."),
    ("Creative Engine", "Estudio creativo", "Prepara arte, escenarios, sprites y sonido."),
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
    "Creative Engine": ("Crear recursos visuales y sonoros", ("Selecciona el proyecto activo.", "Prepara un brief artístico; revisa la identidad y los recursos.", "Usa la biblioteca o el editor correspondiente; revisa el resultado antes de incorporarlo."), ("Asset Studio", "Creative Canvas", "World Builder", "Audio & Atmosphere", "OMEGA Lab")),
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
    "Creative Engine": ("Crear brief artístico", "Premium Multimedia Studio"),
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
