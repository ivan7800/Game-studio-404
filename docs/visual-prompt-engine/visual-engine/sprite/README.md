# SPRITE & GIF STUDIO — 404 v0.5 Alpha

Complemento de exportación, no sustituto de Animation Studio. Reutiliza frames() de production-core.mjs; no altera su inspección, evidencias ni aprobaciones. Rama dependiente de Cinematic Studio v0.4.

Desde la raíz del checkout:

```sh
cd docs/visual-prompt-engine/visual-engine/sprite
npm install --ignore-scripts
npm test
cd ../../../..
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/sprite/ .

PNG estático local hasta 1024 × 1024 y 16 MiB, máximo 128 celdas, 1–30 FPS solicitados, escala entera 1–4, máximo 16 millones de píxeles acumulados. GIF usa tiempos cuantizados a centésimas de segundo; la velocidad efectiva puede diferir. Fondo opaco explícito; no exporta transparencia. Paleta cuantizada de hasta 256 colores por fotograma. Repetición infinita o una reproducción. Recibo JSON con SHA-256 del PNG original y GIF, configuración y estado BORRADOR_NO_APROBADO. No registra evidencias automáticamente, no sincroniza ni publica.

gifenc 1.0.3 fijado como dependencia local; instalación, ruta de bundle, auditoría, lockfile y licencia efectiva pendientes de comprobación. 15 aserciones de modelo ejecutadas en V8 durante autoría, con codificador simulado; sintaxis cliente comprobada en V8 adaptando importación superior. CI Node y Chromium/Pillow preparado para verificar GIF real con ocho fotogramas, colores, dimensiones, retardos, bucle y hashes. Resultados pendientes. Pruebas de límites máximos, transparencia compuesta, reproducción única, revisión visual e independencia pendientes.

No modifica main, TEAM-404, ART DEPARTMENT, las ramas anteriores ni instalador. No GOLD ni publicación.
