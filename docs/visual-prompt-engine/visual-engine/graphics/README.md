# ADVANCED GRAPHICS LAB — 404 v0.7 Alpha

Laboratorio vectorial aislado, dependiente de VFX v0.6. Desde la raíz:

```sh
cd docs/visual-prompt-engine/visual-engine/graphics
npm install --ignore-scripts
npm test
cd ../../../..
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/graphics/ .

Two.js 0.8.24 fijado para render SVG local. Tres familias procedurales: sellos rituales, radares decorativos y redes de anomalías; semilla, nodos 3–24, anillos 1–6, giro y colores configurables. JSON validado y SVG generado por el renderizador, sin importar SVG externo. No crea mapas jugables ni recursos aprobados. No persiste automáticamente.

## Decisiones de arquitectura

- Two.js: adoptado experimentalmente por salida SVG editable, complementaria a Konva y Canvas. https://two.js.org/
- LUME: diferido; no sustituir Godot/Three.js ni incorporar un segundo motor 3D sin caso piloto, benchmark y auditoría de dependencias. https://github.com/lume/lume
- Ola: diferido; Anime.js cubre el reloj de animación actual. Solo evaluar si hay requisito medido de interpolación continua hacia objetivos cambiantes. https://github.com/franciscop/ola
- Manim: diferido como herramienta Python externa para secuencias matemáticas, no dependencia del estudio web. Evaluar entorno aislado y render reproducible cuando exista un encargo. https://docs.manim.community/

## QA

17 aserciones del modelo ejecutadas en V8 durante autoría; sintaxis cliente comprobada en V8. Node, npm audit, instalación real y Chromium preparados; resultados pendientes. Smoke verifica las tres familias, número de primitivas, exportación SVG parseable, JSON y rechazo de parámetros fuera de rango. Lockfile, licencia instalada, revisión visual, compatibilidad física y rendimiento pendientes. No se ha instalado LUME, Ola ni Manim. No GOLD ni publicación.

Siguiente: integración de navegación, inventario de activos y contratos de proyecto en ART DEPARTMENT, con regresión conjunta. No fusionar antes de aceptación de las ramas precedentes. No cambia main, TEAM, ART DEPARTMENT ni instalador.
