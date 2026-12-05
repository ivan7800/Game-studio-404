# Live Game Preview 404 — RC25

1. Selecciona un proyecto y abre **Diseño de mundos → Abrir Visual World Builder**.
2. Edita el mapa. No hace falta guardar una revisión: pulsa **Probar borrador** y confirma.
3. Se valida el mapa original y se crea una copia independiente; el navegador abre el motor de turnos/acción con los controles habituales. Puedes seguir editando y generar otra copia. No hay recarga en directo del navegador.
4. Cada copia tiene su informe y build en `GAME_STUDIO_HOME/previews/<proyecto>/<id>` (por defecto, en tu directorio de datos). Puedes abrir `build/index.html` manualmente si el navegador no se inicia. Cierra la pestaña antes de eliminar manualmente una copia que ya no uses.

La vista previa utiliza un único nivel: los destinos de las salidas se convierten en finales de prueba, sin cambiar el borrador. Si hay perfiles de combate guardados con el mismo identificador, tipo y revisión GDD, se utiliza la revisión compatible más reciente; de lo contrario, una plantilla provisional. Un perfil con patrullas fuera de su radio se rechaza; la plantilla también respeta el límite del motor. El informe identifica qué perfil se utilizó y registra la huella del borrador. Los gráficos son el atlas de referencia, no se incorporan sprites ni sonido de producción. Vida 120 y daño 20. No se llama a proveedores, no se guarda ninguna revisión definitiva y no se modifica Git. La integridad no certifica seguridad ni jugabilidad de una campaña completa.

CLI: `python live_preview.py <proyecto> <mapa.json> --open`. Omite `--open` para preparar la copia sin abrir navegador.
