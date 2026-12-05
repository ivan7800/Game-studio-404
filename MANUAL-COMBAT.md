# Enemy & Combat Intelligence 404 — RC5

Editor de perfiles JSON y simulador de referencia, no un motor de combate integrado. Los perfiles se guardan bajo `GAME_STUDIO_HOME/<estructura de creative.area>/combat` en revisiones independientes, fuera de los juegos. No necesita Codex, OhMyGame ni internet.

## Escritorio

Selecciona un proyecto y abre **Combat Intelligence → Abrir Combat Intelligence**. Edita el perfil de ejemplo Vigía o pulsa Nuevo jefe para el Guardián. Vincula opcionalmente una revisión del GDD: el identificador, vida/daño del enemigo y umbrales de fase del jefe deben coincidir. Valida y guarda. El botón Duelo pide vida, daño e intervalo de ataque del jugador. Simular mapa pide revisión exacta de World Builder e ID de una entidad compatible; edita el guion JSON de la derecha antes de simular. El resultado muestra estados, coordenadas, vida, fase y daño por turno. Exportar requiere una revisión guardada y crea `behavior-export.json` sin sobrescritura.

## CLI

Desde el entorno Python del estudio (en Windows puedes sustituir `python` por `.\.venv\Scripts\python.exe`). Sustituye `PROYECTO`, `REV`, `MAP_REV`, `ENTIDAD` por valores reales. Usa redirección UTF-8 (PowerShell 7 o `cmd.exe`; en PowerShell 5.1 usa `Out-File -Encoding utf8`).

```text
python combat.py template --kind enemy > perfil.json
python combat.py template --kind boss > jefe.json
python combat.py validate PROYECTO perfil.json
python combat.py bind PROYECTO perfil.json GDD_REV > perfil-vinculado.json
python combat.py save PROYECTO perfil-vinculado.json
python combat.py list PROYECTO
python combat.py show PROYECTO REV
python combat.py duel PROYECTO REV 100 8 2
python combat.py simulate PROYECTO REV MAP_REV ENTIDAD acciones.json
python combat.py export PROYECTO REV
```

Para actualizar un perfil existente, `save PROYECTO perfil.json --parent REV`. El hash cubre el perfil canónico JSON, no es una firma de seguridad. Las revisiones no se sobrescriben. El resultado de simulación contiene hash de perfil y mapa; puede guardarse con redirección, no se registra automáticamente en Quality Gate ni sustituye un Playtest.

## Contrato de referencia

- `id`, `kind` (`enemy`/`boss`), `health`: identificador de tipo, clase y vida máxima.
- `vision`, `hearing`, `leash`: radios Manhattan en casillas; `memory`: turnos de memoria. El oído usa distancia sin oclusión acústica. Visión bloqueada por muros, puertas cerradas, agua y esquinas.
- `phases`: una para enemigo, hasta diez para jefe. Umbrales porcentuales enteros, decrecientes, empezando en 100. `damage`, `range`, `windup`, `cooldown`, `move_every` (cadencia de movimiento global por turnos), `pattern`: `melee` (alcance 1), `ranged` (alcance configurado) y `area` (objetivo fijado al aviso, impacto de radio Manhattan 1). Ataques cuerpo a cuerpo y a distancia comprueban alcance y visión al impacto. Un cambio de fase cancela aviso y recuperación anteriores. No se simulan proyectiles.
- `gdd`: null o revisión y hash del GDD. Si se vincula, el mapa usado en simulación debe tener la misma revisión y hash. La simulación rechaza mapas con errores topológicos.
- Los estados posibles son IDLE, PATROL, INVESTIGATE, CHASE, WINDUP, ATTACK, RECOVER, RETURN, DEAD. La búsqueda BFS recorre cuatro vecinos, no pisa puertas cerradas ni la casilla del jugador, y limita la distancia al punto de origen. La patrulla usa los puntos del mapa; no hay movimiento aleatorio.
- El guion del jugador contiene entre 1 y 300 objetos `{ "x": 1, "y": 1, "noise": false, "damage": 0 }`. Empieza en el spawn del mapa; cada turno permite quedarse o avanzar una casilla ortogonal transitable. `damage` es un estímulo de prueba aplicado directamente al enemigo, no un ataque del motor. El jugador no puede ocupar la casilla del enemigo. No hay simulación de vida del jugador en este modo; se acumula daño recibido.
- El duelo es un cálculo determinista estacionario, limitado a 10.000 turnos: el jugador golpea primero; todos los ataques enemigos aciertan; no hay armadura, esquiva, curación ni distancias. El resultado no certifica el equilibrio real.

## Aceptación y límites

Usa el ejemplo del GDD de RC3 y un mapa del nivel `anden` con `vigia`, `guardian`, checkpoint, inicio y salida final. Vincula ambos al mismo GDD. Prueba que el vigía patrulla sin estímulos, detecta ruido dentro del radio, persigue al jugador visible y telegrafía el ataque. Repite con una pared y con una esquiva. Para el jefe inyecta daño suficiente para cruzar el umbral. Revisa las trazas. Integra el contrato exportado manualmente en tu motor y comprueba las animaciones, transiciones, hitboxes, rendimiento, comportamiento de múltiples enemigos y balance real. No se simulan físicas, llaves, puertas abiertas, combate grupal, navegación continua ni IA de un juego existente. No hay importación automática a motores. La GUI usa JSON y trazas textuales; no es un editor nodal ni un simulador animado.
