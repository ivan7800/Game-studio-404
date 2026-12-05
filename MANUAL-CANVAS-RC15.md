# Creative Canvas 404 — RC15

Tablero visual **local** por proyecto registrado. No necesita conexión a OhMyGame, Codex ni proveedor de pago. No sincroniza el canvas nativo de OhMyGame: vincula los planes RC14 y los recursos de la biblioteca local, incluidos los resultados MCP importados con RC12.

## Uso
1. Selecciona un proyecto en el dashboard, después **Creative Canvas → Abrir Creative Canvas 404**.
2. Pulsa **Nueva** y elige una categoría, título y notas. Se crea una tarjeta en un espacio libre del tablero. Arrastra para moverla; la posición se guarda al soltar.
3. Selecciona una tarjeta y pulsa **Editar** para cambiar título, notas y estado: idea, planificado, en revisión, listo para integrar. El estado es editorial, no equivale a aprobación de calidad, licencia ni release.
4. **Vincular recurso** lista recursos de integridad correcta del proyecto; **Vincular plan RC14** lista planes locales válidos. Una tarjeta mantiene una sola referencia; crea tarjetas relacionadas para representar varios recursos de un plan. Vincular guarda el identificador y SHA-256, sin duplicar archivos.
5. **Vista previa raster** muestra la imagen estática vinculada en el panel derecho. Para spritesheets animados, audio, vídeo o GLB, se mantienen los módulos específicos existentes; no hay reproductor o visor nuevo de esos formatos.
6. **Conectar** crea una relación dirigida y etiquetada desde la tarjeta seleccionada hasta otra. **Quitar conexión** elimina una relación saliente. **Eliminar** borra la tarjeta y sus conexiones, nunca el archivo fuente.
7. **Verificar** comprueba referencias locales: OK, MISSING, MISMATCH, NO_REFERENCE. No ejecuta generación ni revisión artística. **Exportar** guarda un snapshot JSON del tablero con informe de integridad y SHA-256. No contiene archivos binarios, no es una copia de seguridad de la biblioteca, no publica nada.

## Datos y concurrencia
- `GAME_STUDIO_HOME/creative/<proyecto>/canvas/board.json`, por defecto `~/GAME-STUDIO-404/creative/...`.
- 3000 × 2000 unidades de tablero, con desplazamiento horizontal y vertical. Hasta 200 tarjetas, 400 conexiones, 2 MB de JSON. No hay zoom, sincronización multiusuario ni historial de deshacer.
- Las modificaciones se guardan automáticamente mediante reemplazo atómico. La revisión evita sobrescribir cambios de otra ventana. Si hay conflicto, usa **Recargar** y repite la edición.
- Un cierre abrupto puede dejar `write.lock`: cierra los editores y verifica que no haya ningún escritor antes de retirar ese directorio vacío. No borres `board.json`.
- Las referencias no conceden derechos de uso ni son prueba de autenticidad. No se modifican los repositorios de los juegos ni se inicia ningún MCP desde el tablero.

## Pruebas
`python -m unittest discover -s tests -p test_creative_canvas.py -v`

Linux con Xvfb: `xvfb-run -a python tests/canvas_smoke.py`. Windows con escritorio: `python tests/canvas_smoke.py` (pendiente de ejecución real en Windows).
