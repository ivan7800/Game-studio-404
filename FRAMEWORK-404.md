# 404 GAME FRAMEWORK — v0.4.0

Primera biblioteca de componentes GDScript para Godot 4. HEALTH (daño, curación, muerte), INVENTORY (pilas y capacidad), HORROR (cordura y niveles de estrés), QUESTS (progresión ordenada). RefCounted y señales donde corresponde. Son modelos de estado, no sistemas completos de combate, inventario gráfico, IA, audio o guardado. Las variables públicas requieren disciplina del consumidor. No se conectan automáticamente a las escenas existentes.

    python studio.py framework create ./Demo "Demo" 2d
    python godot_framework.py smoke ./Demo --exe RUTA_GODOT --trust-game

También admite 3d. No sobrescribe proyectos existentes. Incluye versión y SHA-256 de biblioteca. Ejecuta las pruebas starter existentes y un harness de GDScript que exige el marcador y el recuento esperado de 65 comprobaciones. Pruebas nativas por cada dimensión y sistema de CI. No acreditar resultados hasta que CI termine. Los mocks Python solo cubren el adaptador. No hay exportación nativa ni pruebas físicas. Se requiere autorización y entorno de confianza. No modifica la versión de distribución ni publica. Pendiente: conectar componentes a juegos reales, físicas y controles, persistencia, audio, interfaz, cámara, IA, exportación y aceptación humana.

Uso en un script: const Health = preload("res://framework/health.gd"); var health = Health.new(). Conectar health.changed al HUD y health.died al controlador. No alterar directamente los campos de estado.

La fase 7 anterior obtuvo 648/648 pruebas en Windows y Linux y PASS_STARTER_SMOKE para las dos dimensiones en ambos: https://github.com/ivan7800/Game-studio-404/actions/runs/49318814331 y https://github.com/ivan7800/Game-studio-404/actions/runs/49318814374. No se heredan resultados para este nuevo commit.

## Gameplay Systems v0.2.0

COMBAT: alcance y visibilidad aportados por el juego, daño, cooldown y resistencia. AI: política PATROL/CHASE/ATTACK/SEARCH; no incluye navegación ni sensores. SAVE: esquema de snapshot limitado a salud, cordura entera, progreso e inventario; dos slots alternos con checksum, lectura del último válido y recuperación ante corrupción del último. El consumidor debe aplicar/restaurar los valores manualmente. Usar un prefijo user:// único por partida, directorio existente, un solo escritor. No es cifrado, firma, garantía ante corte eléctrico o sandbox. Los componentes no se conectan automáticamente al juego. Las comprobaciones de v0.1.0 siguen incluidas y se añaden 23 comprobaciones nativas. CI anterior: 656/656 por SO, 42/42 por dimensión en ambos sistemas. No se heredan al nuevo commit.

## Player, Physics & Camera v0.3.0

PLAYER-404 incluye una escena reusable CharacterBody3D con cápsula, gravedad, aceleración, salto, sprint, move_and_slide y dos cámaras (primera persona y tercera persona con SpringArm3D). Flechas/WASD; espacio o acción ui_accept para salto; Shift para sprint; V cambia cámara; clic izquierdo captura ratón; Escape libera. InputMap por defecto puede incluir otros dispositivos, no se certifica mando físico. La cámara no gira por mando en esta versión. Los parámetros se pueden editar en el Inspector. No hay escaleras, crouch, animación, natación, combate conectado ni navegación. No se altera la escena starter original.

Abrir res://framework/physics_arena.tscn y ejecutar esa escena con F6 en Godot. Alternativamente: godot --path RUTA_PROYECTO res://framework/physics_arena.tscn. La arena contiene suelo, pared y jugador. Es un laboratorio sencillo, no nivel comercial. QA native: 65 comprobaciones de estado previas más 17 comprobaciones físicas (suelo, movimiento, pared, salto, cámara, sprint); control programado y espera de frames reales. Se ejecuta también en proyectos generados 2D porque la biblioteca completa contiene una escena 3D separada. No equivale a prueba gráfica, de input físico o campaña. El renderizado y la interacción humana quedan pendientes. CI de v0.2.0: 65/65 por dimensión y SO, run 49338534158. Resultados no transferibles a este commit.

## Immersion Systems v0.4.0

Seis modelos reutilizables: DIALOGUE (grafo de texto y decisiones validado, sin ejecutar scripts), INTERACTION (estado de puerta, llave no consumible, alcance y visibilidad aportados por el juego), WEATHER (transición de parámetros niebla/lluvia/luz), HORROR FX (intensidad derivada de cordura, opción de efectos reducidos, sin destellos ni movimiento forzado de cámara), HUD (snapshot de salud/cordura/objetivo) y AUDIO MIX (ganancia y atenuación por distancia, silencio). No son escenas de renderizado, raycast, partículas, interfaz gráfica, sonido real ni un sistema de diálogos conectado a misiones; el juego debe aplicar los parámetros y conectar señales. No modifica la plantilla ni la arena anterior. Incluye 34 nuevas comprobaciones de GDScript; conserva las 17 de física. La fase anterior obtuvo 65/65 de estado y 17/17 de física por dimensión y SO, run 49339121335. La aceptación visual y auditiva humana continúa pendiente.
