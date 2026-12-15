# VISUAL ENGINE-404 — v0.3 Alpha experimental

Extensión aislada del departamento artístico. PR #12 apilado sobre PR #11. No modifica TEAM-404, el instalador ni las páginas existentes. El vínculo de lectura con la biblia usa el validador del propio departamento; ninguna escritura en sus datos.

## Arranque local

Desde la raíz del checkout de esta rama:

```sh
cd docs/visual-prompt-engine/visual-engine
npm install --ignore-scripts
npm test
cd ../../..
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/ . Node y Python necesarios. Konva 10.13.0 exacto (MIT); instalación inicial requiere npm. Sin CDN ni proveedores; no publicar node_modules ni Pages. Lockfile e inspección de licencia instalada pendientes.

## Alcance v0.2

- Conserva capas, rectángulos, elipses, texto, transformación, visibilidad, bloqueo, inspector, JSON y PNG.
- Importación PNG local: cabecera, dimensiones 1–1024 por eje, máximo 1 MiB por archivo y 1,8 millones de caracteres base64 por escena; el navegador debe decodificar. No admite URL, SVG o vídeo. No es un editor de píxel individual ni parser completo de PNG/APNG.
- Cuadrícula de 4–64 píxeles con ajuste al mover/transformar; el inspector permite coordenadas manuales. Suavizado desactivado; guías y transformador excluidos del PNG.
- Plantillas geométricas de terror nocturno, HUD y profundidad por planos 2.5D; no son escenarios jugables ni arte final.
- Historial de 20 operaciones y guardado/carga explícito de un borrador local por ID artístico o nombre manual. No es copia integral del departamento; exportar JSON antes de borrar almacenamiento. No es sincronización entre pestañas; confirmar sobrescritura, mantener una pestaña de edición.
- Vínculo a projectId y revisión de biblia de solo lectura; avisa si la revisión no está vigente. No crea ni aprueba encargos, no certifica identidad, ni vincula evidencias. No hay integración automática con TEAM o SWARM.
- JSON v1 anterior compatible con valores predeterminados; no se deserializan nodos arbitrarios.

## QA y límites

32 aserciones del modelo ejecutadas en V8 sobre el código del commit en preparación (incluidas las 14 anteriores); análisis sintáctico del cliente en V8. Node ESM y navegador: workflow exclusivo preparado; resultados pendientes. Browser smoke comprueba capas, historial, cuadrícula, importación de PNG real, exportación PNG/JSON, guardado/recarga, rechazo de URL y plantilla. Pruebas de arrastre/transformación real, tacto, exactitud visual del PNG, vínculo con biblia real, cuotas, rendimiento máximo, Windows/Linux físicos e independencia pendientes. No GOLD, no merge, no release. No integración en la navegación general hasta aceptación.

## Animation Engine v0.3

Abrir animation.html desde el editor. Anime.js 4.2.2 local controla el reloj de reproducción (sin CDN); el modelo 404 interpola x, y, rotación y opacidad mediante claves validadas y easing. Presets aparición, pulso, deriva y temblor. Pistas múltiples por capa, duración 100–30000 ms, hasta 100 pistas y 16 claves por pista. Edición avanzada de claves en JSON; no editor gráfico de curvas aún. Reproducción, pausa, reinicio, bucle, desplazamiento temporal e importación/exportación de escena y animación JSON. Vista previa Canvas 2D aproximada, no renderer idéntico a Konva ni animación esquelética. No altera escena original ni escritura en datos artísticos. Sin vídeo, GIF ni exportador de runtime.

v0.2: workflow específico 49567935209 exitoso. v0.3: 18 aserciones nuevas de modelo ejecutadas en V8 durante autoría; sintaxis cliente comprobada en V8; regresión Node, npm audit e integración real de Anime.js en Chromium pendientes del nuevo workflow. Se añadió smoke de preset, seek, reproducción, exportación e importación. No afirmar que las nuevas pruebas han pasado. No lockfile todavía, no GOLD. Siguiente Motion Canvas tras aceptación.
