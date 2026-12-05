# RC17 — Professional Desktop Experience

## Instalación o actualización

1. Extrae el ZIP en una carpeta nueva. No borres la carpeta de datos ni la instalación de RC16 hasta comprobar RC17.
2. En Windows 11 ejecuta `INSTALAR-WINDOWS.bat`, `COMPROBAR-WINDOWS.bat` e `INICIAR-WINDOWS.bat`. Requiere Python 3.11+ con Tk, Git y Node.js para las pruebas JavaScript. No es aún un instalador EXE.
3. En Linux: `sh instalar-linux.sh`, `.venv/bin/python acceptance.py`, `sh iniciar-linux.sh`.
4. El directorio de datos sigue siendo la ruta de la variable `GAME_STUDIO_HOME` si está definida, o `~/GAME-STUDIO-404` por defecto. Los formatos de datos de RC16 se mantienen. No hay migración destructiva.

## Escritorio

- Inicio muestra los proyectos registrados, copias con carpeta `.git` y proyectos sin copia Git local. No consulta GitHub ni comprueba autenticación o vigencia de los clones.
- Selecciona un proyecto en la tabla de Inicio o el listado lateral. La selección se sincroniza. Busca por nombre (Ctrl+F), filtra por estado local y pulsa F5 para refrescar. Si ocultas el proyecto activo con un filtro, se elimina la selección para evitar operar sobre otro juego sin advertirlo.
- La navegación agrupa los módulos originales en Diseño y producción, Arte y sonido, Inteligencia y calidad, Sistema, y Espacio de trabajo. Los nombres técnicos de ciertos botones conservan el identificador original para compatibilidad con los manuales RC12–16.
- Al ejecutar una operación en segundo plano, el escritorio conserva el contexto de la operación, desactiva los botones principales y muestra una barra de progreso indeterminada. «Operación finalizada» solo indica que la función ha devuelto un resultado: lee el informe para saber si la prueba pasó. El progreso no estima duración ni certifica éxito. Los editores independientes conservan su propio comportamiento; no hay exclusión global entre todas las ventanas o procesos.
- Copiar resultado copia el texto actual al portapapeles. Revísalo antes de compartirlo: los informes locales podrían contener rutas o información privada.

## Centro de agentes

Centro de agentes → Visor de tareas y planes permite consultar tareas Codex, estados y objetivos, y progreso de planes multiagente. Selecciona una fila para leer el registro y usa Copiar ID seleccionado para operar con los controles de RC16. El visor no crea, ejecuta, aprueba o fusiona tareas; las operaciones siguen en los botones originales. Vuelve a abrir el visor para actualizar la lista.

## Biblioteca multimedia

Biblioteca de recursos → Asset Studio 404 abre el inventario de staging. Busca por nombre, formato o ID; selecciona una fila para consultar integridad y metadatos. Los raster compatibles e íntegros tienen vista previa y análisis técnico. Cuadrícula, Escalar x2, Recortar alpha, Voltear y Reutilizar mantienen el flujo no destructivo original y solo se habilitan para imágenes válidas. Otros formatos muestran metadatos, no un reproductor ni un visor 3D. Actualizar verifica el inventario; bibliotecas grandes pueden tardar al calcular hashes. No importa automáticamente al repositorio de juego.

## Evidencias y publicación

- Pruebas de juego → Historial de pruebas: informes Chromium y GAME USE.
- Control de calidad → Historial de calidad: auditorías locales.
- Versiones y GitHub → Historial de versiones: planes y recibos locales de publicación.

Los visores no ejecutan red, no consultan main remoto, no crean informes y no conceden autorización. Selecciona una fila para consultar el JSON y copiar el ID. Se leen hasta 300 carpetas identificadas por tipo, con un máximo de 8 MiB por informe; si se alcanza ese límite, el subconjunto leído no garantiza contener todos los más recientes. Se ordenan por fecha registrada, cuando existe. Los informes ilegibles no se interpretan como correctos. Las rutas enlazadas se rechazan o excluyen. Son registros locales modificables, no pruebas firmadas ni una frontera de seguridad frente a procesos locales maliciosos. GitHub Publisher sigue exigiendo sus propios controles, revisión humana y SHA exacto antes de intentar publicar.

## Configuración

Configuración → Diagnóstico de escritorio muestra Python, Tk, paquetes, herramientas detectadas y existencia de la ruta MCP. No valida credenciales, modelos ni conexiones. Configurar launcher MCP guarda únicamente la ruta al JSON existente; no almacena sus secretos. Conserva los diálogos de confianza del motor, Codex, red y costes. REA sigue siendo diagnóstico opcional, no ejecución directa. Consulta manuales RC12 y RC16 para las integraciones reales.

## Verificación

`python acceptance.py` ejecuta la suite completa, con sus fallos visibles y sin sustituir el navegador por resultados simulados. `xvfb-run -a python tests/desktop_smoke.py` en Linux verifica la GUI con datos ficticios locales (imagen de prueba, tarea e informe), las 17 áreas, selección/filtro, visores, tamaños y apertura de editores anteriores. `xvfb-run -a python tests/canvas_smoke.py` comprueba la persistencia del Canvas. No son pruebas en Windows ni aceptación de servicios de IA. La interfaz mantiene Tk/ttk en lugar de una reescritura React/Electron; los subeditores antiguos se conservan y todavía usan algunos nombres y diálogos técnicos. La presentación está diseñada para un escritorio de al menos 1000x660 píxeles lógicos; escalado de Windows y pantallas pequeñas requieren comprobación.
