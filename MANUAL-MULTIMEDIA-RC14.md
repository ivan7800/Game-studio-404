# RC14 — Premium Multimedia Studio 404

## Inicio rápido

1. Instala y ejecuta los BAT habituales. Selecciona un proyecto registrado.
2. En Creative Engine → Premium Multimedia Studio, elige `plan`, un perfil y la dirección artística. El resultado indica la carpeta UUID del plan. No hay costes en esta fase.
3. Configura OhMyGame siguiendo MANUAL-OHMYGAME-RC12.md. Abre OhMyGame Desktop, crea un workspace independiente y consulta los modelos mediante el panel RC12 (`descubrir`, `modelos`). Comprueba precios y compatibilidad.
4. Elige `generar`, introduce el ID del plan y el ID exacto del proyecto OhMyGame. Selecciona su workspace. Opcionalmente carga un JSON de ajustes de modelo compatibles con el esquema anunciado. Revisa el resumen y autoriza explícitamente el coste y el launcher. Cada plan admite un único intento. `submission.json` conserva el intento y, cuando se recibe, su ID de recibo. Si la respuesta se pierde, revisa el historial RC12 y OhMyGame antes de preparar otro plan. Nunca borres el marcador para forzar un reenvío.
5. Usa el panel RC12 para recuperar trabajos pendientes e importar el archivo elegido con su licencia; también puedes importar un archivo local en Asset Studio. Anota el ID de recurso.
6. En Premium Multimedia Studio → `revisar`, introduce los IDs del plan y del recurso. Los informes se guardan por separado en `creative/<proyecto>/multimedia/<plan>/reviews/`. El resultado técnico no autoriza la publicación.

## Perfiles de referencia

| Perfil | Objetivo técnico |
|---|---|
| sprite | PNG/raster estático 64 × 64, transparencia |
| spritesheet | 256 × 192, 4 × 3 celdas, transparencia |
| environment | 1280 × 720 |
| texture | 512 × 512 |
| cover | 600 × 900 |
| banner | 1280 × 720 |
| music | 30 s, instrumental, objetivo de bucle |
| sfx | 2 s |
| model3d | GLB 2.0, objetivo 10 000 polígonos |
| video | MP4/WebM, revisión manual |

Estas dimensiones son **objetivos fijos de referencia**, no tamaños garantizados por un proveedor. Si el proveedor no los admite, prepara una versión derivada sin sobrescribir el original. La RC14 no redimensiona automáticamente ni valida calidad artística. El análisis raster verifica tamaño, transparencia cuando se solicita y celdas vacías. Usa el exportador APNG de Asset Studio para hojas de animación. El audio WAV PCM se mide con el analizador existente; los formatos comprimidos requieren decodificación externa. La revisión GLB es estructural parcial (cabecera, JSON, mallas, referencias externas), no un validador completo ni un contador de polígonos. Para vídeo no se realiza decodificación. Los informes siempre exigen revisión manual y no prueban procedencia o licencias.

## CLI (desde el entorno virtual)

```powershell
.venv\Scripts\python.exe multimedia.py create AFTERLIGHT-404 cover "Carátula original de horror cósmico en carretera"
.venv\Scripts\python.exe multimedia.py submit C:\ruta\mcp.json AFTERLIGHT-404 ID_PLAN --project-id ID_OHMYGAME --workspace C:\Arte\AFTERLIGHT --trust-launcher --allow-paid
.venv\Scripts\python.exe multimedia.py review AFTERLIGHT-404 ID_PLAN ID_RECURSO
```

La opción `--settings` acepta únicamente campos de modelo permitidos y no cambia el prompt del plan. Consulta siempre el esquema y los modelos reales. `request.json` es una copia de consulta del payload inicial; el envío usa `plan.json` y ajustes explícitos. Las huellas detectan alteraciones accidentales, no constituyen una firma ni una frontera de seguridad. No se ejecutan proveedores ni se modifican juegos en las pruebas automatizadas.
