# 404 GAME FRAMEWORK — v0.1.0

Primera biblioteca de componentes GDScript para Godot 4. HEALTH (daño, curación, muerte), INVENTORY (pilas y capacidad), HORROR (cordura y niveles de estrés), QUESTS (progresión ordenada). RefCounted y señales donde corresponde. Son modelos de estado, no sistemas completos de combate, inventario gráfico, IA, audio o guardado. Las variables públicas requieren disciplina del consumidor. No se conectan automáticamente a las escenas existentes.

    python studio.py framework create ./Demo "Demo" 2d
    python godot_framework.py smoke ./Demo --exe RUTA_GODOT --trust-game

También admite 3d. No sobrescribe proyectos existentes. Incluye versión y SHA-256 de biblioteca. Ejecuta las pruebas starter existentes y un harness de GDScript que exige el marcador y el recuento esperado de 42 comprobaciones. Pruebas nativas por cada dimensión y sistema de CI. No acreditar resultados hasta que CI termine. Los mocks Python solo cubren el adaptador. No hay exportación nativa ni pruebas físicas. Se requiere autorización y entorno de confianza. No modifica la versión de distribución ni publica. Pendiente: conectar componentes a juegos reales, físicas y controles, persistencia, audio, interfaz, cámara, IA, exportación y aceptación humana.

Uso en un script: const Health = preload("res://framework/health.gd"); var health = Health.new(). Conectar health.changed al HUD y health.died al controlador. No alterar directamente los campos de estado.

La fase 7 anterior obtuvo 648/648 pruebas en Windows y Linux y PASS_STARTER_SMOKE para las dos dimensiones en ambos: https://github.com/ivan7800/Game-studio-404/actions/runs/49318814331 y https://github.com/ivan7800/Game-studio-404/actions/runs/49318814374. No se heredan resultados para este nuevo commit.
