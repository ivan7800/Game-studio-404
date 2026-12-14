# RELEASE-GUARD-404 — fase 6

Preflight local de solo lectura para juegos web. Reutiliza Publisher, QA, EVIDENCE y REGRESSION. No fusiona el repositorio externo RELEASE-GUARD-404, no ejecuta push ni publica Pages.

    python omega_release_guard.py PROYECTO CARPETA VERSION BUNDLE HASH_MANIFIESTO QUALITY_ID PLAYTEST_ID

Selecciona main local limpio y un build web existente. Los informes Quality y Playtest de Publisher deben pasar sus controles previos y de frescura. Bundle de tipo acceptance, anclado mediante SHA-256 de manifiesto guardado de forma independiente, debe incluir qa.json (contrato omega_qa con campo project adicional), baseline.json y candidate.json (reportes originales de escenarios equivalentes), además de todos los archivos de evidencia citados. El candidato actual se obtiene de Git y del snapshot web, no del informe. Se requiere una versión anterior con commit y build distintos y ambos escenarios superados. Conserva informes completos y revisa autenticidad, procedencia, entorno y alcance de cada prueba.

Versiones X.Y.Z-alpha.N, X.Y.Z-beta.N, X.Y.Z-rc.N o X.Y.Z (solicitud GOLD). La clasificación es solicitada, no otorgada. Todas comparten el perfil conservador de aceptación en esta fase. BLOCKED si QA o regresión no superan; INVALID si no se puede validar la entrada o controles previos; READY_FOR_HUMAN_REVIEW si pasa el preflight. Salida 0/1/2 respectivamente para revisión/bloqueo/inválido. Nunca se emite autorización ni GOLD certificado.

Limitaciones: solo web, no hay comprobación de binarios Godot, CI remoto autenticado ni despliegue. Los roles y resultados siguen siendo declaraciones locales; no se acredita autenticidad o independencia real. La operación es voluntaria por CLI: los caminos existentes Publisher y Factory no llaman aún a este módulo y no quedan bloqueados por él. No presentar esto como puerta obligatoria hasta integrar todos los puntos de publicación, migrar la interfaz y validar regresión. Ningún cambio a las reglas actuales de push. Las pruebas son fixtures, no pruebas de un juego comercial.

    python -m unittest discover -s tests -p test_omega_release_guard.py -v
