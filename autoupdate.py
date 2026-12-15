"""RC27: explicit updates from the public, fixed GitHub repository only.
SHA-256 detects corruption, not compromise of the release publisher.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import studio

REPO = 'https://github.com/ivan7800/Game-studio-404'
API = 'https://api.github.com/repos/ivan7800/Game-studio-404/releases?per_page=100'
MAX_METADATA = 4*1024*1024
MAX_SUMS = 64*1024
MAX_EXE = 64*1024*1024
HOSTS = {'api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}


def version(value):
    m = re.fullmatch(r'v?(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})(?:-(alpha|beta|rc)\.([1-9][0-9]{0,5}))?', value) if isinstance(value,str) else None
    if not m: raise ValueError('Versión no reconocida.')
    a,b,c,stage,number = m.groups()
    return (int(a),int(b),int(c),{'alpha':-2,'beta':-1,'rc':0,None:1}[stage],int(number or 0))


def installer_name(tag):
    v = version(tag)
    if v[:3] == (1,0,0) and v[3] == 0:
        return f'GAME-STUDIO-404-PRO-RC{v[4]}-Setup-x64.exe'
    return 'GAME-STUDIO-404-PRO-'+tag.removeprefix('v')+'-Setup-x64.exe'


def asset_url(tag,name):
    return REPO+'/releases/download/'+tag+'/'+name


def validate_url(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname not in HOSTS or u.username or u.password or u.port not in (None,443) or u.fragment:
        raise ValueError('Destino de descarga no autorizado.')
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        # API may not redirect to unrelated endpoints; assets may redirect to GitHub CDN.
        if urlsplit(req.full_url).hostname=='api.github.com' and newurl!=API:
            raise ValueError('Redirección API no autorizada.')
        if urlsplit(req.full_url).hostname!='api.github.com' and urlsplit(newurl).hostname=='api.github.com':
            raise ValueError('Redirección de recurso no autorizada.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def stream(url, limit, sink, *, deadline_seconds=90):
    validate_url(url)
    started=time.monotonic(); total=0
    req=Request(url,headers={'User-Agent':'GAME-STUDIO-404-PRO-Updater','Accept':'application/vnd.github+json' if url==API else 'application/octet-stream'})
    try:
        with build_opener(Redirect()).open(req,timeout=15) as response:
            validate_url(response.geturl())
            while True:
                if time.monotonic()-started>deadline_seconds:raise TimeoutError('Descarga demasiado lenta.')
                b=response.read(min(65536,limit-total+1))
                if not b:break
                total+=len(b)
                if total>limit:raise ValueError('Descarga supera el límite.')
                sink(b)
    except (OSError,ValueError,TimeoutError) as e:
        # Do not expose signed CDN URLs, proxy details or request headers in UI.
        raise RuntimeError('No se pudo completar la descarga HTTPS autorizada.') from e
    return total


def fetch(url, limit):
    out=bytearray();stream(url,limit,out.extend);return bytes(out)


@dataclass(frozen=True)
class Candidate:
    tag: str
    size: int
    api_sha256: str | None
    notes: str

    @property
    def filename(self):return installer_name(self.tag)

    @property
    def release_url(self):return REPO+'/releases/tag/'+self.tag


def select(releases, current=studio.VERSION, *, include_rc=None):
    now=version(current)
    if include_rc is None:include_rc=now[3]<=0
    if not isinstance(releases,list) or len(releases)>100:raise ValueError('Respuesta de releases inválida.')
    candidates=[]
    for r in releases:
        if not isinstance(r,dict) or r.get('draft') is not False:continue
        tag=r.get('tag_name')
        if not isinstance(tag,str) or not tag.startswith('v'):continue
        try:v=version(tag)
        except ValueError:continue
        # Do not offer a less mature channel even when its major/minor is newer.
        # Explicit include_rc opts into RC, not alpha or beta, from stable.
        if v<=now or r.get('prerelease') is not (v[3]<=0):continue
        if v[3]<=0 and (not include_rc or v[3]<min(now[3],0)):continue
        assets=r.get('assets')
        if not isinstance(assets,list):continue
        exe=installer_name(tag)
        def pick(name):
            matching=[a for a in assets if isinstance(a,dict) and a.get('name')==name]
            if len(matching)!=1:return None
            a=matching[0]
            if a.get('state')!='uploaded' or a.get('browser_download_url')!=asset_url(tag,name):return None
            return a
        installer,sums=pick(exe),pick('SHA256SUMS.txt')
        if not installer or not sums:continue
        size=installer.get('size'); ss=sums.get('size')
        if type(size)!=int or not 1<=size<=MAX_EXE or type(ss)!=int or not 1<=ss<=MAX_SUMS:continue
        digest=installer.get('digest')
        if digest is not None and (not isinstance(digest,str) or not re.fullmatch(r'sha256:[a-f0-9]{64}',digest)):continue
        notes=r.get('body')
        candidates.append(Candidate(tag,size,digest[7:] if digest else None,notes[:6000] if isinstance(notes,str) else ''))
    return max(candidates,key=lambda c:version(c.tag),default=None)


def check():
    return select(json.loads(fetch(API,MAX_METADATA)))


def checksum(raw,filename):
    try:lines=raw.decode('ascii').splitlines()
    except UnicodeError as e:raise ValueError('Manifiesto SHA-256 inválido.') from e
    matches=[]
    for line in lines:
        m=re.fullmatch(r'([a-fA-F0-9]{64})[ \t]+\*?([^\r\n]+)',line)
        if m and m[2]==filename:matches.append(m[1].lower())
    if len(matches)!=1:raise ValueError('Falta una huella única para el instalador exacto.')
    return matches[0]


def safe_path(path):
    path=Path(path).absolute()
    for p in (path,*path.parents):
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)():raise ValueError('Ruta de actualización enlazada.')
        try:
            if getattr(p.lstat(),'st_file_attributes',0)&0x400:raise ValueError('Ruta de actualización enlazada.')
        except FileNotFoundError:pass
    return path


def supported_windows():
    return os.name=='nt' and platform.machine().lower() in ('amd64','x86_64')


@dataclass(frozen=True)
class Download:
    candidate: Candidate
    path: Path
    sha256: str


def verify(item):
    p=safe_path(item.path); c=item.candidate
    if p.name!=c.filename or not p.is_file() or p.stat().st_size!=c.size or c.size>MAX_EXE:
        raise ValueError('Tamaño o nombre del instalador incorrecto.')
    with p.open('rb') as f:
        header=f.read(64)
        if len(header)!=64 or header[:2]!=b'MZ':raise ValueError('No es un ejecutable PE.')
        off=struct.unpack_from('<I',header,60)[0]
        if off<64 or off>min(c.size-6,1024*1024):raise ValueError('Cabecera PE inválida.')
        f.seek(off)
        if f.read(6)!=b'PE\0\0\x64\x86':raise ValueError('No es un ejecutable Windows x64.')
        f.seek(0);digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=item.sha256 or (c.api_sha256 is not None and digest!=c.api_sha256):raise ValueError('SHA-256 incorrecto: no ejecutar.')
    return p


def download(candidate, *, home=studio.HOME):
    if not supported_windows():raise RuntimeError('Descarga integrada disponible solo en Windows x64. Usa GitHub Releases en otro sistema.')
    if version(candidate.tag)<=version(studio.VERSION) or not 1<=candidate.size<=MAX_EXE:raise ValueError('Actualización inválida.')
    expected=checksum(fetch(asset_url(candidate.tag,'SHA256SUMS.txt'),MAX_SUMS),candidate.filename)
    if candidate.api_sha256 is not None and expected!=candidate.api_sha256:raise ValueError('Las huellas de GitHub no coinciden.')
    base=safe_path(Path(home)/'updates');base.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='update-',dir=base));target=folder/candidate.filename
    try:
        with target.open('xb') as f:
            n=stream(asset_url(candidate.tag,candidate.filename),candidate.size,f.write)
        if n!=candidate.size:raise ValueError('Descarga incompleta.')
        item=Download(candidate,target,expected);verify(item)
        # Preserve Internet zone provenance. No disabling SmartScreen or elevation.
        with open(str(target)+':Zone.Identifier','w',encoding='ascii') as f:
            f.write('[ZoneTransfer]\nZoneId=3\n')
        return item
    except BaseException:
        target.unlink(missing_ok=True)
        try:folder.rmdir()
        except OSError:pass
        raise


def launch(item, *, approved=False):
    if not approved:raise ValueError('Se requiere confirmación explícita de ejecución.')
    if not supported_windows():raise RuntimeError('Solo Windows x64.')
    if version(item.candidate.tag)<=version(studio.VERSION):raise ValueError('No se permite retroceder de versión.')
    p=verify(item)
    # ShellExecute, keeping the Windows security prompts and Mark of the Web.
    with open(str(p)+':Zone.Identifier','r',encoding='ascii') as f:
        if 'ZoneId=3' not in f.read(1024).splitlines():raise ValueError('Marca de procedencia ausente.')
    os.startfile(str(p),'open')


def describe(candidate):
    if candidate is None:return 'AUTOUPDATE 404 — No se encontró una versión posterior compatible.\nConsulta '+REPO+'/releases'
    return ('AUTOUPDATE 404 — Actualización disponible: '+candidate.tag+'\nVersión actual: '+studio.VERSION+'\n'+candidate.release_url+'\n\n'+candidate.notes+'\n\nDescarga manualmente desde este panel. Instalador sin firma; SHA-256 no acredita por sí solo al autor.')
