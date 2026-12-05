"""Explicit, per-folder setup. No elevation or global package installation."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parent


def venv_python(root=ROOT):
    return root/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')


def install(root=ROOT, browser=True):
    if sys.version_info < (3,11): raise RuntimeError('Se requiere Python 3.11 o superior')
    import tkinter  # fail before installing dependencies if missing
    env=root/'.venv'
    if env.is_symlink(): raise RuntimeError('Entorno virtual enlazado: no permitido')
    exe=venv_python(root)
    if not exe.is_file():
        if env.exists(): raise RuntimeError('Entorno incompleto. Renombra .venv manualmente y reintenta.')
        venv.EnvBuilder(with_pip=True).create(env)
    # Verify existing environment is actually isolated, before running pip.
    subprocess.run([str(exe),'-I','-c','import sys; assert sys.prefix != sys.base_prefix'],check=True,cwd=root)
    subprocess.run([str(exe),'-I','-m','pip','install','-r',str(root/'requirements.txt')],check=True,cwd=root)
    subprocess.run([str(exe),'-I','-c','import PIL, playwright, tkinter'],check=True,cwd=root)
    if browser: subprocess.run([str(exe),'-I','-m','playwright','install','chromium'],check=True,cwd=root)
    return exe


def main():
    p=argparse.ArgumentParser(description='Instalación local de GAME-STUDIO-404')
    p.add_argument('--no-browser',action='store_true',help='Omitir descarga de Chromium; Playtest pendiente')
    args=p.parse_args()
    try:
        exe=install(browser=not args.no_browser)
        print(f'Entorno preparado: {exe}. Chromium: '+('omitido' if args.no_browser else 'instalador completado; falta prueba real'))
    except (OSError,RuntimeError,ImportError,subprocess.CalledProcessError) as e:
        print(f'Instalación incompleta: {e}',file=sys.stderr); return 1
    return 0

if __name__=='__main__': sys.exit(main())
