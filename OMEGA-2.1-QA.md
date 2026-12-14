# OMEGA-404 v2.1 — Quality Assurance Edition (fase inicial)

Este contrato complementa OMEGA v2.0 y no sustituye Quality Gate, Playtest, Factory, Publisher ni OMEGA Lab.
Conserva FIRST-PRINCIPLES, COMBINATORIAL, ADVERSARIAL, VERIFICATION, CAUSAL, BAYESIAN, SYSTEMS, OPTIMIZATION, METACOGNITION, EVIDENCE, ITERATIVE, COUNTERFACTUAL, UNCERTAINTY y RESILIENCE.
Añade QA-404, REGRESSION-404, INDEPENDENT-404 y RELEASE-404; refuerza EVIDENCE-404.

## Contrato de aceptación inicial

Cada candidato tiene commit Git de 40 caracteres y SHA-256 del build. El informe JSON schema 1 incluye commit, build_sha256, checks, known_issues y review.
Cada check tiene id, status y, si VERIFICADO, evidence (lista de objetos path y sha256). Los diez controles obligatorios son logic, gameplay, visual, regression, performance, stability, compatibility, security, licenses y release_review.
Estados: IMPLEMENTADO, VERIFICADO, FALLIDO, PENDIENTE, BLOQUEADO, NO APLICABLE. En este perfil conservador ningún control obligatorio admite excepción.
known_issues enumera incidencias con id, severity (critical/high/medium/low) y open booleano.
review identifica developer, tester, acceptor e independent booleano.
Las evidencias deben estar en un directorio dedicado de confianza, con rutas relativas, sin enlaces ni archivos vacíos. Máximo 16 MiB por archivo. Para vídeo o builds grandes aporta informes pequeños y referencias verificables.
No incluir credenciales, información privada ni logs sin revisar.

Ejecutar desde el código fuente:

    python omega_qa.py informe.json evidencias COMMIT_SHA BUILD_SHA256
    python -m unittest discover -s tests -p test_omega_qa.py -v

Salida 0 READY_FOR_REVIEW, 1 BLOCKED, 2 INVALID. El candidato esperado se obtiene independientemente del informe (commit y hash del artefacto real).
El validador comprueba estructura, coherencia declarada e integridad de archivos, no autentica autores, verifica la ejecución de pruebas ni calcula el hash del build por sí mismo. No ejecutar sobre directorios modificados concurrentemente o no confiables. Una declaración falsa puede pasar: la aceptación humana sigue siendo imprescindible.
Una prueba de fixture no es evidencia del videojuego.

## Política GOLD

Cero defectos críticos/graves conocidos abiertos, 100% de controles obligatorios ejecutados y superados, objetivos medibles de rendimiento/estabilidad definidos y satisfechos, compatibilidad real en plataformas declaradas, revisión visual y jugable, licencias y aceptación independiente. Si no es posible separar roles, declarar limitación y bloquear GOLD. No se publica automáticamente.

## Alcance de esta fase

Implementación inicial de contrato y CLI independiente, pruebas unitarias de regresión del propio contrato. No integra todavía el resultado en GUI, Quality Gate o Publisher; no ejecuta juegos, ni certifica proveedores, ni implementa comparador de regresión entre builds. El siguiente paso es integrar adaptadores y evidencias de ejecución reales, incluida la aceptación física Windows/Linux y los futuros proyectos Godot. No se modifica la versión de distribución ni se autoriza release.
