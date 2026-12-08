# Unified World Builder 404 — OMEGA 3.0 RC3

En Diseño de mundos → Abrir Visual World Builder, los controles anteriores continúan intactos. Probar borrador sigue siendo el motor web 2D; Vista 3D / Exportar Rust abre una ventana estática isométrica del mismo borrador. No requiere Rust ni navegador para la vista. No es un editor 3D completo ni un render de Bevy; las cajas se ordenan con un algoritmo de pintor aproximado y pueden ocultarse parcialmente.

Kit modular de salas crea dos, tres o cuatro habitaciones conectadas por pasos de dos casillas, en tres estilos geométricos (archivo, búnker, mazmorra). Conserva el esquema mapa v1 y el historial de deshacer; no altera revisiones guardadas. Si hay GDD vinculado, se debe desvincular expresamente antes de sustituir el borrador.

En la vista 3D se puede escoger una altura de paredes de 2,5 a 6 unidades (predeterminada 3); suelo y posiciones se mantienen. Aceptar adaptaciones RC2 permite las conversiones explícitas descritas en el manual RC2. Los bloqueos de RC2 se mantienen. Vista y exportación usan el mismo snapshot y convertidor; el JSON se crea en una ruta nueva, sin sobrescribir. La altura es una opción de exportación, no un campo del mapa v1. Se conserva solo en el JSON Rust exportado.

Valida posteriormente el proyecto mediante Engine Manager / bridge Rust. El editor nativo todavía no dispone de un argumento de carga directa desde una ruta externa; no se copia automáticamente a workspace/project.json. No se modifican binarios, instalador publicado ni proyectos Git. Comprobaciones ortogonales y AABB estáticas no son prueba de colisión, navegación ni jugabilidad en el runtime.
