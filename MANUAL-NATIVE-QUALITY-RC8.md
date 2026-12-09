# OMEGA Intelligence & Quality Center — RC8

Motor nativo Rust → Auditoría estática Rust: huella de las fuentes y del lockfile, herramientas presentes, declaración de licencia y bloqueos. No ejecuta Cargo. El alcance coincide con source_digest del recolector Rust original; no certifica seguridad ni identidad del binario.

Ejecutar calidad Rust requiere autorización explícita y una carpeta de evidencia nueva fuera de la raíz del motor. Invoca el script local scripts/studio_quality.py con el Python del estudio y argumentos fijos. Cargo puede ejecutar código de dependencias y acceder a red: solo usa una instalación de confianza. Requiere Cargo.lock revisado. Conserva logs y verifica los once estados, códigos de salida, hashes de logs, identidad de fuente/lock e inventario de licencias. No cuenta etapas omitidas como PASS. No realiza por sí solo escaneo CVE ni auditoría legal. Los límites de lectura son conservadores; informes grandes se bloquean. Timeout de 600 s por etapa y 6500 s total; no garantiza finalizar descendientes. No se ejecutó el recolector Rust real en CI de GAME STUDIO.

Preparar tarea Codex Rust genera un PROMPT.md de revisión de regresiones, seguridad, rendimiento o release, ligado a la huella del motor. Abre una copia independiente revisada en Codex; el módulo no ejecuta Codex, no muta repositorios y no envía datos a proveedores. El flujo existente Agent Engine permanece intacto. Los benchmarks requieren hardware y datos reales.

Preparar evidencia Release Guard genera un JSON local versionado para intercambio manual (opcionalmente con un recibo del recolector validado). No conecta ni publica en RELEASE-GUARD-404: el repositorio no está accesible durante esta entrega. Las huellas detectan diferencias, no firman ni certifican procedencia. release_ready y native_verified siempre false. Revisa manualmente logs antes de compartir; pueden contener rutas u otros datos.

RC7: Windows omitía dos tests Linux y acceptance.py rechaza cualquier skip. RC8 usa fixtures PE/ELF según plataforma para ejecutar los tests sin cambiar ese criterio. No sustituye una prueba con binario real.

GOLD: Windows 11 y Mint físicos, editor y GPU, audio, mando, campaña completa, instalación limpia, licencias y vulnerabilidades, revisión de procedencia, Codex y Release Guard reales, benchmark reproducible y autorización humana. No fusionar por contar pruebas definidas.
