# 404 GAME FRAMEWORK — v0.2.0

Primera biblioteca de componentes GDScript para Godot 4. HEALTH (daño, curación, muerte), INVENTORY (pilas y capacidad), HORROR (cordura y niveles de estrés), QUESTS (progresión ordenada). RefCounted y señales donde corresponde. Son modelos de estado, no sistemas completos de combate, inventario gráfico, IA, audio o guardado. Las variables públicas requieren disciplina del consumidor. No se conectan automáticamente a las escenas existentes.

    python studio.py framework create ./Demo "Demo" 2d
    python godot_framework.py smoke ./Demo --exe RUTA_GODOT --trust-game

También admite 3d. No sobrescribe proyectos existentes. Incluye versión y SHA-256 de biblioteca. Ejecuta las pruebas starter existentes y un harness de GDScript que exige el marcador y el recuento esperado de 65 comprobaciones. Pruebas nativas por cada dimensión y sistema de CI. No acreditar resultados hasta que CI termine. Los mocks Python solo cubren el adaptador. No hay exportación nativa ni pruebas físicas. Se requiere autorización y entorno de confianza. No modifica la versión de distribución ni publica. Pendiente: conectar componentes a juegos reales, físicas y controles, persistencia, audio, interfaz, cámara, IA, exportación y aceptación humana.

Uso en un script: const Health = preload("res://framework/health.gd"); var health = Health.new(). Conectar health.changed al HUD y health.died al controlador. No alterar directamente los campos de estado.

La fase 7 anterior obtuvo 648/648 pruebas en Windows y Linux y PASS_STARTER_SMOKE para las dos dimensiones en ambos: https://github.com/ivan7800/Game-studio-404/actions/runs/49318814331 y https://github.com/ivan7800/Game-studio-404/actions/runs/49318814374. No se heredan resultados para este nuevo commit.

## Gameplay Systems v0.2.0

COMBAT: alcance y visibilidad aportados por el juego, daño, cooldown y resistencia. AI: política PATROL/CHASE/ATTACK/SEARCH; no incluye navegación ni sensores. SAVE: esquema de snapshot limitado a salud, cordura entera, progreso e inventario; dos slots alternos con checksum, lectura del último válido y recuperación ante corrupción del último. El consumidor debe aplicar/restaurar los valores manualmente. Usar un prefijo user:// único por partida, directorio existente, un solo escritor. No es cifrado, firma, garantía ante corte eléctrico o sandbox. Los componentes no se conectan automáticamente al juego. Las comprobaciones de v0.1.0 siguen incluidas y se añaden 23 comprobaciones nativas. CI anterior: 656/656 por SO, 42/42 por dimensión en ambos sistemas. No se heredan al nuevo commit.
