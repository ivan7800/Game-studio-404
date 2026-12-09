# RC11 — Hardening & Distribution (no GOLD)

## Referencia verificada RC10
Commit 1bfbc6966435f90ba9dbe5c208b38540e2f77141. Quality push 48257812508: Windows 691/691, Ubuntu 691/691, sin errores ni skips. Quality PR 48257821168 e instalador candidato 48257821118: success. Artefacto 16262060533: SHA-256 ZIP 658324321de5ec933701cfcd271ce2af7d3046179d5185a2129ca85642b8a034. Etiqueta interna 2.0.0-rc.1, sin firma. El artefacto corresponde a RC10, no a RC11.

## Correcciones
El exportador Python comprueba rutas regulares no enlazadas, límites por tipo de recurso, colisiones de nombres y el contenido exacto de PLAY.bat/PLAY.sh del código fuente Rust Studio RC1 antes de ejecutar validate-game. Exige el alcance declarado schema_and_referenced_assets_only y playthrough_verified=false. Después compara la lista declarada por el bridge con la lista real. Los recursos de la nueva exportación se contrastan con sus originales mediante SHA-256. No se ejecutan los lanzadores. Estas comprobaciones son locales y no constituyen una firma, sandbox o protección contra modificaciones concurrentes; utiliza directorios de confianza. Un exportador futuro con lanzadores distintos necesita revisar el contrato explícitamente.

## Prueba física, Windows 11 / Linux Mint
1. Conserva una copia de tus proyectos y configuración fuera del directorio de instalación. Instala la candidata RC10 ya verificada o la futura candidata RC11 cuando su CI termine; no confundas versiones internas. Prueba primero en un equipo o VM de prueba. Verifica huellas y procedencia; no desactives protecciones del sistema.
2. En Motor nativo Rust, instala desde ZIP local exacto RUST-ENGINE-404-v1.0.0-Studio-RC1.zip (SHA-256 0fc1fedbf3f6d074978b5ce3802bd20a0d4524688062fcf4c2e38198660df8b9) o selecciona su raíz extraída. El motor es opcional, no está en el instalador.
3. Instala Rust/Cargo y requisitos Bevy según README del motor. Genera Cargo.lock si no existe; revisa y guarda la huella y dependencias. Registra la nueva revisión. Compila Release, guarda report.json y logs. No uses --locked sin lock válido.
4. Ejecuta calidad Rust RC8 y Aceptación nativa RC10: 35 casos reales. Conserva informes completos. Prueba GUI, mando, audio, guardado/recuperación y campaña THE LAST SIGNAL de principio a fin.
5. Exporta escena y campaña a carpetas nuevas. Verifica paquete antes de jugar, tras copiar a equipo limpio, y prueba arranque sin Cargo. Registra SO, GPU, drivers, FPS, RAM, tiempos de cuadro, fallos y pasos de reproducción.
6. Revisa licencias del código/recursos/dependencias, vulnerabilidades y procedencia. No redistribuyas Rust ni sus juegos hasta resolver derechos; no hay firma digital. Codex y Release Guard real pendientes.

No se eleva la versión oficial ni se fusiona el PR en esta fase. La candidata RC11 debe superar CI propio. El entorno de revisión carece de Cargo, rustc y lockfile original. No se ha ejecutado ningún binario Rust aquí. No se cuentan fixtures de Python como evidencia de jugabilidad.
