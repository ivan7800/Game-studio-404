# CINEMATIC STUDIO — 404 · v0.4 experimental

Rama de desarrollo separada de v0.3. No fusionar hasta aceptar la versión base.

Desde raíz del repositorio: `python -m http.server 8765 --bind 127.0.0.1 --directory docs`. Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/cinematic/ .

Editor local de intertítulos y storyboard: 1–40 planos, 0,5–15 s por plano, hasta 120 s total; título, subtítulo, notas, colores, orden, corte/fundido a negro, vista previa aproximada Canvas, exportación/importación JSON. Los ejemplos no son arte aprobado. No persiste automáticamente ni modifica datos del departamento.

## Traspaso Motion Canvas

Exportar cinematic.tsx. En un proyecto Motion Canvas 3 externo creado conforme a https://motioncanvas.io/docs/quickstart/ , copiar a src/scenes/cinematic.tsx, importarlo como escena en el proyecto (con el sufijo ?scene según el scaffold), configurar 1920 × 1080 y abrir el editor. El archivo incluye títulos, fondos y duraciones como datos JSON, y usa makeScene2D, Rect, Txt y waitFor. No instala ni ejecuta Motion Canvas, no exporta vídeo, no integra imágenes, audio o animaciones del Scene Composer. Compilación y render del TSX pendientes; la vista previa web no certifica equivalencia visual.

## QA

23 aserciones del modelo ejecutadas en V8 durante la autoría. Pruebas Node y Chromium preparadas; resultados pendientes. Render Motion Canvas, revisión de fuentes/licencias, rendimiento, integración y aceptación independiente pendientes. Sin GOLD, release ni merge. No modifica main, TEAM-404, PR #11, PR #12 ni instalador.
