# VISUAL PROMPT ENGINE — 404 · 0.1.0 ALPHA

Módulo web aislado de GAME-STUDIO-404. No modifica TEAM-404, escritorio, instalador ni publicación. 100 descriptores de la imagen de referencia, traducciones ES/EN, 12 presets originales, filtros, avisos de combinaciones potencialmente contradictorias, borrador local, copiar y exportar TXT/JSON e importar JSON. El texto libre no se traduce automáticamente. Los descriptores son lenguaje natural, no comandos oficiales ni garantías técnicas.

## Ejecutar desde el checkout de esta rama

Desde la raíz: `python -m http.server 8765 --bind 127.0.0.1 --directory docs`. Abrir http://127.0.0.1:8765/visual-prompt-engine/ . No abrir index.html mediante file:// porque utiliza módulos ES. No requiere proveedor ni dependencias externas.

## QA

`node docs/visual-prompt-engine/test.mjs` y `node --check docs/visual-prompt-engine/app.mjs`. En esta entrega se ejecutaron 16 comprobaciones equivalentes sobre las funciones y datos en memoria antes de crear el commit; las pruebas Node desde checkout, navegador real, teclado, móvil, persistencia real, exportación e integración de escritorio siguen pendientes. No GOLD.

## Integración futura

Tras aceptar TEAM-404, añadir acceso desde Estudio multimedia, empaquetar los archivos con el instalador, verificar navegación y suite completa. Solo publicar tras revisión y autorización. Los JSON son borradores, no recursos generados ni evidencia de calidad.
