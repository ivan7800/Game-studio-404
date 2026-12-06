# OMEGA 2 — Auditoría de integración (candidata, no GOLD)

Base auditada: 1c960675445c2e50ffe63261a959af5cdafa61dc. Las ocho fases previas tenían Quality en verde según GitHub Actions antes de este cambio. No se hereda ese resultado para un nuevo commit.

## Hallazgos corregidos en esta revisión

| Hallazgo | Corrección |
|---|---|
| El inventario explícito del instalador omitía los nuevos módulos | Añadidos módulos, motor piloto, manuales y pruebas. Test de integridad del inventario. |
| No existía una prueba de campaña mínima del piloto en Chromium real | Prueba de teclado, clic, snapshot, victoria, derrota, reinicio, errores y ajuste horizontal a dos resoluciones, en CI Windows y Linux. |
| Timeout o JSON incompleto del proveedor Game-Anything podía dejar archivos sin resumen | Conserva resumen de ejecución no validada y código de salida no satisfactorio. |
| El título del resultado de Arena podía mostrar el proyecto activo | Etiqueta explícita Grid Pilot. |
| Aceptación previa no enumeraba proveedores y alcance OMEGA | Se amplía la lista de pendientes manuales. |
| Faltaba regresión del encaminamiento CLI | Prueba de los cuatro subcomandos con argumentos y código de retorno. |

## Criterios de liberación

- Quality del SHA final y evidencias de navegador, no solo estado de rama.
- Construir un instalador con nueva versión coherente en Python, Go y workflows; no reutilizar la etiqueta RC29. El instalador anterior permanece publicado e intacto.
- Probar actualización desde RC29, inicio y desinstalación preservando datos; máquina Windows de CI no equivale a Windows 11 físico.
- Proveedores reales: Game-Anything (Linux/WSL), OpenGame MCP y Codex autorizados; no asumir que los mocks prueban servicios externos.
- Integrar contratos de juego para cada título antes de atribuir resultados de Arena/Bug Hunter/Balance a otros juegos.
- Auditar dependencias y licencias incluidas, recursos externos y firma Authenticode. No se ha ejecutado un análisis CVE completo ni firmado binarios.
- Lean Context no ha demostrado reducción de tokens; ART-DIRECTOR no certifica calidad estética. La interfaz nativa mantiene temas solo en resultados.

No se ejecutan proveedores, publicaciones ni pagos automáticamente con estas pruebas. La nueva prueba Chromium es código incorporado, no un resultado ya obtenido. Esta revisión no autoriza merge ni publicación por sí sola.

## Resultado posterior de CI de la auditoría

Run 47692629764: Linux éxito, Windows fallo en la inicialización de Chromium del piloto (timeout en `window.__GA__`). Las pruebas unitarias no registraron fallos ni errores en el log Windows. Se ha fijado MIME explícito para `.mjs`/`.js` en el servidor de pruebas, comprobando la respuesta HTTP y ampliando diagnóstico. Hipótesis causal: mapa MIME dependiente de Windows; la confirmación requiere repetir CI. No se omite la prueba ni se modifica la condición de aprobación.
