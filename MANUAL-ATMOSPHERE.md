# Audio & Atmosphere Engine 404 — RC6

Diseño y simulación de audio, no un motor de reproducción. Todo se guarda en el directorio de datos de GAME-STUDIO-404, fuera del repositorio del juego. No se generan archivos de audio ni se consumen créditos automáticamente.

## Inicio rápido

1. Abre el escritorio, selecciona el videojuego y entra en **Audio & Atmosphere → Abrir Audio & Atmosphere**. El perfil JSON inicial describe una estación ficticia.
2. Define título, dirección sonora, duración del fundido y ganancias de los buses de música, ambiente y efectos. Edita las capas y los eventos; usa los ejemplos del directorio `examples/`.
3. Guarda una revisión. Para cada señal todavía sin recurso, crea un **Brief OhMyGame** por ID de señal. El brief contiene la huella de la revisión. Usa el flujo Creative Engine/MCP existente con un espacio de trabajo separado, modelo y costes comprobados, y autorización explícita. No se lanza generación desde este editor.
4. Importa los recursos obtenidos a revisión mediante Asset Studio, documentando procedencia y derechos. Consulta **Biblioteca audio** y pega el ID de recurso en `asset` de la capa/evento. Analiza WAV si corresponde. Una cabecera válida no acredita la reproducción de audio comprimido.
5. Si existe un mapa World Builder, vincula una revisión. En ese caso, indica coordenadas del oyente en todos los pasos. Usa coordenadas de tile válidas; entidades y fuentes se contrastan con el mapa. Si el mapa está vinculado a GDD, la carga comprueba también dicha referencia.
6. Valida y simula ganancias; revisa advertencias. Guarda una nueva revisión. Exporta JSON cuando todos los recursos estén referenciados. El export no copia el audio, ni incorpora código al motor, ni es un certificado QA. Conserva los archivos y derechos de la biblioteca para el traspaso manual.

## Contrato JSON

Perfil: `id`, `title`, `direction`, `fade_ms` (0–30000), `buses` (music, ambience, effects: enteros de 0 a 100), `layers`, `events`, `map` (null o referencia a revisión y SHA-256). Máximo 32 capas y 32 eventos; IDs únicos entre ambos. Cada capa incluye `id`, `bus` (music/ambience), `asset` (ID de biblioteca o null), `prompt`, `states` (exploration/tension/combat/boss), `gain` (0–100), `position` (null o x,y,radius en casillas; solo ambiente y mapa). Cada evento incluye `id`, `trigger` (ID de evento definido por el juego), `asset`, `prompt`, `gain`, `entity` (null para cualquier origen o ID exacto de entidad del mapa). Los eventos se reciben explícitamente; el simulador no se conecta al runtime de combate.

Pasos: lista de 1–1000 objetos `state`, `ms` (1–60000), `listener` (null sin mapa o [x,y] con mapa), `events` (lista de objetos `trigger`, `entity`). `silence` desactiva capas pero no inhibe eventos enviados explícitamente. Los disparadores repetidos en un paso se agrupan y cada señal coincide como máximo una vez. No se mantiene duración ni concurrencia de efectos entre pasos.

Ganancia nominal = gain/100 × bus/100. Para una fuente posicional se multiplica por max(0, 1−distancia Manhattan/radio). Cada cambio de objetivo inicia un fundido lineal desde el nivel actual; el informe muestra valores al final del paso. El sumatorio nominal es una advertencia, no una medida de saturación de señal PCM. No hay paneo, acústica, oclusión, reverb, latencia, mezcla de muestras ni automatización real de volumen.

## Análisis de audio

WAV PCM entero mono/estéreo, 8/16/24/32 bits, 8–192 kHz, máximo 10 min y 100 MiB. Se mide duración, pico de muestra y RMS en dBFS, número de muestras al límite digital y diferencia máxima de amplitud entre último y primer fotograma por canal. Silencio da null para dBFS. Una diferencia pequeña no garantiza bucle sin clic; muestras a escala completa no prueban clipping audible. No hay medición LUFS, true peak ni análisis de espectro. OGG, MP3 y FLAC: comprobación de cabecera y huella únicamente, con aviso de revisión. No se certifica que un archivo comprimido sea decodificable. Revisa escucha, licencias y derechos antes de publicar.

## CLI reproducible (Windows con entorno instalado)

```powershell
.\.venv\Scripts\python.exe atmosphere.py template
.\.venv\Scripts\python.exe atmosphere.py validate AFTERLIGHT-404 examples/atmosphere-profile.json
.\.venv\Scripts\python.exe atmosphere.py save AFTERLIGHT-404 examples/atmosphere-profile.json
.\.venv\Scripts\python.exe atmosphere.py list AFTERLIGHT-404
.\.venv\Scripts\python.exe atmosphere.py preview AFTERLIGHT-404 ID_REVISION examples/atmosphere-steps.json
.\.venv\Scripts\python.exe atmosphere.py brief AFTERLIGHT-404 ID_REVISION drone
.\.venv\Scripts\python.exe atmosphere.py analyze AFTERLIGHT-404 ID_RECURSO
.\.venv\Scripts\python.exe atmosphere.py export AFTERLIGHT-404 ID_REVISION_COMPLETA
```

Sustituye los IDs por los devueltos; en Linux usa `.venv/bin/python`. Los borradores pueden contener referencias null, pero la exportación los bloquea. Los hashes de los recursos se vuelven a verificar al cargar. Si un recurso de una revisión ha sido alterado o retirado, se rechaza la carga; conserva la biblioteca original. No sobrescribe exportaciones existentes. Para editar, guarda una nueva revisión con `--parent ID_REVISION`. La GUI utiliza operaciones sincrónicas para análisis y validación, que pueden tardar con archivos grandes; usa CLI para lotes.

## Aceptación real pendiente

Instalar y ejecutar en Windows 11; generar un recurso original mediante OhMyGame autorizado, importarlo y comprobar su escucha, integrarlo manualmente en un juego y comprobar que las transiciones, niveles de mezcla y latencia funcionan en altavoces y auriculares. Validar también Chromium, Codex, REA y GitHub reales conforme al manual de aceptación general. No tratar los resultados de simulación como pruebas de audio del juego.
