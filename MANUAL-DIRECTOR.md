# Game Director 404 — RC10

Coordinador local de producción. No es un agente autónomo ni genera un juego a partir de texto libre. No ejecuta Codex, REA, OhMyGame, npm, ni hace llamadas de red o publica. La creación artística y la ejecución de agentes siguen en sus módulos originales, con las aprobaciones correspondientes.

## Recorrido

1. En Game Designer, guarda una revisión GDD. Puedes usar su ejemplo y editarlo para que refleje la campaña deseada.
2. En World Builder, guarda un mapa vinculado a esa revisión para **cada** nivel del GDD. Las referencias de salidas, enemigos y jefe deben coincidir con el diseño; sitúa checkpoints donde se requieran.
3. En Combat Intelligence, guarda perfiles para cada tipo de enemigo y jefe utilizado, vinculados a la misma revisión GDD. Comprueba vida, daño y fases. El motor de referencia no admite daño enemigo cero ni todos los comportamientos narrativos posibles; ajusta el diseño si quieres utilizarlo.
4. Opcionalmente, prepara audio vinculado al ID exacto del mapa y sprites estáticos en la biblioteca de recursos. El atlas procedural se usa como referencia si no seleccionas sprites. Las atmósferas no se seleccionan automáticamente.
5. En Game Director, selecciona el GDD y pulsa Analizar. Si existe exactamente una revisión compatible por nivel o tipo, se selecciona. Si existen varias, copia un ID del apartado `candidates` en el JSON de selecciones. Si faltan recursos requeridos o hay una incoherencia, corrígela en el editor correspondiente.
6. Pulsa Fijar plan para crear una instantánea identificada por UUID y SHA-256. El plan guarda el GDD, los mapas, los perfiles y las huellas de recursos. No cambia si guardas revisiones nuevas; para usar las nuevas crea otro plan.
7. Pulsa Exportar plan. Revisa licencias y derechos cuando corresponda. Abre `index.html` del directorio resultante y elige turnos o acción. El manifiesto contiene la referencia al GDD y al plan. El estado permanece `EXPORTED_NOT_PLAYTESTED`: una exportación correcta no demuestra jugabilidad.
8. Si quieres implementar el diseño en un juego existente, usa Enviar a Factory. Se requiere un checkout limpio en main. El resultado es una campaña DRAFT con IDs, huellas y criterios; no se ejecuta el agente. Proporciona a Codex acceso autorizado a los documentos de diseño si lo necesita, revisa su candidato y ejecuta Quality Gate y Playtest antes de publicar.

## CLI

Usa el Python del entorno virtual del estudio. Los marcadores GDD_ID y PLAN_ID se sustituyen por identificadores reales; no son comandos literales completos.

```powershell
.venv\Scripts\python.exe director.py inspect AFTERLIGHT-404 GDD_ID
.venv\Scripts\python.exe director.py plan AFTERLIGHT-404 GDD_ID --choices selecciones.json
.venv\Scripts\python.exe director.py export AFTERLIGHT-404 PLAN_ID --rights-reviewed
.venv\Scripts\python.exe director.py handoff AFTERLIGHT-404 PLAN_ID "Implementar el diseño" "Validar la campaña completa"
```

`inspect` devuelve 2 si el plan está bloqueado, 0 si no tiene bloqueos y 1 si la entrada es inválida o se produce un error. `plan` solo guarda planes exportables. `--rights-reviewed` significa que el operador ha revisado efectivamente los derechos; no verifica licencias de forma automática.

Ejemplo de selecciones (`examples/director-choices.json`): mapas por ID de nivel GDD, perfiles por ID de tipo, atmósferas por ID de nivel y sprites por nombre de categoría o tipo. Todos los valores de esas cuatro asignaciones son IDs de revisión/recurso de 32 caracteres hexadecimales. Los campos vacíos de mapas y combate activan resolución única, no aleatoria. Los campos vacíos de audio y sprites significan que no se seleccionan recursos externos. Vida y daño del jugador son parámetros iniciales, no un equilibrio certificado.

## Seguridad, costes y límites

- El director trabaja en la biblioteca local, fuera de los repositorios. No sube archivos ni hace llamadas a proveedores; sus propias operaciones tienen cero llamadas externas. Los agentes y herramientas MCP posteriores pueden tener costes y necesitan autorización. No hay presupuesto monetario automático ni medición de tokens/proveedor en RC10.
- Los hashes detectan cambios accidentales y corrupción; no son firmas digitales ni protegen contra un operador malicioso con acceso a toda la biblioteca. Usa una instancia del estudio y no edites los archivos de revisiones durante la exportación.
- El runtime exige todos los niveles de una revisión GDD vinculada. Para prototipos parciales crea un GDD específico o utiliza mapas independientes. No se implementan automáticamente las reglas narrativas o mecánicas del GDD.
- Máximo 20 niveles, 100 perfiles, 40 enemigos/jefes por mapa; sprites de hasta 512×512; límite de recursos exportados de 200 MiB. El exportador realiza la validación final de tamaño y formatos.
- Las referencias a audio opcional no implican aprobación de derechos. No hay generación automática, bucle autónomo de corrección, validación de calidad artística ni autorización automática de publicación.
- Validación real pendiente: navegador, mando, audio, Windows, agentes y servicios externos. Consulta QA-RESULTS.txt y MANUAL-ACEPTACION.md.
