# Real-Time Game Engine 404 — RC9

## Arranque

Genera la demo desde Game Runtime o `python runtime.py demo AFTERLIGHT-404`. Abre `index.html` del directorio exportado con todos sus archivos y selecciona Acción en tiempo real en el selector Motor. Cambiar de modo inicia una partida nueva; por defecto se conserva el motor por turnos. No se toca el repositorio del videojuego. El ZIP de demo incluye los dos motores, sin instalación ni dependencias de red.

## Controles

- WASD o flechas mantenidas: movimiento continuo, diagonal normalizada.
- Espacio: atacar al enemigo visible más cercano dentro de 1,25 casillas; cadencia aproximada de 0,36 s. No requiere apuntar con el ratón.
- Botones en pantalla: mantén pulsadas las flechas y Atacar. Los eventos pointer cancel y pérdida de captura liberan el control.
- Mando estándar: cruceta o stick izquierdo, A para atacar. B/E/Esperar únicamente tienen efecto en modo por turnos.
- Recuperar checkpoint aparece habilitado al caer. Reiniciar borra la partida; no hay guardado persistente en disco.
- Al ocultar la página se suspende la simulación; al perder foco se limpian teclado y punteros. Habilita audio mediante su botón.

## Contrato de referencia

El esquema de exportación RC7 no cambia. `realtime.js` reutiliza datos de mapas, enemigos, salud, daño, fases, recursos y atmósferas. La clase `ActionGame` tiene `advance(seconds, {x,y,attack})`, `snapshot()`, `restart()`, `respawn()`. El paso lógico es 1/30 s; cada llamada admite como máximo 0,1 s de tiempo para limitar recuperaciones después de una pausa. Coordenadas de centros de tiles enteras, actores con posición fraccionaria. Velocidad del jugador 3,8 tiles/s, colisión AABB de radio 0,28 y separación de actores 0,56. No se modelan impulso, gravedad, cuerpos rígidos, proyectiles ni físicas generales. Las puertas se abren al intentar atravesarlas. El jugador puede deslizarse a lo largo de las paredes.

La IA usa detección por distancia y línea de visión entre celdas, memoria, ruido, patrulla y BFS. La velocidad enemiga de referencia es 1,8 / move_every tiles/s. Los valores temporales del GDD/combate por turnos se convierten mediante 0,35 s por turno; cada aviso dura al menos 0,2 s. Los ataques de área comprueban alcance y visión al finalizar el aviso; los demás comprueban también proximidad a la posición anunciada. El equilibrio por turnos no garantiza el equilibrio de acción. Las rutas pueden quedar bloqueadas por otros actores: no hay navegación cooperativa avanzada ni recálculo continuo ante cada atasco. Las salidas se bloquean mientras quede un jefe vivo.

El render admite coordenadas fraccionarias y cámara suavizada; el jugador se refleja en horizontal al moverse a la izquierda. Las partículas ambientales tienen tres velocidades de desplazamiento relativo a la cámara; no es un sistema de fondos parallax multicapa con texturas. Los sprites personalizados siguen siendo estáticos, y el atlas de referencia conserva cuatro fotogramas por recurso. No hay sets de animación direccional completos. La opción de movimiento reducido desactiva efectos y suavizado de cámara.

## QA y aceptación

Los tests de Node ejecutan ambos motores hasta victoria con acciones normales, prueban colisiones, apertura de puertas, cadencia de ataque, IA, restauración de checkpoint, determinismo, exportación y arranque de app.js sobre DOM/Canvas simulados. La prueba de arranque detecta el error de referencia de RC8. La demo de acción se completa en 437 ticks (~14,57 segundos de simulación) con 110/120 PV; la demo por turnos en 55 turnos, 110/120 PV. No son mediciones de duración de juego humano ni certificaciones de rendimiento.

Validación pendiente en Windows: iniciar ambos modos, probar el movimiento táctil y mando físico, comprobar audio, transiciones, jefes y FPS. Verificar consola sin errores, modo reducido, pérdida de foco, y que todos los recursos carguen. Chromium del entorno de desarrollo bloquea navegación local con ERR_BLOCKED_BY_ADMINISTRATOR; no se ha alterado su política. Revisar `QA-RESULTS.txt`.
