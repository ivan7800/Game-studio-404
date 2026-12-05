# GAME-STUDIO-404 RC2 — Game Factory

## Inicio y uso

Usa los lanzadores de instalación e inicio de RC1/RC2. Consulta MANUAL-ACEPTACION.md para proveedores, requisitos y validación. Los datos se guardan bajo GAME_STUDIO_HOME (por defecto ~/GAME-STUDIO-404). RC2 añade `factory/<proyecto>/<uuid>/campaign.json` y `operation.lock`. Conserva tus datos de versiones anteriores. No copies credenciales, logs ni el directorio de datos a repositorios públicos.

El módulo Game Factory del escritorio muestra las campañas del proyecto seleccionado, el estado, el historial y los botones de acción. Cierra y vuelve a abrir el panel para ver los nuevos resultados después de ejecutar cada acción. Los módulos anteriores siguen disponibles. Usa una campaña a la vez por proyecto, y no ejecutes otros módulos que muten el mismo repositorio mientras haya operaciones activas. El bloqueo es por campaña, no por proyecto ni por repositorio externo.

## Ejemplo CLI en PowerShell

Desde el directorio del programa y con el entorno virtual instalado:

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py factory.py create AFTERLIGHT-404 'Mejorar el menú de pausa' 'Teclado y mando; guardar y volver al juego; sin errores JS'
& $py factory.py list AFTERLIGHT-404
$id = 'UUID_DE_LA_CAMPAÑA'
& $py factory.py approve AFTERLIGHT-404 $id --note 'Acepto objetivo y criterios'
& $py factory.py show AFTERLIGHT-404 $id
# Opcional: consultar las categorías con --help; los briefs no generan medios.
& $py factory.py brief --help
# Solo si confías en Codex, sus MCP y posibles costes:
& $py factory.py run-agent AFTERLIGHT-404 $id --trusted
```

Examina los resultados y el diff de la copia de agente (ruta en `agent_result.workspace`). Puedes trabajar manualmente en vez de ejecutar Codex. Integra y confirma los cambios en `main` local con Git, sin push. Revisa el historial de commits y asegúrate de que el nuevo commit desciende del inicial. No se realiza merge automático. La aceptación del candidato es una declaración humana, no una prueba automática de que implementa todos los objetivos.

```powershell
& $py factory.py candidate AFTERLIGHT-404 $id --note 'Diff, cambios y commit revisados'
# Estática solamente:
& $py factory.py quality AFTERLIGHT-404 $id
# Si se necesitan scripts y auditoría de red, tras revisar y autorizar:
& $py factory.py quality AFTERLIGHT-404 $id --trusted --network
# Ajusta carpeta y entrada al juego; para repositorios estáticos usa --folder .
& $py factory.py playtest AFTERLIGHT-404 $id --folder dist --trusted
& $py factory.py show AFTERLIGHT-404 $id
```

Quality Gate no instala dependencias; prepara el entorno del juego y revisa sus scripts antes de autorizarlos. Una auditoría `STATIC_PASS` sin pruebas npm o auditoría de dependencias requeridas no permite avanzar. Si el build o candidato cambia, repite los controles. Playtest es una prueba de arranque, no una certificación de campaña o controles.

Solo tras las revisiones manuales descritas en README y MANUAL-ACEPTACION, y con un remoto GitHub configurado, procede:

```powershell
& $py factory.py prepare AFTERLIGHT-404 $id --note 'Revisados campaña, controles, rendimiento, derechos, origen del build, historial y controles no aplicables'
& $py factory.py show AFTERLIGHT-404 $id
# Tras leer el plan y confirmar el commit exacto:
& $py factory.py publish AFTERLIGHT-404 $id --confirm-sha SHA_COMPLETO_DE_40_CARACTERES
```

La acción de publicación implica autorización explícita y utiliza el publicador anterior. Consulta Actions y Pages desde GitHub Publisher para verificar el despliegue: `PUBLISHED` únicamente significa que se observó el SHA en el remoto, no que la web esté disponible. No se usan force push ni cambios de configuración automática.

## Estados y recuperación

DRAFT → TASK_READY → REVIEW (si se ejecutó el agente) → CANDIDATE → QUALITY_OK → PLAYTEST_OK → RELEASE_READY → PUBLISHED.

- Si la auditoría falla o queda incompleta, permanece CANDIDATE. Si falla el navegador, permanece QUALITY_OK; el informe conserva su estado real. Puedes registrar un nuevo candidato tras corregirlo, y repetir auditoría/playtest en ese orden.
- Una excepción tras iniciar una operación deja `pending` en el registro. Comprueba los efectos antes de recuperar. No borres el archivo operation.lock: el bloqueo del sistema operativo se libera al terminar el proceso.
- `factory.py recover PROYECTO ID --note 'Comprobaciones realizadas'` registra una recuperación sin reejecutar la operación. Una aprobación interrumpida cancela esa campaña, pues puede existir una tarea huérfana; revisa la cola. Una ejecución de agente interrumpida pasa a REVIEW; comprueba que no sigan ejecutándose procesos hijos. Las evidencias de QA/playtest interrumpidos se invalidan según la etapa.
- Una publicación interrumpida o de resultado incierto pasa a PUBLICATION_UNKNOWN. Usa `factory.py check-publication PROYECTO ID` para comprobar el SHA remoto. Si difiere, inspecciona el historial y recibo manualmente: no se repite el push de esta campaña. Tras resolver la situación, crea otra campaña si es necesario. No confundir con despliegue confirmado.
- `cancel --note ...` cancela el registro, no detiene procesos externos, ni elimina tareas, archivos o planes ya generados. Los planes previos pueden existir en el módulo Publisher independiente; no los reutilices si Factory los ha invalidado. No modifiques los registros para saltarte controles.

## Límites

Flujo asistido, no agentes autónomos simultáneos. OhMyGame multimedia, REA y los servicios reales siguen sujetos a configuración y validación manual. Una copia Git independiente no es un sandbox de seguridad completo. Las pruebas nuevas de Factory usan Git y Quality Gate reales; simulan Codex, el resultado del navegador y la confirmación de publicación. La suite completa conserva cuatro errores por política Chromium ERR_BLOCKED_BY_ADMINISTRATOR. No se ha certificado Windows ni ejecutado un proveedor real ni publicado un repositorio remoto.
