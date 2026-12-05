@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Instala Python 3.11 o superior con Tcl/Tk y el lanzador py.
  pause
  exit /b 1
)
py -3 install.py
if errorlevel 1 (
  echo Instalacion incompleta. Revisa el error anterior.
  pause
  exit /b 1
)
echo Instalacion terminada. Ejecuta INICIAR-WINDOWS.bat.
pause
