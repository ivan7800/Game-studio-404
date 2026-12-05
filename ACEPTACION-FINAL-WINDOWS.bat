@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo No se encuentra el entorno virtual. Instala primero GAME STUDIO 404.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" final_acceptance.py
set "RC=%ERRORLEVEL%"
echo Consulta el informe en la carpeta final-acceptance de tus datos 404.
echo Este diagnostico no certifica GOLD ni ejecuta operaciones de pago.
pause
exit /b %RC%
