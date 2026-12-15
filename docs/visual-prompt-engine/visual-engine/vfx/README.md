# VFX LABORATORY — 404 v0.6 Alpha experimental

Rama dependiente de Sprite & GIF v0.5. No fusionar hasta aceptar candidatas previas.

Desde raíz del checkout: `python -m http.server 8765 --bind 127.0.0.1 --directory docs`. Abrir http://127.0.0.1:8765/visual-prompt-engine/visual-engine/vfx/ . No requiere npm para este laboratorio.

13 presets: lluvia, tormenta, niebla, ceniza, humo, chispas, salpicaduras estilizadas, luz pulsante, distorsión cósmica, portal, VHS, cordura y separación cromática estilizada. Ocho familias de dibujo Canvas 2D (variantes comparten renderizador). Controles de color, semilla, densidad, velocidad, intensidad, movimiento reducido. Vista previa geométrica de 640×360; reproducción manual hasta 30 s, pausa, búsqueda, PNG y preset JSON. La preferencia de movimiento reducido del sistema detiene la animación. No hay destellos abruptos programados; no constituye certificación de accesibilidad.

## Uso futuro en juegos web
Importar `drawVFX` de render.mjs y `preset`/ `validatePreset` de core.mjs. Tras dibujar el escenario, llamar a drawVFX(ctx, width, height, configuration, elapsedSeconds); el motor del juego decide cuándo dibujar y debe respetar preferencias de accesibilidad. Tiempo válido de 0 a 86400 s, dimensiones 1–4096, máximo 300 elementos, semilla uint32. El renderizador preserva el estado del contexto mediante save/restore. No modificar datos de la partida. No integra automáticamente ningún juego. Los efectos de distorsión y cromática son anillos/contornos decorativos, no shaders ni alteración de píxeles existentes. Tormenta es una variante de lluvia sin rayos. Salpicaduras son partículas estilizadas. PNG contiene el escenario de muestra, no capa transparente. Sin exportación GIF/VFX automática, audio, simulación física o conexión con Scene Composer.

## OMEGA QA
34 aserciones del modelo ejecutadas en V8 durante autoría; sintaxis cliente/render comprobada en V8. Node ESM y Chromium: workflow preparado; resultados pendientes. Smoke recorre 13 presets, verifica determinismo de fotograma, reproducción, movimiento reducido, descarga PNG/JSON, importación y rechazo. Rendimiento máximo, accesibilidad física, exactitud visual, integración con videojuegos y revisión independiente pendientes. Sin dependencias JS nuevas, sin proveedor de pago, sin GOLD ni publicación. No cambia main, TEAM, ART DEPARTMENT, instalador ni ramas anteriores.
