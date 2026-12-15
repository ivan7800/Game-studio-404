# AI IMAGE PROVIDER CENTER 404 · v0.6.0 ALPHA

CLI local y página de ayuda/consulta. No expone un servidor, no guarda claves, no ejecuta red desde GitHub Pages. Dos adaptadores implementados: OpenAI Images REST y AUTOMATIC1111 local (loopback, puerto configurable). Gemini, ComfyUI y FLUX: flujo manual, no conectores implementados.

Documentación de referencia: https://developers.openai.com/api/reference/resources/images/methods/generate y https://github.com/AUTOMATIC1111/stable-diffusion-webui/wiki/API . Los modelos admitidos se eligieron según el contrato documentado; disponibilidad de cada cuenta pendiente.

## Uso
1. Exporta una solicitud manual de una imagen desde production.html y la copia actual de workspace.html. No se garantiza que una exportación antigua refleje el estado vivo; vuelve a exportar antes de ejecutar. 
2. Instala Pillow en un entorno virtual (el estudio ya utiliza Pillow). Ejecuta desde la raíz:
   python docs/visual-prompt-engine/provider_center.py --request "manual-provider-request-404.json" --workspace "art-workspace-404.json" --provider openai
3. Revisa el payload, coste y datos que se enviarán. Para OpenAI configura OPENAI_API_KEY únicamente en el entorno local, sin incluirla en comandos del historial ni archivos. Para SD arranca un servidor AUTOMATIC1111 con --api en 127.0.0.1 (sin exposición LAN); usa --provider sd-local, opcional --port. No se admiten URLs externas configurables ni redirecciones.
4. Si aceptas, añade --execute --output "CARPETA_LOCAL_EXISTENTE_FUERA_DEL_REPO" y confirma interactivamente el código de solicitud. Una imagen, sin reintentos. Coste real desconocido, presupuesto cero bloquea OpenAI; el importe declarado NO es un tope aplicado por la API. Ajusta límites y facturación del proveedor y revisa precios antes de confirmar. Sin autorización automática.
5. Cada ejecución crea una carpeta nueva con receipt.json y, si decodifica correctamente, candidate.png. Nunca publica ni aprueba. Si hay fallo o timeout, comprueba el proveedor antes de repetir: podría haber coste. El recibo registra hash, dimensiones, uso de tokens si se devuelve, coste null y estado pendiente. No guarda claves, cuerpo de errores ni respuesta completa. Mantén archivos fuera del repositorio.
6. Importa candidate.png manualmente en el encargo de director.html para revisión artística y técnica. Las dimensiones de salida pueden no coincidir con las requeridas (especialmente sprites); no se redimensiona ni afirma aceptación.

## QA
Suite Python con transporte simulado, sin claves ni red: provider-test.py. Pruebas reales de cuenta, servidor SD, modelos locales, consumo, GPU, Windows/Linux pendientes. No GOLD.