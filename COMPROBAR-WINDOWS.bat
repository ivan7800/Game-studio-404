@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta primero INSTALAR-WINDOWS.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" acceptance.py
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo Aceptacion automatica incompleta. Revisa acceptance-results.
pause
exit /b %RC%
