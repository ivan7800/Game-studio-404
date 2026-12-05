# Visual World Builder 404 — RC4

## Inicio

Selecciona un proyecto registrado y abre **World Builder → Abrir Visual World Builder**. No requiere clonar el juego ni utiliza servicios externos. La cuadrícula inicial es ficticia. Usa Nuevo para elegir un tamaño entre 5 y 80 casillas por eje. Ajusta el zoom y utiliza las barras de desplazamiento.

1. Selecciona Suelo, Muro, Agua o Puerta y pulsa una casilla para pintarla.
2. Coloca Inicio, Salida, Enemigo, Jefe, Checkpoint u Objeto. Solo se permite una entidad por casilla. Colocar un Inicio nuevo reemplaza el anterior. Elimina una entidad para moverla o cambiar su referencia.
3. Para un enemigo, introduce el ID de su tipo. Selecciona la herramienta Seleccionar enemigo y pulsa su marcador; usa Añadir punto patrulla para marcar hasta 32 puntos sucesivos. Borrar patrulla vacía la lista del enemigo seleccionado. Las líneas discontinuas representan el orden de los puntos, no la trayectoria exacta calculada por el juego.
4. Opcionalmente, vincula una revisión GDD existente y un nivel. Las referencias de enemigos, jefes y destinos deben coincidir con las previstas por el GDD. Una salida de un nivel final tiene referencia vacía; en otros niveles debe tener el ID del nivel destino. Desvincular elimina la asociación del borrador.
5. Valida. Los errores bloquean la exportación, pero se pueden guardar borradores incompletos. Deshacer conserva hasta 30 ediciones de la sesión.
6. Guarda una revisión; luego exporta JSON. Si el archivo de exportación ya existe, no se sobrescribe. Crea una nueva revisión para una exportación posterior.

## Contrato de datos

`map` contiene `id`, `title`, `width`, `height`, `tiles`, `entities`, `gdd`. Las coordenadas comienzan en 0,0 arriba a la izquierda; X aumenta hacia la derecha, Y hacia abajo. Cada fila de `tiles` es una cadena de ancho fijo: `.` suelo, `#` muro, `~` agua no transitable, `D` puerta potencialmente transitable. Las entidades tienen `id`, `kind`, `x`, `y`, `ref`, `patrol`. Los tipos son `spawn`, `exit`, `enemy`, `boss`, `checkpoint`, `item`. `patrol` contiene pares `[x,y]` y solo admite enemigos. Los IDs siguen el patrón `[a-z][a-z0-9_-]{0,47}`. El vínculo GDD contiene `revision`, `level`, `sha256` o es `null`. El esquema de exportación es `game-studio-404/map/v1`.

La búsqueda en anchura (BFS) usa cuatro vecinos ortogonales. Considera abiertas las puertas; si no hay salida accesible sin abrir puertas, avisa. Contrasta cada entidad con el componente accesible desde el inicio y los puntos de patrulla con el componente del enemigo. Las referencias GDD se comparan como conjuntos; no determina cantidades de enemigos, salvo el jefe único especificado por nivel. `TOPOLOGY_OK` indica que los controles estructurales no han encontrado incidencias; `REVIEW_REQUIRED` indica advertencias; `BLOCKED` impide exportar. No verifica llaves, físicas, tamaño de hitboxes, combate, tiempos, equilibrio, dificultad ni IA real. Los destinos entre mapas son referencias GDD, no un sistema de transición implementado en cada motor.

## CLI

En PowerShell:

```powershell
.\.venv\Scripts\python.exe world_builder.py template --width 24 --height 16
.\.venv\Scripts\python.exe world_builder.py validate AFTERLIGHT-404 mapa.json
.\.venv\Scripts\python.exe world_builder.py save AFTERLIGHT-404 mapa.json
.\.venv\Scripts\python.exe world_builder.py list AFTERLIGHT-404
.\.venv\Scripts\python.exe world_builder.py show AFTERLIGHT-404 ID_REVISION
.\.venv\Scripts\python.exe world_builder.py export AFTERLIGHT-404 ID_REVISION
```

El archivo `mapa.json` debe contener el mapa directamente, no el envoltorio de la revisión. Para guardar una revisión derivada, añade `--parent ID_REVISION`. La CLI `validate` devuelve código 1 ante errores topológicos. Las revisiones y exportaciones se guardan bajo `GAME_STUDIO_HOME/creative/PROYECTO/maps/ID_REVISION/`. No modifican el repositorio. La huella verifica el contenido del mapa; no es una firma digital.

## Integración y aceptación

Entrega al agente el `level-export.json` y el GDD asociado. El motor del juego debe implementar la interpretación del contrato, colisiones y transiciones, conservando el original. Prueba después el resultado con Playtest y Quality Gate. No existe un adaptador automático para Phaser, Godot, Unity ni otros motores en RC4.

QA de RC4: 21 pruebas nuevas, todas correctas; 167/171 en la batería completa. Los cuatro fallos de Chromium se conservan en `QA-RESULTS.txt`. Interfaz abierta en Linux/Xvfb con pintura, guardado, deshacer y zoom comprobados. Windows y servicios externos siguen pendientes.
