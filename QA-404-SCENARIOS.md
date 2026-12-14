# QA-404 — escenarios reproducibles en juegos web (fase 3)

Reutiliza el Playtest existente y su servidor local de archivos autorizados, bloqueo de conexiones externas, huella web y verificación final de commit y checkout. No es sandbox; ejecutar únicamente juegos propios revisados en un entorno de confianza, preferiblemente desechable y sin secretos. No ejecutar proyectos externos automáticamente.

Desde la raíz del código fuente, con dependencias y Chromium instalados:

    python qa_scenarios.py NOMBRE_PROYECTO escenario.json --folder dist --trust-game --performance-ms 2000

El juego debe estar en el catálogo local (directorio projects de GAME-STUDIO). Selecciona "." si el juego se sirve desde su raíz versionada. El archivo JSON define un escenario concreto del juego, por ejemplo:

    {"schema":1,"name":"menu-movement","steps":[{"action":"click","selector":"#start"},{"action":"hold","key":"w","ms":500},{"action":"text","selector":"#qa-state","expected":"moved"},{"action":"capture"}]}

Los selectores son ejemplos: deben adaptarse al juego real. Para canvas/3D es necesario instrumentar un contrato QA fiable y visible en DOM; no se puede inferir movimiento o colisiones de una pulsación exitosa. Acciones: press, hold, click, wait, visible, hidden, text (igualdad Playwright normalizada), capture. No se permite evaluar scripts arbitrarios. Máximo 40 pasos; timeout por aserción 3 s, presupuesto aproximado 120 s comprobado entre pasos. Al fallar, los posteriores quedan NOT_RUN. Una aserción es obligatoria. Capturas por pasos y final en el directorio de Playtest, hash de escenario y capturas intermedias, commit, huella de build y errores. La muestra de cadencia RAF es opcional, no FPS real.

PASS_SCENARIO significa solo que las aserciones declaradas pasaron sin errores detectados y la identidad final coincidió; FAIL indica fallo de escenario o errores de página; INCONCLUSIVE señala cambios de candidato o conexiones bloqueadas; ERROR indica problemas de ejecución. No equivale a GOLD, no se integra aún en Publisher ni convierte resultados en VERIFICADO automáticamente. Un selector visible no demuestra jugabilidad completa.

Pruebas: python -m unittest discover -s tests -p test_qa_scenarios.py -v

Incluye seis pruebas de contrato y dos de navegador con fixture local. No prueba aún un título 404 concreto. Pendientes: contrato semántico por juego (posición, colisiones, guardados, objetivos), adaptador Godot, mando físico y revisión visual humana. No se modifica la versión del instalador en esta fase.
