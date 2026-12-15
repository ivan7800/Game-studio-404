# VISUAL ENGINE-404 — Scene Composer 0.1 Alpha experimental

Extensión aislada de ART DIRECTION STUDIO v0.6, basada en eb73a31b460d2be7e5cd09fefa542df927768d2b. No cambia TEAM-404, el instalador, las páginas actuales, los datos de otros módulos ni workflows.

## Arranque local

Desde la raíz del checkout de esta rama:

```sh
cd docs/visual-prompt-engine/visual-engine
npm install --ignore-scripts
npm test
cd ../../..
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/ . Se requiere Node y Python; npm descarga Konva una vez. No usa CDN ni proveedores. Se propone Konva 10.13.0 exacto (MIT); instalación, lockfile, auditoría de dependencias y comprobación de ruta del bundle pendientes. No distribuir node_modules ni publicar en Pages. El servidor local no debe exponerse a Internet.

## Alcance

Composición 2D de rectángulos, elipses y texto con capas ordenables, selección, movimiento, transformación, visibilidad, bloqueo, inspector, historial de 50 operaciones, importación JSON validada y exportación JSON/PNG. Nombre del proyecto manual; no enlaza todavía con projectId/revision de la biblia ni registra evidencias. No hay persistencia automática. Los ejemplos no son arte aprobado. No exporta mapas jugables ni importa sprites todavía.

## Decisión de arquitectura

Mantener el editor visual en una subcarpeta separada; no sustituir Visual World Builder, Creative Canvas ni Animation Studio. Konva será el adaptador de edición; contrato JSON propio validado, nunca deserialización de nodos arbitrarios. Anime.js/Motion se evaluarán después de inventario de solapamiento, Motion Canvas como herramienta externa, gifenc como exportador adicional del Animation Studio existente. LUME, Two.js, Ola y Manim quedan experimentales; ninguna instalada aquí.

## OMEGA-404 v2.1 / QA

13 casos del modelo ejecutados en V8 durante la autoría, no Node ESM; suite Node con 14 aserciones preparada, no ejecutada. Interfaz, instalación npm, PNG real, transformación táctil/ratón, accesibilidad, regresión del PR #11, rendimiento (200 objetos), licencia efectiva y revisión independiente: PENDIENTE. Validar que el JSON malicioso/incorrecto se rechaza, el PNG carece de controles de edición, el bloqueo funciona, undo/redo conserva datos y el import no modifica otros espacios. No GOLD, no merge, no release, no autorización automática. Fase 1 parcial; no integración en la navegación general hasta aceptación.
