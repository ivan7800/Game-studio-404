# EVIDENCE-404 — fase 5

Almacén local de evidencias explícitas por proyecto, commit y huella de build. No ejecuta juegos ni sube datos. No modifica Publisher.
Usa directorios de confianza separados, fuera de repositorios públicos. Revisa logs y capturas para eliminar secretos y datos personales antes de copiarlos. No usar con escritores concurrentes ni orígenes no confiables.

    python omega_evidence.py capture RUTA_ALMACEN RUTA_PLAYTEST Demo COMMIT_SHA BUILD_SHA256 playtest report.json desktop.png
    python omega_evidence.py verify RUTA_BUNDLE --expected-manifest SHA256_MANIFIESTO
    python omega_evidence.py history RUTA_ALMACEN Demo COMMIT_SHA BUILD_SHA256

Sustituye los marcadores por valores reales. Captura requiere archivos explícitos en un solo nivel. Admite JSON, TXT, LOG, PNG, JPG, JPEG y WEBP. Máximo 80 archivos, 16 MiB por archivo y 128 MiB por paquete. No inspecciona el contenido ni autentica formato. El manifiesto registra ruta, tamaño, SHA-256, candidato, tipo y fecha UTC. Cada captura conserva un identificador nuevo; publicación local por renombrado de directorio temporal. No es un almacenamiento resistente a un atacante con acceso de escritura. Guarda el hash del manifiesto fuera del almacén, por un canal de confianza, para detectar reescrituras. SELF_CONSISTENT comprueba coherencia interna; REFERENCE_MATCH comprueba además coincidencia con el hash proporcionado. Ninguno certifica origen, ejecución o GOLD. El historial es por candidato exacto, no compara todos los commits ni verifica referencias externas.

Pruebas: python -m unittest discover -s tests -p test_omega_evidence.py -v

Incluye 14 casos unitarios; las imágenes de fixture no son capturas reales. Integración inicial CLI y empaquetado. Pendientes: enlace automático Playtest/Regression, interfaz gráfica, índice global, referencias CI autenticadas y política de retención. No hay firma ni cifrado. No se modifica la versión de distribución.
