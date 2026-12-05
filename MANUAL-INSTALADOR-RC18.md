# Windows Installer 404 — RC18

## Instalación normal

1. Descarga `GAME-STUDIO-404-PRO-RC18-Setup-x64.exe` y comprueba su SHA-256 con `Get-FileHash` si quieres verificar integridad. Es un EXE sin firma Authenticode, compilado de forma cruzada; su ejecución real en Windows está pendiente. No desactives SmartScreen, antivirus o políticas para ejecutarlo.
2. Cierra la aplicación si está abierta, ejecuta el EXE y contesta `s` para confirmar. Si falta Python 3.11+ con Tk, venv y ensurepip, ofrece instalar Python 3.12 con WinGet desde el origen `winget`, en ámbito de usuario. La aceptación de los acuerdos de paquete y origen es explícita. Si WinGet está bloqueado o falta, instala Python desde python.org por un método autorizado y reintenta. No requiere Go ni Node para el escritorio.
3. Decide si descargar Chromium para Playtest. Se instalan Pillow y Playwright en un entorno virtual privado desde los índices de pip configurados. Internet y acceso a los repositorios de dependencias son necesarios. No es un paquete offline.
4. Al terminar, abre **GAME STUDIO 404 PRO** desde el escritorio o Inicio. En Configuración comprueba las herramientas y selecciona el JSON de configuración MCP de confianza. No se descargan ni autentican automáticamente Git, Node, Bun, Codex, REA, GitHub CLI ni OhMyGame.

## Directorios

- Programa: `%LOCALAPPDATA%\GAME-STUDIO-404-PRO\releases\1.0.0-rc.18-<id>`.
- Datos: `%USERPROFILE%\GAME-STUDIO-404`, o el `GAME_STUDIO_HOME` existente. Conserva esa variable si ya la usabas; no almacenes proyectos en la carpeta de programa ni en `.venv`.
- Logs del instalador: `%LOCALAPPDATA%\GAME-STUDIO-404-PRO\install-*.log`.
- Chromium: caché estándar de Playwright, compartida por el usuario.

## Actualización y recuperación

Cada ejecución crea una carpeta de programa nueva, con su venv propio. No copia ni sobrescribe los proyectos. Los accesos directos se actualizan después de instalar las dependencias; se conservan las versiones previas. En caso de error consulta el log; puedes abrir `INICIAR-WINDOWS.bat` de una versión anterior. Si falla la escritura de los accesos directos o el Registro, el nuevo programa puede estar instalado parcialmente: reintenta o usa el BAT. Si una ejecución se interrumpe abruptamente y queda `setup.lock`, verifica primero que ningún instalador esté en ejecución y elimina exclusivamente ese archivo de bloqueo. No borres directorios de datos para solucionar un problema de instalación.

## Desinstalación

Cierra el programa y usa Configuración de Windows → Aplicaciones → Aplicaciones instaladas → GAME STUDIO 404 PRO → Desinstalar. También puedes ejecutar el EXE con `--uninstall`. Confirma en la consola. Se retiran los accesos directos propios y la entrada del Registro de usuario, los archivos de programa registrados e inalterados y los venv administrados de las versiones instaladas. Se conservan datos externos, archivos ajenos o modificados, logs, cachés restantes y copias del instalador (estas últimas se pueden borrar manualmente una vez cerrado el EXE). No desinstala Python, Chromium, Git ni otras herramientas compartidas. Si Python ya no está disponible, recupera un Python compatible antes de desinstalar o consulta manualmente los directorios anteriores. El instalador no elimina versiones que no reconoce como propias.

## Código y aceptación

El ZIP de código incluye `installer/bootstrap.go`, `installer/windows_setup.py`, `installer/build.py`, pruebas y un workflow manual de aceptación Windows. Para reconstruir el EXE con Go 1.23+ y Python 3.11+: `python installer/build.py ruta-al-Setup.exe`. El EXE incluye el código fuente del programa, no Python ni modelos IA. Se ha compilado para Windows amd64. La validación local de la lógica en Linux no sustituye una instalación/actualización/desinstalación real en Windows 11. No está certificado como GOLD.
