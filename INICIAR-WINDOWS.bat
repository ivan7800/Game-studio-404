@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta primero INSTALAR-WINDOWS.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" studio.py gui
if errorlevel 1 (
  pause
  exit /b 1
)
