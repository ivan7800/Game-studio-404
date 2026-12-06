# OMEGA EDITION — Game-Anything (integración inicial)

Esta ampliación de la base RC29 no sustituye los editores, Quality Gate, OhMyGame ni SWARM. Tampoco crea un nuevo instalador ni autoriza publicaciones. Incorpora un adaptador local para el verificador real de Game-Anything.

Upstream: [HKUDS/Game-Anything](https://github.com/HKUDS/Game-Anything), MIT, revisión fijada `5385cdc91bf689bab9e91b7a0bc9b7df40207bcd`. No se copia código ni recursos del proveedor. Revisar también sus dependencias y avisos de terceros antes de instalar.

## Windows 11 / Linux

En Windows se recomienda WSL, tal como indica el upstream. Instala Git, Python 3.11+, Node.js 20.10+ y las dependencias de Chromium dentro de Linux. Usa el sistema de archivos Linux. No instala nada automáticamente.

```bash
git clone https://github.com/HKUDS/Game-Anything.git
cd Game-Anything
git checkout --detach 5385cdc91bf689bab9e91b7a0bc9b7df40207bcd
# Revisar código, lockfile, dependencias y licencias antes de ejecutar:
npm ci
npx --no-install playwright install chromium
node harness/cli/ga.mjs --help
```

Si la instalación de Chromium necesita bibliotecas del sistema, consulta la guía del proveedor. El código de juego, el harness y las dependencias se ejecutan con permisos locales: utiliza una cuenta/VM desechable sin credenciales ni datos privados. No se trata de un sandbox.

## Flujo desde GAME-STUDIO-404 (código fuente)

El juego debe estar registrado y clonado mediante studio.py, sin cambios locales, y previamente adaptado a ga.json y la Game API. No usar ga init --adopt directamente sobre un juego existente sin revisar colisiones y conservar una copia. Las pruebas de agentes requieren un contrato de observación, acciones, semillas y resultados real; no activar claims falsos.

```bash
python studio.py omega-ga run NOMBRE /ruta/Game-Anything /ruta/nueva-evidencia --trust-execution
python studio.py omega-ga inspect /ruta/nueva-evidencia/report.json
```

La ruta de salida no debe existir; debe estar fuera de ambos repositorios y su directorio padre debe existir. Se guardan JSON original, stderr, evidencias del proveedor y resumen con revisión/commit, hash y estados. Revisa los informes localmente: pueden contener datos del proyecto. Si se interrumpe el proceso, no se reintenta automáticamente. No importar evidencias externas como si fueran pruebas locales.

También puedes ejecutar desde WSL `node harness/cli/ga.mjs verify /ruta/juego --json` siguiendo la documentación upstream y luego inspeccionar el fichero completo en Windows:

```powershell
python studio.py omega-ga inspect C:\QA\verification.json
```

El inspector conserva FAIL, NOT_RUN y NOT_APPLICABLE. Nunca concede aprobación final; devuelve 2 cuando hay revisión pendiente y 1 si hay fallo/error. Una prueba que falta no se convierte en aprobada. El informe no prueba autenticidad ni correspondencia con el checkout en el modo inspect.

## Pendiente antes de una edición 2.0

- Validar el comando real con un juego de ejemplo adaptado y Chromium, en WSL/Linux.
- Integrar resumen en la interfaz Tk y un visor web de datos, no ejecución remota.
- Adaptar progresivamente juegos propios, primero un piloto pequeño; comparar resultados con playtest.py y quality_gate.py.
- Evaluar API de agentes, art-check y arena con evidencia real; no afirmar integración completa de otros motores.
- Actualizar empaquetado Windows y versión solo después de aceptación y pruebas.

La metodología OMEGA exige mantener evidencia, distinguir cobertura y fallo, y no sustituir revisión humana.