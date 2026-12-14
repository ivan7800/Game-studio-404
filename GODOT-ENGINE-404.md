# GODOT ENGINE 404 — fase 7 inicial

Godot 4 con GDScript, renderizador Compatibility y dos plantillas originales mínimas 2D/3D. No requiere instalar Godot para generar archivos. El destino debe ser una carpeta nueva dentro de un directorio existente. No registra repositorios automáticamente.

    python studio.py godot detect
    python godot_adapter.py detect --exe RUTA_GODOT
    python studio.py godot create ./Demo2D "Demo 2D" 2d
    python studio.py godot create ./Demo3D "Demo 3D" 3d
    python godot_adapter.py smoke ./Demo2D --exe RUTA_GODOT --trust-game

Las flechas mueven un cuadrado 2D o cubo 3D. Abre project.godot desde el gestor de proyectos oficial y pulsa F6/F5 según corresponda. Son bases mínimas, no juegos terminados. No hay físicas, colisiones, cámara de jugador, guardado ni exportaciones todavía.

Smoke exige consentimiento explícito; Godot y scripts del proyecto pueden ejecutar código local. Usar proyectos propios revisados y entorno desechable sin secretos. Valida versión 4, importación real, arranque headless, movimiento de plantilla por llamada directa a la función, marcador esperado y huella de tres archivos fuente. El marcador no es prueba de input físico ni de un proyecto arbitrario. No valida visuales, FPS, binarios ni compatibilidad física. Puede crear caché .godot. Timeout por proceso, logs acotados de lectura; no es sandbox ni controla procesos descendientes.

CI adicional: Godot 4.6.1 estable fijado, ZIP oficial y SHA-256 verificado antes de ejecutar, Windows y Ubuntu, pruebas reales de ambas plantillas y artefactos JSON. La versión se ha elegido como base reproducible, no como afirmación de ser la última. Fuente: https://github.com/godotengine/godot-builds/releases/tag/4.6.1-stable. Documentación CLI: https://docs.godotengine.org/en/4.6/tutorials/editor/command_line_tutorial.html.

    python -m unittest discover -s tests -p test_godot_adapter.py -v

Las pruebas unitarias simuladas no equivalen a ejecución del motor. El workflow separado no autoriza release. Pendientes: GUI, editor/ejecución interactiva desde Studio, export presets y templates, build Windows EXE/Linux/Web, contrato QA para juegos nativos y framework compartido. Mantener versión actual del instalador mientras se valida esta rama.
