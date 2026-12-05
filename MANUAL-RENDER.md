# Visual Render Engine 404 — RC8

El exportador Runtime incluye `render.js` y `atlas.png`. No cambia las reglas del motor por turnos. El atlas original procedural, bajo la licencia MIT del estudio, contiene 11 columnas de recursos de 32 × 32 y ocho filas (dos paletas, cuatro fotogramas). `python make_atlas.py` permite regenerarlo de manera determinista. Los suelos y muros tienen variantes por coordenada; el agua y las criaturas animan a intervalos de 180 ms. No son animaciones direccionales ni animaciones específicas de ataque. Las paletas se asignan por un hash estable del identificador de nivel; no todos los niveles tienen necesariamente paletas distintas.

El renderizador utiliza Canvas 2D, sprites importados con prioridad sobre el atlas, orden por coordenada Y, sombras de contacto, luz ambiental radial, partículas acotadas (máximo 96 por efecto acumulado, 24 ambientales), avisos de ataque y fundido entre niveles. No modifica colisiones, visibilidad lógica, posiciones ni estadísticas. Los interruptores Presentación permiten desactivar iluminación y movimiento. Al inicio se respeta la preferencia del sistema de movimiento reducido. No se usa un atlas de sprites personalizados animados: los recursos importados siguen siendo PNG estáticos. No hay parallax real, sombras proyectadas ni interpolación física.

## Uso

En Game Runtime, genera una demo o exporta un proyecto con la configuración habitual. Abre `index.html` del nuevo resultado. No copies únicamente `index.html`: conserva todos los archivos. `manifest.json` incluye huellas de atlas y renderizador. Para comparar, conserva el paquete RC7 anterior. El atlas es arte funcional de referencia, no un acabado comercial ni generado con OhMyGame.

## Aceptación manual

1. Abre la demo y verifica que se ven los sprites del personaje, vigía y guardián, las puertas y el botiquín.
2. Alterna iluminación y animación, comprueba los avisos de ataque y el cambio de paleta al pasar al andén.
3. Completa ambos niveles y reinicia. Prueba teclado y mando físico; verifica los sonidos con el audio habilitado.
4. Inspecciona la consola y comprueba la ausencia de solicitudes externas. Mide FPS en el dispositivo objetivo; no hay certificación de rendimiento.

QA: las pruebas de render usan un contexto Canvas simulado en Node, y Pillow comprueba los píxeles del atlas. La validación visual en navegador y la aceptación en Windows dependen del entorno real. Consulta QA-RESULTS.txt.
