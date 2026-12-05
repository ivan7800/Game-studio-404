# AI Game Creator 404 — RC23

Selecciona un proyecto registrado (puede no estar clonado), abre **Producción de juegos → AI Game Creator 404** y escribe un título y una descripción. El asistente local identifica palabras clave de terror, fantasía o ciencia ficción, o usa aventura. Revisa y acepta la propuesta antes de generar. Se guardan revisiones nuevas, nunca se sustituye el checkout. Utiliza el catálogo para registrar primero un proyecto nuevo si lo necesitas.

El resultado incluye GDD editable, tres mapas conectados con checkpoint, combate, una exportación web independiente, un informe con huellas y un PROMPT.md con entregables de los once especialistas. Abre el prototipo por su ID desde el botón **Abrir prototipo creado**. Verifica los archivos antes de abrir. Revisa los mapas y GDD en los editores existentes. El prototipo se guarda bajo `GAME_STUDIO_HOME/creative/<proyecto>/runtime/<id>` y el informe bajo `creator/<id>`.

**Plan IA del prototipo** prepara un plan real de Multi-Agent Intelligence en una copia Git limpia, con aprobación. Revisa el GDD y el prototipo por separado: el plan identifica sus revisiones, no importa el build automáticamente al checkout. Codex, REA y OhMyGame requieren configuración y consentimiento independientes. No se ejecutan agentes ni se publican cambios automáticamente. La descripción se conserva localmente: no introduzcas secretos.

CLI desde la carpeta instalada:

```powershell
.\.venv\Scripts\python.exe ai_creator.py draft 'El umbral' 'Terror cósmico en una estación'
.\.venv\Scripts\python.exe ai_creator.py create 'El umbral' 'Terror cósmico en una estación' AFTERLIGHT-404 --approve
.\.venv\Scripts\python.exe ai_creator.py agents AFTERLIGHT-404 ID_CREACION --approve
```

La opción `--preset` permite seleccionar uno de `terror`, `fantasia`, `ciencia-ficcion`, `aventura`. El generador es determinista y acotado: motor 2D cenital, tres mapas, atlas provisional compartido, sin audio personalizado. No interpreta arbitrariamente todas las mecánicas solicitadas ni genera campañas completas de cualquier género. El informe indica `PROTOTYPE_EXPORTED_NOT_PLAYTESTED` tras verificar integridad, no certifica jugabilidad. Si falla, se conservan las revisiones parciales y el informe `FAILED_PARTIAL_REVISIONS`. No se borra nada para deshacer la creación.
