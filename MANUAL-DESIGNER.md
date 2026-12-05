# Professional Game Designer 404 — RC3

## Uso en el escritorio

Selecciona un proyecto registrado y abre **Game Designer → Abrir Game Designer**. La plantilla de ejemplo es ficticia, no describe ningún juego existente y no se guarda por defecto. Sustituye sus datos antes de crear una campaña real. Las seis pestañas editan JSON estructurado: concepto, mecánicas, enemigos, jefes, niveles y capítulos. Conserva los nombres de los campos. Valida, guarda una revisión y exporta el GDD Markdown. El editor avisa al descartar cambios sin guardar. Las revisiones son independientes, con referencia a la revisión padre y huella SHA-256 del contenido JSON canónico; no son firmas criptográficas ni protegen contra un administrador local que reescriba también la huella.

## Estructura

- Concepto: título, género, premisa, bucle central, controles, dirección visual/sonora, progresión y nivel inicial.
- Mecánicas: regla y criterio de prueba, por cada ID.
- Enemigos: silueta, comportamiento de IA descrito, aviso de ataque, contraataque, vida y daño.
- Jefes: silueta, fases con umbrales de vida decrecientes (primero 100), comportamiento, contraataque y recompensa.
- Niveles: objetivo, arte, dificultad 1–5, enemigos, jefe opcional (`""` si no hay), conexiones dirigidas `exits`, checkpoint booleano.
- Capítulos: premisa, giro, desenlace y niveles pertenecientes al capítulo.

Los identificadores son letras minúsculas ASCII, dígitos, guiones y guiones bajos, comenzando por letra (máximo 48 caracteres). Cada categoría admite hasta 100 entradas; el documento completo está limitado a 256 KiB. Las referencias deben existir y no duplicarse. Cada nivel pertenece a exactamente un capítulo, debe ser alcanzable desde `start_level` y tener una ruta hacia algún final (`exits: []`). Se permiten ciclos con salida; el modelo no representa mundos infinitos sin final, requisitos de inventario, geometría, bifurcaciones condicionales ni múltiples estados de partida. La dificultad es una escala editorial, no una simulación. Saltos superiores a dos puntos, jefes sin checkpoint y criaturas/jefes sin asignar producen advertencias revisables. `STRUCTURE_OK` solo significa coherencia estructural; revisa narrativa, balance, IA y arte manualmente.

## CLI (PowerShell, desde la carpeta instalada)

```powershell
.\.venv\Scripts\python.exe designer.py template | Set-Content -Encoding utf8 gdd.json
.\.venv\Scripts\python.exe designer.py save AFTERLIGHT-404 gdd.json
.\.venv\Scripts\python.exe designer.py list AFTERLIGHT-404
.\.venv\Scripts\python.exe designer.py show AFTERLIGHT-404 ID_REVISION
.\.venv\Scripts\python.exe designer.py export AFTERLIGHT-404 ID_REVISION
.\.venv\Scripts\python.exe designer.py save AFTERLIGHT-404 gdd.json --parent ID_REVISION
.\.venv\Scripts\python.exe designer.py brief AFTERLIGHT-404 ID_REVISION bosses guardian
.\.venv\Scripts\python.exe designer.py campaign AFTERLIGHT-404 ID_REVISION "Implementar nivel" "Pruebas de controles y objetivos"
```

Sustituye `ID_REVISION` por el ID devuelto, y `guardian` por el ID de tu jefe. En Linux usa `.venv/bin/python` y redirige `template` con `> gdd.json`. Los archivos quedan bajo `GAME_STUDIO_HOME/creative/<proyecto>/designs/<revision>/` (por defecto `~/GAME-STUDIO-404`). Exportar no sobrescribe un GDD existente. Copia manualmente esta carpeta para conservar tus diseños: el backup de configuración no incluye todos los datos de trabajo.

## Transferencias a otros módulos

- **Crear campaña Factory:** requiere checkout de `main` limpio. Crea un DRAFT con el GDD completo, revisión y SHA-256, objetivo y criterios explícitos. El límite de 12.000 caracteres del objetivo combinado con criterios sigue vigente; para un GDD grande prepara una especificación más breve en una revisión separada. No ejecuta agentes, no integra código ni publica. Antes de aprobar, revisa el contenido, incluidas las advertencias. Las revisiones posteriores no cambian una campaña ya creada.
- **Brief artístico:** selecciona `enemies`, `bosses` o `levels` y el identificador. Se crea un brief con dirección artística, datos del elemento y huella de revisión. Rige el límite de 4.000 caracteres de Creative Engine; reduce la especificación si es necesario. No genera medios ni consume créditos. Revisa antes de transferir a OhMyGame.

Los textos introducidos son especificaciones, no permisos para ejecutar herramientas. No incluyas secretos ni datos privados en documentos que vayas a enviar a proveedores. La edición JSON no es un editor visual de mapas, ni genera automáticamente una IA o un juego ejecutable. Windows, proveedores externos y pruebas completas de navegador siguen pendientes de aceptación.
