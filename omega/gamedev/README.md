# GAMEDEV-OMEGA-404 · Production Framework 1.0 (candidata)

Capa de dirección y aceptación para GAME-STUDIO-404. Complementa Factory, Director, Agent Engine, Quality Gate, Playtest y OMEGA Lab; no sustituye sus contratos ni los integra automáticamente. RUST-ENGINE-404 será un proveedor de runtime cuando exista un contrato versionado y verificado. SWARM aporta candidatos a revisión, no permisos de publicación.

## Uso

Node 20+ (22 recomendado). Desde la raíz:

```bash
node omega/gamedev/gate.mjs --self-test
node omega/gamedev/gate.mjs MI-PROYECTO.json
```

Copia example.json, fija SHA real de 40 caracteres, proyecto y plataformas. Consulta stages y weights en gate.mjs. Añade evidencia por ID exacto con kind human/automated según la política, result pass/fail/pending, commit igual al candidato, artifact (ruta local o referencia a informe/captura), reviewer (persona o ejecutor identificado). Cada revisión documenta alcance y limitaciones. Para pruebas físicas, registra dispositivo, versión, configuración, duración, pasos, resultados y todas las plataformas declaradas. Nunca añadas secretos ni datos de terceros al manifiesto. El CLI no abre los artefactos, ni autentica revisores ni descubre bugs: revisa las declaraciones, no la veracidad. Mantén artefactos originales y hashes junto al manifiesto; valida build, licencias y SHA mediante Factory antes de publicar. Un cambio de commit exige revisar y registrar evidencia vigente; no copiar pases sin comprobar equivalencia.

## Ciclo de vida y responsables

| Fase | Entregable y salida |
|---|---|
| Concept | Director: GDD breve, identidad, límites, bucle central |
| Prototype | Ingeniería: bucle jugable y pruebas de entrada |
| Vertical slice | Diseño/arte/audio: muestra representativa; onboarding y game feel probados por una persona |
| Alpha | Ingeniería: sistemas conectados, pruebas de integración |
| Beta | Narrativa/QA: campaña o sesión completa, persistencia, equilibrio |
| Polish | UX/arte/audio: controles accesibles, rendimiento objetivo, coherencia audiovisual |
| RC | QA/seguridad: regresión, plataformas físicas, licencias, triaje, build vinculado al commit |
| GOLD | Director y propietario: aceptación final humana y autorización explícita |

Las fases son acumulativas. Los controles de persistencia y campaña se interpretan según género: documentar el ciclo real y verificar el comportamiento de guardado o la ausencia intencional de persistencia; no marcar aprobado sin evidencia. No se declaran exclusiones automáticamente. Para proyectos existentes, empezar por el primer punto débil y reunir evidencia retrospectiva verificable. No rehacer motores que funcionan.

## Calidad

11 áreas ponderadas: game feel 20, arte 12, mecánicas 12, estabilidad 10, narrativa 10, audio 8, rendimiento 8, accesibilidad 7, progresión 6, originalidad 4, seguridad/licencias 3. GOLD exige todas las valoraciones humanas (score 0–10, artifact, reviewer, commit), media >=9 y cada área >=7. Escala: 0 ausente, 3 inservible, 5 funcional con defectos visibles, 7 sólido, 9 excelente demostrado, 10 excepcional contrastado. No inventar puntuaciones ni convertir CI en nota estética. Críticos y altos abiertos bloquean cualquier objetivo, aunque la media sea alta. Issues: id, summary, severity (critical/high/medium/low), status (open/resolved); para resueltos, resolution y commit actual. Una lista vacía no demuestra ausencia de fallos: exige triaje documentado.

Salida 0 DECLARED_GATE_PASS, 1 BLOCKED, 2 INVALID/error. El estado no es GOLD certificado, ni permite publicar automáticamente. No ejecuta comandos de usuario, red, proveedores de pago, ni operaciones Git. El manifiesto de ejemplo tiene SHA deliberadamente inválido y no contiene evidencias ficticias.

## Piloto propuesto: ZOMBIE-404

Primero reproducir movimiento irregular con vídeo y registro de frame time. Medir salto de posición, interpolación y colisiones con semillas y pasos reproducibles. Después, tutorial que enseñe movimiento, ataque, supervivencia y objetivo inicial mediante acciones; probar primera sesión sin explicación externa. Solo entonces mejorar hordas, ojos, audio y noche. No afirmar que los fallos siguen presentes hasta reproducirlos. Una partida humana real debe contrastar controles, progresión, dificultad, frustración y diversión.

## Integración posterior

1. Adapter de Factory: exportar evidencia real con SHA, ruta y cobertura; invalidar con nuevo candidato.
2. OMEGA Lab: abrir manifest y mostrar bloqueos sin autorizar publicación.
3. Rust: definir contrato runtime (input, timestep, render, audio, guardado y métricas), fijar versión y ejecutar pruebas de compatibilidad; no migración masiva.
4. Piloto ZOMBIE-404, luego aplicar a proyectos restantes por prioridad y riesgo.

Este módulo CLI no cambia el escritorio, instalador ni los videojuegos. Los tests sintéticos comprueban reglas, no validan calidad de ningún juego.
