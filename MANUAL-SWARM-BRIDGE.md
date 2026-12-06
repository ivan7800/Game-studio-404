# Intercambio SWARM-404 — contrato 404-ecosystem-v1

Este módulo está en el código fuente de Game Studio posterior a RC29. El instalador RC29 publicado anteriormente no contiene este cambio. No se cambia su etiqueta, hash ni descarga.

## 1. Solicitar una revisión

En Game Studio, selecciona un proyecto clonado con un checkout limpio y cuyo remoto origin coincida con el catálogo. En Agent Engine → Intercambio SWARM-404 → Exportar solicitud de revisión, escribe el objetivo y guarda un JSON nuevo.

Alternativa CLI desde el código fuente actualizado:

```bash
python swarm_bridge.py request AFTERLIGHT-404 "Revisar controles y arquitectura" game-studio-review-request.json
```

El paquete incluye solamente identidad del proyecto, repositorio público, commit exacto y objetivo. No incluye fuentes ni credenciales.

## 2. Analizar en SWARM

Abre [Intelligence Studio](https://ivan7800.github.io/SWARM-404-ENGINE/council.html). Importa la solicitud en 404 Ecosystem. Examina el repositorio y ejecuta la auditoría estática. Se solicita el commit del JSON, no la última revisión de main. Si no está accesible públicamente, la lectura falla. Añade opcionalmente una nota revisada; exporta el paquete de auditoría para Game Studio.

## 3. Crear una tarea pendiente

Selecciona el mismo proyecto en Game Studio. Importa el paquete en Intercambio SWARM-404. Revisa el objetivo completo y confirma crear una tarea QA pendiente. También puedes hacerlo por CLI:

```bash
python swarm_bridge.py preview AFTERLIGHT-404 swarm-game-studio-handoff.json
python swarm_bridge.py import AFTERLIGHT-404 swarm-game-studio-handoff.json --confirm-pending
```

El módulo comprueba catálogo, remoto, checkout limpio y coincidencia de HEAD con el commit auditado. Si cambió, no crea una tarea. No cambia de rama, actualiza el repositorio, aprueba una tarea, ejecuta Codex, ejecuta pruebas del juego ni publica. Para continuar, usa el flujo existente de aprobación y preparación de prompt del Agent Engine; vuelve a verificar el commit.

El intercambio v1 contiene cobertura, hasta 25 candidatos con regla/ruta/línea/propuesta y una nota opcional de hasta 3000 caracteres. El objetivo puede limitar la lista a 6500 caracteres. No es una certificación de seguridad. Las alertas son heurísticas, no vulnerabilidades verificadas. No se incluyen archivos fuente; revisa rutas y notas por posibles datos sensibles. Los JSON son datos no confiables, no están firmados ni autentican su origen. No los uses como instrucciones sin revisión. No existe sincronización automática ni conexión de red entre las aplicaciones. El archivo debe transferirse manualmente.

Las pruebas usan un contrato compartido y un repositorio Git temporal real; no ejecutan IA comercial ni código de un juego.
