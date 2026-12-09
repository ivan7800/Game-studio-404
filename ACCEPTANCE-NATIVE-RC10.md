# OMEGA 3.0 RC10 — Final Acceptance (candidata, no GOLD)

## Evidencias revisadas
- RC9 commit fd17b25036af784037b19c44cf5b3e1b1b86f8fa. Quality push Ubuntu PASS, Windows 682/683, 1 error, 0 skips; instalador candidato PASS. Log completo del artefacto acceptance-windows-2022 (run 48256490497, artefacto 16260533534): test_native_components.NativeComponentTests.test_no_auto_execution; platform.system -> uname -> win32_ver -> _syscmd_ver recibe MagicMock al interceptar subprocess.run. RC10 elimina esa invocación del diagnóstico y prueba también Popen. No se relaja aceptación.
- ZIP Rust Studio RC1: SHA-256 0fc1fedbf3f6d074978b5ce3802bd20a0d4524688062fcf4c2e38198660df8b9, 110 archivos. Revisión del contrato de bridge, modelos, texturas, IA, narrativa, ambiente, terror y recolector. Los 8 tests Python de scripts/test_studio_quality.py pasaron localmente; el recolector real produjo blocked (Cargo ausente, Cargo.lock ausente), sin etapas. Identidad de fuentes 2786d1d26f05b24b336cf0af7a7ad76c9dafdb5b71e24ada6fcaaf2d968cecbb. No se ejecutó código Rust.
- RC10 alinea los nombres de recursos de exportación con Rust (1–64 caracteres ASCII alfanuméricos, guion y subrayado).

## Ejecutar aceptación real en tu equipo (Windows/Linux)
Instala requisitos según README Rust. Desde el estudio selecciona Rust Engine, genera Cargo.lock solo si falta y revisa sus dependencias. Compila Release con RC7 y ejecuta calidad con RC8. No uses instalaciones desconocidas. A continuación Motor nativo Rust → Aceptación nativa RC10. Alternativa CLI desde el directorio de GAME STUDIO:

    python native_acceptance.py --engine "RUTA-RUST" --output "CARPETA-EXTERNA-EXISTENTE" --trust-engine

35 casos: handshake real, demo de 3 escenas, showcase de 5, nueve mundos, 18 escenarios Horror, variante material, diálogo, rechazo schema inválido y exportación/validación/huellas de escena sin audio y campaña con audio. Se para al primer fallo, conserva informe y archivos, no altera fuentes ni lockfile y no ejecuta el juego. El informe verifica identidad antes/después, no prueba procedencia ni firma. Reserva espacio para dos copias del ejecutable. Ejecuta solo binarios locales de confianza. Las pruebas unittest de RC10 simulan el bridge; solo ejecutar el comando anterior con Rust compilado proporciona evidencia del bridge real.

## Criterios de liberación (todos pendientes de evidencia RC10)
| Puerta | Criterio |
|---|---|
| G01 | CI Windows y Ubuntu completos, sin skips/errors/failures |
| G02 | Instalador candidato probado en Windows 11 y Linux Mint, con conservación de datos |
| G03 | Cargo.lock revisado, tests Rust y compilación Release en ambas plataformas |
| G04 | 35/35 aceptación real RC10 y recolector nativo completo en ambas plataformas |
| G05 | Editor, GUI y todos los nuevos módulos probados con teclado/mando/audio/GPU física |
| G06 | THE LAST SIGNAL completa y juegos exportados ejecutados en máquinas limpias |
| G07 | Seguridad, CVE, licencias del motor/recursos/dependencias y procedencia revisadas |
| G08 | Codex real, Release Guard externo y benchmark físico documentados |
| G09 | Revisión PR, autorización humana y publicación candidata versionada |
| G10 | GOLD solo tras aceptación integral, no por el número de pruebas Python |

No se ha cambiado el versionado de producción, no se distribuye Rust ni se fusiona el PR sin aceptación. El motor web y los proyectos existentes se conservan. Los informes locales no sustituyen evidencia de hardware, revisión humana ni licencias.
