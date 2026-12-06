# OMEGA EDITION 2.0 RC1

Versión candidata, no GOLD. Windows x64: GAME-STUDIO-404-PRO-2.0.0-rc.1-Setup-x64.exe. ZIP: GAME-STUDIO-404-PRO-v2.0.0-rc.1.zip. No afirmar disponibles hasta que GitHub Releases publique ambos y SHA256SUMS.txt. El flujo de PR construye y comprueba la actualización desde RC29 sin publicar; el flujo de main publica solo tras Quality y repetir la aceptación del instalador. No se reemplaza una release existente.

## Uso

Windows: verifica Get-FileHash -Algorithm SHA256 contra el manifiesto oficial, ejecuta el EXE si confías en el autor (sin firma), conserva avisos de seguridad y sigue el asistente. Python 3.11+ con Tk; Node.js 22 recomendado instalado por separado para OMEGA piloto. Chromium opcional, necesario para playtest. Conserva GAME_STUDIO_HOME y las versiones gestionadas anteriores; realiza copia de seguridad antes de actualizar. Usa el acceso directo GAME STUDIO 404 PRO. En el menú Inteligencia y calidad, OMEGA Lab.

Linux: extrae el ZIP en una carpeta nueva, instala Python 3.11+, Tk, venv, Git y Node 22 con tu gestor de paquetes. Ejecuta bash instalar-linux.sh y bash iniciar-linux.sh. Los motores externos requieren preparación independiente. Consulta omega/README.md.

## Límites

El instalador incluye el código OMEGA, no modelos, Node ni proveedores externos. La Arena, Bug Hunter y Balance se limitan al piloto. Las pruebas en runner Windows no sustituyen Windows 11 físico, la revisión visual humana, licencias, firma ni aceptación de proveedores. Los temas solo afectan al panel de resultados. La web mantiene enlaces RC29 comprobados hasta actualizarla de manera separada tras verificar la release 2.0. 
