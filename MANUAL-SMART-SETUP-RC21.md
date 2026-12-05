# RC21 — Smart Setup 404

En el escritorio, selecciona **Configuración → Smart Setup 404**. El diagnóstico distingue detectado, shim, no detectado y configuración MCP presente. No ejecuta herramientas ni prueba credenciales. Git, Node y Bun se detectan en PATH; Codex mediante ejecutable directo o shim. REA puede estar configurado como servidor MCP en `CODEX_HOME/config.toml` (o `~/.codex/config.toml`), incluso si no está en PATH; solo se reconoce la entrada `rea`, no se muestran argumentos, rutas ni secretos.

1. Comprueba el diagnóstico. Si Codex solo tiene un shim npm, utiliza el prompt manual de Agent Engine o instala su ejecutable directo de confianza.
2. Para OhMyGame, selecciona **Configurar launcher MCP**, con el JSON stdio oficial existente. La validación no ejecuta el launcher. Cancelar el selector no cambia nada; **Quitar launcher MCP** requiere confirmación y no borra el JSON.
3. Usa **Probar conexión MCP** si confías en el launcher y su entorno. Solo se solicita `initialize` y `tools/list`, nunca generación. Un servidor externo sigue siendo código ejecutado localmente; no se garantiza su comportamiento.
4. **Probar navegador aislado** comprueba Chromium con un proyecto temporal y no toca los repositorios.
5. **Exportar diagnóstico** guarda un JSON en `GAME_STUDIO_HOME/setup-reports`; no incluye credenciales, argumentos ni rutas de proveedores. Los resultados son detección, no certificación GOLD.

CLI: `python smart_setup.py` o `python smart_setup.py --export`. Los proyectos y las autorizaciones anteriores se conservan. La instalación física y proveedores externos todavía requieren aceptación.
