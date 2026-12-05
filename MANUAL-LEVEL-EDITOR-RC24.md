# Visual Level Editor 404 · RC24

Abre un proyecto registrado y selecciona **Diseño de mundos → Abrir Visual World Builder**. El editor utiliza el mismo formato de mapa v1 y revisiones de World Builder; no convierte ni altera los proyectos existentes.

## Construcción

- Suelo, muro, agua, puerta: pinta una casilla. Las operaciones de pintura no pueden cubrir una entidad o punto de patrulla con un material sólido.
- Rectángulo: elige el material y pulsa dos esquinas. Se rellena el rectángulo completo, inclusivo.
- Habitación: pulsa dos esquinas (mínimo 3 × 3). Se construyen muros perimetrales y suelo interior. Añade manualmente una puerta y comprueba su conexión con el resto del nivel.
- Rellenar zona: cambia únicamente la región ortogonal conectada de casillas del mismo material. Si bloquearía una entidad o punto de patrulla, la operación completa se rechaza.
- Mover entidad: pulsa la entidad, luego una casilla transitable libre. Las patrullas conservan sus coordenadas absolutas; se rechaza un destino que las desconecte.
- Seleccionar enemigo y añadir/borrar patrulla: herramientas anteriores conservadas. Esc cancela la selección de dos puntos o el movimiento pendiente.

## Capas e historial

Cuadrícula, entidades, patrullas, colisiones y alcance pueden mostrarse u ocultarse sin alterar el mapa. El rojo indica casilla sólida; el verde, suelo alcanzable desde el inicio; el ámbar, suelo aislado. Una puerta se considera transitable. Las capas son exclusivamente visuales: no son capas adicionales de terreno ni simulan hitboxes, llaves, físicas o IA real.

Deshacer y Rehacer (Ctrl+Z, Ctrl+Y) conservan hasta 40 estados de borrador. Una nueva edición invalida la rama de rehacer. Cargar otro mapa o crear uno nuevo reinicia el historial; guardar crea una revisión y no modifica las anteriores. Valida el mapa y corrige errores antes de exportar JSON. El motor y el GDD mantienen sus verificaciones originales.

## Alcance y verificación

RC24 no es un editor 3D, un editor de capas independientes de terreno ni una certificación de equilibrio. Las rutas de patrulla visualizan los puntos; se comprueba conectividad ortogonal, no la trayectoria exacta de IA. Los nuevos controles funcionan sobre mapas de 5 a 80 casillas por eje. La prueba `python -m unittest discover -s tests -p test_level_editor.py` comprueba las operaciones, y `xvfb-run -a python tests/level_editor_smoke.py` acciona los controles Tk, guarda y exporta un mapa en un espacio temporal. La instalación física y proveedores externos siguen pendientes.
