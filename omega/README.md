# OMEGA / PLAYTEST + AGENT ARENA — fase 2

Piloto original, independiente de los juegos actuales. El tablero tiene una ruta garantizada, obstáculos reproducibles, acciones legales y límite de 20 turnos. El navegador y el ensayo Node usan exactamente el mismo motor. Expone la API de navegador `window.__GA__` v1 como base de adopción; no declara aprendizaje ni entrenamiento headless de Game-Anything. La compatibilidad completa con `ga verify` sigue pendiente.

## Ejecutar

Desde la raíz del código fuente, con Node 20+:

```bash
node omega/arena.mjs > omega-arena.json
python -m unittest discover -s tests -p test_omega_arena.py -v
python -m http.server 8765 --bind 127.0.0.1 --directory omega/pilot
```

Abre http://127.0.0.1:8765/game/ en tu navegador. Usa las flechas o botones; la URL acepta `?seed=123`. Detén el servidor con Ctrl+C. El informe local compara 64 semillas iguales para tres políticas (aleatoria, informada por BFS y espera). Registra acciones, victorias, derrotas, truncamientos, pasos y comprobación de repetición. No mide calidad artística, dificultad humana ni rendimiento gráfico; no aprueba publicar. La estrategia informada conoce los muros visibles, no usa la semilla. No es un modelo entrenado.

Siguiente aceptación: ejecutar Chromium sobre el piloto, contrastar resultados con el CLI real del proveedor y adaptar un juego 404 existente sin duplicar sus reglas. Los resultados del informe no se deben generalizar al resto del catálogo.

## Fase 3 / BUG-HUNTER

```bash
node omega/bug-hunter.mjs > omega-bugs.json
node omega/bug-hunter.mjs --replay 42 right right wait
python -m unittest discover -s tests -p test_omega_bug_hunter.py -v
```

Exploración acotada de estados alcanzables para ocho semillas: un modelo independiente comprueba acciones legales, límites, colisiones, turnos, resultados, restauración, copias de estado y repetición desde reset. La búsqueda comprueba que existe una victoria desde el inicio; perder por agotar turnos es válido. Un fallo conserva la semilla, fase y secuencia de acciones. El replay muestra estados o el rechazo de una acción; los fallos de snapshot requieren repetir además la fase indicada. Las pruebas adversariales insertan cuatro mutaciones deliberadas. `PASS_BOUNDED` significa solo que la exploración elegida terminó sin hallazgos; `INCONCLUSIVE` no es aprobado. No se exploran todas las historias equivalentes ni se certifican juegos externos. El CLI solo ejecuta el piloto incluido, no código de repositorios arbitrarios.

## Fase 4 / BALANCE-404

```bash
node omega/balance.mjs > omega-balance.json
python -m unittest discover -s tests -p test_omega_balance.py -v
```

Compara las mismas 192 partidas de la Arena (64 semillas, tres políticas) bajo cuatro presupuestos analíticos de movimientos: 8, 10, 14 y 20. No cambia el motor ni crea dificultades jugables. Una victoria posterior al límite analítico cuenta como no ganada dentro del presupuesto. Se registran victorias, percentiles de pasos entre victorias, margen disponible y ventaja emparejada de la estrategia informada sobre la aleatoria. Las alertas señalan referencia sin victorias, margen nulo, éxito aleatorio alto, victorias pasivas y muestras pequeñas. Los umbrales son heurísticos; no implican dificultad humana ni dominancia global. Se rechazan episodios incompletos, truncados, desordenados o sin repetición determinista. El analizador no autentica datos externos; el CLI genera su propia Arena. Solo cubre el piloto y exige revisión humana.

## Fase 5 / ART-DIRECTOR-404

Audita raster de cualquier proyecto clonado en el catálogo, sin ejecutar el juego. Reutiliza Pillow y el inventario Git existentes; no sustituye Asset Studio ni Animation.

```bash
python studio.py omega-art INNSMOUTH-404 > art-report.json
python studio.py omega-art INNSMOUTH-404 --profile perfil.json > art-report.json
python -m unittest discover -s tests -p test_art_director.py -v
```

Perfil opcional JSON (rutas exactas relativas al proyecto):

```json
{"schema":1,"assets":{"assets/player.png":{"width":256,"height":128,"columns":4,"rows":2,"max_colors":64,"allow_empty_cells":false}}}
```

Las reglas son decisiones explícitas del director artístico, no límites universales. Se inspeccionan PNG/JPEG/WebP/GIF versionados y no ignorados: dimensiones, formato real, decodificación, transparencia, colores RGBA visibles, cuadrículas declaradas, duplicados por bytes y por píxeles estáticos, fotogramas y duraciones. No se modifican recursos ni se siguen enlaces. Los límites de lectura y decodificación pueden dejar cobertura parcial; el JSON distingue los casos. Salida 1 si hay bloqueo/error, 2 si requiere revisión. Ejecuta sobre copias locales de confianza; Pillow es un decodificador, no un sandbox. No se inspeccionan SVG, modelos 3D ni composición en pantalla. El análisis técnico no otorga nota estética ni aprueba publicación; la revisión visual humana y el harness externo Game-Anything siguen siendo independientes. No se ha ejecutado todavía ga art-check sobre un juego propio.

## Fase 6 / OPENGAME-404

Proveedor externo [OpenGame](https://github.com/nexu-io/opengame), Apache-2.0 para el repositorio; no implica licencia comercial de cada plantilla o recurso. Revisión fijada `cf3a6ae1fc18a98c5fb8b9c5a4249e321d156c14`. No se copia ni instala automáticamente. Consulta su guía de instalación en esa revisión, revisa dependencias, licencias y código y utiliza un entorno desechable sin credenciales. Necesita Git, Git LFS, npm y Node 22.18+ (upstream CI: 26.11.1). Checkout detached, sin cambios. Mantén un workspace absoluto independiente de Git y de los datos 404. La configuración de MCP no modifica tus clientes ni instala skills.

```bash
python studio.py omega-opengame catalogue /ruta/opengame --query horror
python studio.py omega-opengame config /ruta/opengame /ruta/workspace
python studio.py omega-opengame discover /ruta/opengame /ruta/workspace --trust-execution
python -m unittest discover -s tests -p test_opengame_bridge.py -v
```

El catálogo consulta el manifiesto local de bundles bajo demanda (ID, tamaño y SHA256 declarado); filtra por ID, no por género. No descarga archivos ni verifica sus bytes/licencias. Config genera JSON estilo mcpServers; incorpora rutas absolutas y deshabilita actualización automática y telemetría mediante variables. Adaptar al formato de Codex si se usa. Discovery requiere autorización, ejecuta el MCP local y solo llama opendesign_discover con target workspace. Revisa identidad y contenido devuelto; una respuesta no prueba que exista un juego completo. El kernel v2 es el predeterminado upstream. La creación, remix, generación multimedia, simulación y publicación se dejan al flujo oficial del proveedor y no se ejecutan desde el puente. No se ha validado aún el proveedor real en ejecución ni sus plantillas con Chromium. No se otorga acceso a credenciales ni se instala en el EXE RC29.

## Fase 7 / LEANREA-404

Inspirado en [LeanREA](https://github.com/aicodeking/leanrea), revisión `09ba4aa0217f82cd880f855a60b877f59f39b22b`, MIT. El upstream es un skill de ingeniería inversa, no un compresor universal de tokens. Adaptamos sus principios de inventario barato y lectura focalizada a repositorios 404, sin copiar el skill, instalar MCP ni cambiar Codex global.

```bash
python studio.py omega-lean plan INNSMOUTH-404 ID_TAREA --term combat --term save --limit 30
python studio.py omega-lean slice INNSMOUTH-404 src/combat.js 20 60
python -m unittest discover -s tests -p test_lean_context.py -v
```

Plan requiere una tarea previamente aprobada (o en progreso/revisión) y checkout limpio, con mismo commit. Devuelve rutas candidatas, tamaños, coincidencias y huella del prompt aprobado; no su contenido. Ranking por nombre, no análisis semántico ni búsqueda de código. Slice es explícito, lee un blob Git del commit, hasta 100 líneas y 12 KB de texto, rechaza binarios, rutas sensibles, enlaces Git, archivos grandes y coincidencias con los patrones de secretos existentes. El escaneo no garantiza ausencia de secretos; revisa localmente antes de compartir. Ambos comandos son locales y no ejecutan el juego, no modifican tareas, no llaman a Codex ni envían código a terceros. No se ha medido ahorro de tokens, coste o tiempo; el benchmark del upstream no es transferible directamente a nuestro flujo. La integración con el runner automático y la interfaz es posterior.

## Fase 8 / OMEGA Lab de escritorio

Desde el código fuente ejecuta `python studio.py gui`. En Inteligencia y calidad aparece OMEGA Lab con 12 acciones conectadas a operaciones existentes. Arena, Bug Hunter y Balance ejecutan el piloto incluido mediante Node (no el proyecto seleccionado) y muestran resumen e informe JSON real en el panel de resultados, que permite copiarlo. Arte audita el proyecto seleccionado, con perfil opcional; Game-Anything importa un informe o ejecuta el harness autorizado en Linux/WSL; OpenGame consulta catálogo, genera configuración y descubre MCP autorizado; Lean prepara contexto o extrae líneas de una tarea/proyecto. Los cuadros de diálogo no ejecutan generaciones ni publican. Las operaciones largas usan la cola de trabajo existente. Tema de resultados permite Océano, Amatista y Grafito durante la sesión; no cambia el tema global ni guarda preferencias. La interfaz mantiene los 17 módulos anteriores. No se modifica la versión ni el instalador RC29. Falta validar la apariencia físicamente en Windows, empaquetar los módulos Node y realizar la aceptación real de proveedores. Los informes piloto no califican el proyecto activo.


## GAMEDEV-OMEGA-404

Nuevo [marco de producción y aceptación](gamedev/README.md) con CLI de declaraciones por fase, commit y evidencia. Complementario a Factory; no certifica ni publica juegos.
