# ART DIRECTION STUDIO — 404 · v0.2.0 ALPHA

Ampliación aislada de Visual Prompt Engine. No modifica TEAM-404, el escritorio, instalador ni publicación. Conserva los 100 descriptores, los 12 presets y el generador libre anterior.

## Uso
Desde el checkout de esta rama, en la raíz: `python -m http.server 8765 --bind 127.0.0.1 --directory docs`. Abrir http://127.0.0.1:8765/visual-prompt-engine/director.html .
1. Define la biblia de un juego (técnica, paleta HEX, cámara, iluminación, materiales, motivos, restricciones, descriptores y fichas de personajes). Las plantillas son propuestas, no identidades aprobadas.
2. Crea el proyecto. Cada cambio posterior crea una revisión nueva con motivo; los encargos anteriores conservan la revisión original y quedan desactualizados. No pueden recibir una nueva aprobación en ese estado.
3. Crea encargos en 12 categorías. El prompt se compone desde la biblia guardada, incluye las invariantes del personaje y restricciones, dimensiones solicitadas y cuadrícula para sprites. Exporta el TXT o copia el texto.
4. Genera el recurso fuera de esta herramienta. Selecciona localmente una imagen PNG/JPEG/WebP para registrar tamaño real, firma básica y SHA-256; se muestra una previsualización temporal. No se guarda el archivo ni se envía a terceros. No existe medición automática de paleta, similitud de personajes, animación o calidad estética. La comprobación de dimensiones no garantiza calidad ni decodificación de todos los fotogramas. Usa archivos confiables: la decodificación precede a la comprobación de superficie.
5. Registra revisión humana de cuatro criterios y nota, o rechazo motivado. Aprobación manual requiere evidencia con dimensiones coincidentes, revisión vigente y los cuatro criterios. Un archivo reemplazado reinicia la aprobación. Una aprobación antigua es histórica, no autoriza producción nueva.
6. Exporta JSON como copia local. Importar reemplaza el estudio previa confirmación, valida estructura y reinicia evidencias y aprobaciones; no se considera prueba de procedencia. El almacenamiento local no es autenticado, cifrado, ni un registro inmutable frente a manipulación externa. Límite: 20 proyectos, 30 revisiones por proyecto, 150 encargos. Sin nube, credenciales, agentes ni llamadas de pago.

## OMEGA-404 v2.1
QA: pruebas de modelo y regresión; EVIDENCE: SHA-256 y medidas de archivo, no evidencia estética; INDEPENDENT: revisión humana requerida, no se ha verificado separación organizativa; RELEASE: rama independiente y PR borrador, sin GOLD. Se han ejecutado 38 comprobaciones del modelo en memoria antes de crear el commit. Pruebas desde checkout: `node docs/visual-prompt-engine/test.mjs`, `node docs/visual-prompt-engine/director-test.mjs`, `node --check docs/visual-prompt-engine/director-app.mjs`. Pendientes: ejecución real desde checkout, navegador y móvil, accesibilidad, persistencia, decodificación, archivos corruptos, regresión integral, integración nativa. El código de revisión humana no autentica al revisor.

## Siguiente puerta de integración
Cerrar candidata TEAM-404 y revisar cambios. Integrar acceso nativo desde Estudio multimedia, empaquetado e interfaces de handoff. Mantener proveedores como adaptadores opcionales con confirmación, límites y registro de costes reales. No publicar hasta aceptar pruebas reales.
