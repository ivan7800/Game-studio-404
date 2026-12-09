"""Optional local Rust Engine adapter. No downloads, builds, shell or implicit execution."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

PROTOCOL = 'rust-engine-404.bridge'
VERSION = 1
COMMANDS = frozenset(('capabilities','demo-project','showcase-project','validate-project','validate-game','pack'))
MAX_JSON = 1024 * 1024

def _linked(p):
    if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():return True
    try:return bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
    except FileNotFoundError:return False

def _path(raw, *, file=False, directory=False):
    p = Path(raw).expanduser().absolute()
    for part in (p, *p.parents):
        if _linked(part):
            raise ValueError('Ruta enlazada no permitida: '+str(part))
    p = p.resolve(strict=True)
    if file and not p.is_file():
        raise ValueError('Se requiere un archivo regular')
    if directory and not p.is_dir():
        raise ValueError('Se requiere una carpeta')
    return p

def _json_file(path):
    with _path(path,file=True).open('rb') as f:
        raw = f.read(MAX_JSON+1)
    if len(raw)>MAX_JSON:
        raise ValueError('JSON demasiado grande')
    return json.loads(raw)

def _capabilities(data):
    if (not isinstance(data,dict) or data.get('protocol')!=PROTOCOL
            or type(data.get('protocol_version')) is not int or data['protocol_version']!=VERSION
            or not isinstance(data.get('engine_version'),str)
            or not isinstance(data.get('commands'),list)
            or not all(isinstance(c,str) for c in data['commands'])
            or not COMMANDS.issubset(data['commands'])):
        raise ValueError('Contrato de motor incompatible')
    return data

def _new_json(raw):
    p=Path(raw).expanduser().absolute()
    parent=_path(p.parent,directory=True)
    p=parent/p.name
    if p.suffix.lower()!='.json' or p.exists() or _linked(p):
        raise ValueError('Selecciona un JSON nuevo; no se sobrescriben archivos')
    return p

def _existing_json(raw):
    p=_path(raw,file=True)
    if p.suffix.lower()!='.json':
        raise ValueError('Se requiere un archivo JSON')
    return p

class Engine:
    def __init__(self, root, profile='release'):
        if profile not in ('debug','release'):
            raise ValueError('Perfil desconocido')
        self.profile=profile
        self.root=_path(root,directory=True)
        self.manifest=_capabilities(_json_file(self.root/'integration'/'capabilities.json'))
        _path(self.root/'assets',directory=True)

    @property
    def bridge(self):
        return self.root/'target'/self.profile/'examples'/('studio_bridge.exe' if os.name=='nt' else 'studio_bridge')

    @property
    def editor(self):
        return self.root/'target'/self.profile/('rust-engine-404.exe' if os.name=='nt' else 'rust-engine-404')

    def diagnostics(self):
        def available(path):
            try:
                p=_path(path,file=True)
                return os.name=='nt' or os.access(p,os.X_OK)
            except (OSError,ValueError):
                return False
        return {'engine_root':str(self.root),'manifest':self.manifest,
                'cargo_present':bool(shutil.which('cargo')),
                'rustc_present':bool(shutil.which('rustc')),
                'lockfile_present':(self.root/'Cargo.lock').is_file(),
                'bridge_present':available(self.bridge),'editor_present':available(self.editor),
                'status':'LOCAL_FILES_ONLY','native_verified':False}

    def _invoke(self, command, *args, trusted=False):
        if trusted is not True:
            raise ValueError('Autorización explícita de ejecutable local requerida')
        if command not in COMMANDS:
            raise ValueError('Comando no permitido')
        exe=_path(self.bridge,file=True)
        # Trusted local code, not a sandbox. No shell or arbitrary command strings.
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            result=subprocess.run([str(exe),command,*map(str,args)],cwd=self.root,
                                  stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                                  timeout=60,check=False,shell=False)
            out.seek(0)
            raw=out.read(MAX_JSON+1)
        if len(raw)>MAX_JSON:
            raise ValueError('Respuesta del motor demasiado grande')
        try:
            envelope=json.loads(raw)
        except (ValueError,UnicodeError) as exc:
            raise ValueError('El proceso no devolvió JSON válido (exit '+str(result.returncode)+')') from exc
        if (not isinstance(envelope,dict) or envelope.get('protocol')!=PROTOCOL
                or type(envelope.get('protocol_version')) is not int
                or envelope['protocol_version']!=VERSION
                or type(envelope.get('ok')) is not bool):
            raise ValueError('Respuesta incompatible del bridge')
        if result.returncode!=0 or envelope['ok'] is not True:
            raise ValueError('Bridge rechazado (exit '+str(result.returncode)+'): '+str(envelope.get('error','sin detalle'))[:1000])
        if not isinstance(envelope.get('data'),dict):
            raise ValueError('Respuesta sin objeto data')
        return envelope['data']

    def connect(self, *, trusted=False):
        live=_capabilities(self._invoke('capabilities',trusted=trusted))
        if live['engine_version']!=self.manifest['engine_version']:
            raise ValueError('Binario y manifiesto de versiones diferentes')
        return {'status':'PROTOCOL_OK','capabilities':live,'native_verified':False}

    def create(self, destination, *, showcase=False, trusted=False):
        dest=_new_json(destination)
        self.connect(trusted=trusted)
        data=self._invoke('showcase-project' if showcase else 'demo-project',dest,trusted=trusted)
        _path(dest,file=True)
        return {'status':'PROJECT_CREATED','path':str(dest),'data':data,'native_verified':False}

    def validate(self, project, *, trusted=False):
        p=_existing_json(project)
        assets=_path(self.root/'assets',directory=True)
        self.connect(trusted=trusted)
        data=self._invoke('validate-project',p,assets,trusted=trusted)
        return {'status':'SCHEMA_ASSETS_CHECKED','data':data,'native_verified':False}

    def validate_game(self, manifest, *, trusted=False):
        p=_existing_json(manifest)
        self.connect(trusted=trusted)
        data=self._invoke('validate-game',p,trusted=trusted)
        return {'status':'SCHEMA_ASSETS_CHECKED','data':data,'native_verified':False}

    def launch(self, *, trusted=False, showcase=False):
        self.connect(trusted=trusted)
        exe=_path(self.editor,file=True)
        return subprocess.Popen([str(exe),*(['--showcase'] if showcase else [])],
                                cwd=self.root,stdin=subprocess.DEVNULL,shell=False)
