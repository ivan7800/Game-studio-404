# RC29 — OMEGA Full Audit · alcance y criterios de aceptación

Candidata de integración, no certificación GOLD. Se conserva el formato de mapas, revisiones y recursos y no se cambian los motores de juego. La auditoría de esta revisión se concentra en los límites de confianza de rutas, instalación y conservación de datos; no constituye un pentest exhaustivo.

## Hallazgos y correcciones

| Hallazgo | Corrección | Evidencia |
|---|---|---|
| Lectores de revisiones y biblioteca con chequeos incompletos de reparse points en Python 3.11 | `studio.linked` y aplicación a rutas revisadas de recursos, mapas, diseños, combate, audio, dirección y exportación | `tests/test_omega_audit.py` y suites existentes |
| Metadatos de recurso e inventario sin límite explícito de lectura | 64 KiB de metadatos, 100 MiB por recurso y comprobación de tamaño declarado | pruebas de límites y alteraciones |
| Activación de instalación parcialmente aplicada si falla el registro | Captura y restauración de los valores propios del registro; accesos directos después de registrar, con la reversión de accesos directos existente | pruebas de fallo simulado; aceptación del instalador en Windows CI |
| Desinstalación comenzaba antes de validar todas las revisiones administradas | Preflight de manifiestos, rutas y entorno virtual de todas las instalaciones antes de retirar accesos directos | prueba de manifiesto alterado sin borrado |
| Página de descarga anclada en RC20 | Desplegar únicamente enlaces a una release cuya publicación esté confirmada | workflow Pages: clics reales y sumas SHA-256 |

## Límites de la auditoría

- Las pruebas de fallo de registro son simulaciones. La restauración es de mejor esfuerzo; un corte de corriente, permisos denegados durante la restauración, cambios concurrentes o fallo de E/S durante la desinstalación pueden requerir recuperación manual. El entorno `.venv` es administrado y se elimina completo; no almacenar datos personales en él.
- Los chequeos de enlaces y hashes no son un sandbox contra procesos locales maliciosos que cambian archivos simultáneamente. Se requiere autorización y confianza en el código que se ejecuta. Los hashes verifican integridad, no autenticidad criptográfica del editor.
- No se ejecutan modelos externos ni se gastan créditos en esta auditoría. El generador local usa reglas y plantillas; la integración IA depende de proveedores configurados y autorizados. No se ha certificado calidad artística, mando o GPU física.
- Dependencias directas fijadas en `requirements.txt`; consultar avisos de seguridad actuales antes de distribución comercial. No se declara ausencia de vulnerabilidades ni cobertura legal completa. MIT para código propio; OhMyGame es externo (Apache 2.0); cada recurso multimedia conserva procedencia y condiciones declaradas, sujetas a revisión.

## Criterios GOLD (todos deben completarse)

1. Quality en Linux y Windows, tests gráficos y pruebas de Chromium completos, sin errores ni skips.
2. Instalación/actualización/desinstalación real en runner Windows; verificación de accesos directos y datos, distribución reproducible e inventario íntegro.
3. Aceptación manual en Windows 11 físico: DPI, atajos, los 17 módulos, creación de proyecto, juego, audio, mando y uso sostenido.
4. Codex/REA/OhMyGame configurados y probados con consentimiento, revisión de costes, permisos y recuperación de errores.
5. Actualización real mediante AutoUpdate, preservación de datos y recuperación de una instalación interrumpida.
6. Revisión de dependencias, licencias y procedencia de recursos; firma Authenticode con certificado válido y control de claves.
7. Sitio oficial y enlaces a una release verificada; aceptación humana final.

Las pruebas automatizadas no autorizan por sí solas la etiqueta GOLD. Consultar Actions y los informes persistentes para los resultados efectivos.
