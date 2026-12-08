# Engine Manager 404 — OMEGA 3.0 RC1 (candidata de integración)

Nuevo módulo opcional del escritorio. No cambia el motor web, los juegos registrados ni los formatos de mapas. No contiene ni descarga el código Rust ni sus binarios: usa una copia local de confianza de RUST ENGINE 404 STUDIO 1.0 RC1. La licencia del motor y la aceptación nativa siguen pendientes.

## Preparación manual en el directorio extraído de Rust Engine

Instala Rust y los requisitos de Bevy según su README. Revisa el código antes de ejecutar Cargo; la primera compilación descarga dependencias. Genera Cargo.lock si no existe, revisa y conserva ese archivo:

    cargo generate-lockfile
    cargo test --locked --no-default-features --lib
    cargo build --locked --release --no-default-features --example studio_bridge
    cargo build --locked --release

Los ejecutables esperados son target/release/examples/studio_bridge y target/release/rust-engine-404 (extensión .exe en Windows). No se invocan Cargo ni instaladores desde el módulo.

## Uso

1. Abre GAME STUDIO desde la rama candidata y selecciona Motor nativo Rust.
2. Selecciona la raíz del motor extraído. La ruta se guarda solo durante la sesión.
3. Diagnóstico Rust comprueba presencia de archivos, herramientas y manifiesto sin ejecutar binarios.
4. Conectar bridge Rust ejecuta capabilities con autorización y verifica el protocolo v1 y la versión.
5. Crear demo Rust o Crear THE LAST SIGNAL genera un JSON nuevo donde indiques. Conserva los assets del motor.
6. Validar proyecto Rust verifica esquema y referencias con assets de la raíz seleccionada. Validar juego exportado comprueba el manifiesto y sus recursos; no ejecuta el juego.
7. Abrir editor Rust inicia el editor en su propia ventana, con su workspace habitual. No abre automáticamente el JSON creado: el editor actual solo carga workspace/project.json. No sobrescribas ese archivo sin copia previa.

Las operaciones se ejecutan sin shell, con argumentos fijos, confirmación explícita y tiempo límite en el bridge. Solo se permite un editor lanzado desde la misma sesión de GAME STUDIO; no se detectan instancias externas. No es un sandbox: un binario de confianza tiene los permisos del usuario. No selecciones motores o directorios no confiables. No edites la instalación concurrentemente.

## Qué queda pendiente

Pruebas reales de Rust, editor 3D, conexión en Windows/Linux, conversión World Builder, gestión por proyecto, empaquetado desde GUI, distribución y licencia. PROTOCOL_OK solo verifica el contrato, no la identidad del ejecutable, la seguridad, la jugabilidad ni la aceptación GOLD. La integración web/PWA no ejecuta binarios nativos.
