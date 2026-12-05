# Game Runtime 404 — RC7

## Objetivo y límites

Motor de referencia 2D por turnos, no motor de acción en tiempo real ni sustituto de Phaser/Godot. El prototipo se ejecuta en el navegador sin servidor remoto ni dependencias JavaScript externas. La lógica se prueba también en Node. La interfaz incluye cámara de seguimiento, HUD, controles de teclado, botones y mapeo de mando estándar. Los mandos físicos y la reproducción efectiva de audio requieren aceptación manual.

## Inicio rápido

Desde la carpeta del estudio, con Python y las dependencias instaladas:

```powershell
py -3 runtime.py demo AFTERLIGHT-404
```

En Linux, sustituye `py -3` por `python3` o el intérprete de `.venv`. También puedes seleccionar un proyecto y abrir Game Runtime → Crear demo La estación vacía. Esto crea nuevas revisiones y recursos de ejemplo en el área local del estudio; no modifica ni clona el juego real. Abre `index.html` de la carpeta de salida. Si tu navegador no admite recursos locales con la política de contenido, usa un servidor estático autorizado limitado al build, nunca a tu directorio de usuario. No desactives protecciones del navegador. La demo separada incluida en la entrega contiene dos mapas, un enemigo, un jefe, sonidos procedurales originales y arte geométrico provisional.

## Exportar tus propios diseños

Guarda mapas en World Builder y perfiles en Combat Intelligence. Si los vinculas al GDD, todos deben usar la misma revisión. Crea perfiles de Atmosphere vinculados a cada revisión de mapa y asigna los audios de biblioteca. Importa imágenes estáticas de hasta 512 × 512 en Asset Studio. Elige revisiones exactas mediante sus IDs. Ejemplo de estructura (los valores de ejemplo deben sustituirse):

```json
{
  "maps": ["ID_REVISION_MAPA"],
  "combat": ["ID_REVISION_ENEMIGO"],
  "atmosphere": {"mapa": "ID_REVISION_ATMOSFERA"},
  "sprites": {"player": "ID_ASSET_IMAGEN", "vigia": "ID_ASSET_IMAGEN"},
  "player": {"health": 120, "damage": 20}
}
```

`maps` no puede estar vacío. `combat`, `atmosphere` y `sprites` pueden omitirse solo como colecciones vacías (los campos deben existir). Las claves de mapa son `gdd.level` si hay vínculo, o `map.id` en caso contrario. Las salidas referencian estas claves; una referencia vacía termina la partida. Si hay GDD se respeta su inicio; si no, empieza el primer mapa de la lista. Cada tipo de enemigo/jefe debe tener exactamente un perfil compatible. Hasta 20 mapas y 40 enemigos por mapa. Las claves de sprite admitidas son `player`, `floor`, `wall`, `water`, `door`, `exit`, `checkpoint`, `item`, `enemy`, `boss` y referencias específicas de combate. Una imagen se normaliza a PNG; no se usan spritesheets animados. WAV PCM, MP3 y OGG se copian; la reproducción de audio comprimido depende del navegador. No se exportan pistas sin recurso o FLAC. El exportador exige una confirmación explícita de derechos para copiar recursos. No es una comprobación legal automática.

```powershell
py -3 runtime.py export AFTERLIGHT-404 configuracion.json --rights-reviewed
```

El resultado se guarda en `GAME_STUDIO_HOME/creative/<proyecto>/runtime/<id>` (por defecto `~/GAME-STUDIO-404`). `manifest.json` identifica revisiones, archivos, procedencia, licencias y SHA-256; revisa esos metadatos antes de distribuirlos. Los archivos HTML/CSS/JS y media son autónomos. No se publica automáticamente. No se sobrescriben revisiones ni exportaciones previas.

## Mecánicas y controles

- Flechas/WASD: movimiento ortogonal; espacio: ataque adyacente; E: esperar. Cada acción válida consume un turno. La puerta se abre en un turno independiente. Los muros/agua bloquean. Los botones de interfaz permiten jugar sin teclado.
- Mando estándar: cruceta o stick, A ataque, B espera; suelta entre acciones. El navegador debe reconocer un mando con mapeo estándar.
- Los enemigos patrullan, investigan ruido, persiguen dentro de su radio, avisan antes de atacar y se recuperan. Los ataques normales fijan casilla; los ataques de área comprueban alcance y visión al impacto. Vida, daño, velocidad y fases provienen de los perfiles. Las casillas ocupadas no se atraviesan. No simula animaciones ni hitboxes continuas.
- Los objetos se interpretan como botiquines; los checkpoints curan y conservan una instantánea en memoria. Tras derrota, Recuperar checkpoint restaura la instantánea, o reinicia si no hay ninguna. No hay guardado en disco. Las salidas de un mapa con jefe vivo están bloqueadas. Los estados de niveles visitados se conservan hasta reiniciar.
- Activa el audio con el botón tras abrir el juego. Las capas cambian su volumen según estado, bus, fundido y distancia Manhattan. Los efectos se disparan por eventos compatibles; no hay paneo, oclusión, mezcla profesional ni fundido cruzado entre mapas. El volumen nominal no garantiza ausencia de saturación.

## Pruebas y aceptación

`python -m unittest discover -s tests -p test_runtime.py -v` verifica exportación y lógica JS (Node requerido para esa prueba). El script `tests/runtime_engine.cjs` recorre la demo mediante acciones normales y alcanza el final. El estado de manifest es `EXPORTED_NOT_PLAYTESTED`: no sustituye un playtest real. Comprueba visualmente: carga, movimiento, colisiones, puerta, combate, transición, fase de jefe, victoria, derrota, checkpoint, teclado, mando y sonido. Verifica los errores de consola. No certifiques arte, rendimiento ni dificultad a partir de pruebas unitarias.

## Actualización RC10

Si los mapas se vinculan a una revisión GDD, la exportación exige todos sus niveles y conserva la huella y el título del diseño en el manifiesto/datos. Para preparar una selección coordinada consulta MANUAL-DIRECTOR.md.
