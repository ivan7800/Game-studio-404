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
