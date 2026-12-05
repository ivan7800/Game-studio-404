"""Creative handoffs and quarantined assets. Never writes to game worktrees."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import uuid
import studio

KINDS = {
    'sprite': 'Sprites with clear silhouettes, consistent scale, clean alpha and deliberate pixel clusters.',
    'animation': 'Chronological sprite sheet; specify cell dimensions, frame count, pivot, FPS and loop behavior.',
    'environment': 'Readable walkable surfaces, coherent palette, depth and architecture; preserve camera and collision layout.',
    'creature': 'Distinct anatomy, recognizable silhouette, attack telegraphs and readable scale; no generic geometric placeholders.',
    'audio': 'Original audio; specify duration, format, looping and consistent gain; avoid clipping.',
    'model3d': 'Original model; specify polygon budget, scale, materials, UVs and animation requirements.',
    'cover': 'Original cover art, strong composition, readable at thumbnail scale, no borrowed logos.'}
FORMATS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.wav', '.ogg', '.mp3', '.flac', '.glb', '.mp4', '.webm'}
MAX_BYTES = 100 * 1024 * 1024

def area(home, project, section):
    studio.valid_name(project)
    if project not in studio.catalog(home):
        raise ValueError('Proyecto no registrado.')
    if not isinstance(section,str) or not __import__('re').fullmatch(r'[a-z][a-z-]{0,40}',section):
        raise ValueError('Sección creativa inválida.')
    path = home / 'creative' / project / section
    for p in (home/'creative', home/'creative'/project, path):
        if studio.linked(p) or p.resolve().parent != p.parent.resolve():
            raise ValueError('Ruta creativa no segura.')
        p.mkdir(exist_ok=True, parents=True)
    return path

def required(value, label, limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value)>limit or '\x00' in value:
        raise ValueError(f'{label}: texto obligatorio, máximo {limit} caracteres.')
    return value.strip()

def brief(project, kind, description, home=studio.HOME):
    if kind not in KINDS: raise ValueError('Categoría creativa desconocida.')
    description = required(description, 'Descripción')
    # Metadata from a local checkout only; no external calls or changes.
    root = studio.project_path(project, home)
    commit = None
    if (root/'.git').exists(): commit = studio.git(['rev-parse','HEAD'], root)
    parent = area(home,project,'briefs')
    ident = uuid.uuid4().hex
    folder = parent/ident
    folder.mkdir()
    record = {'schema':1,'id':ident,'project':project,'kind':kind,'description':description,'commit':commit,'created':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'DRAFT'}
    studio.write_json(folder/'brief.json', record)
    prompt = f'''# Creative brief 404 — {project}\n\nCategory: {kind}\nSource commit: {commit or 'Not available'}\n\n## Requested direction\n{description}\n\n## Asset requirements\n{KINDS[kind]}\n\n## Execution contract\n- Work only in a user-approved separate OhMyGame workspace. Inspect the existing art direction before generating. Never alter the original game checkout or publish.\n- If using ohmygame-studio MCP, list projects, explicitly open the approved workspace and verify its path. Inspect media models and report provider, costs if known, and capabilities before any paid generation. Ask for approval before generating.\n- Generate original assets; do not copy existing copyrighted characters or logos. Keep originals and record model, provider, source and license/usage terms.\n- Save each output and report workspace-relative paths; for generation jobs use wait_job, never blindly resubmit an unknown result.\n- Import selected files into GAME-STUDIO-404's separate staging library. Validate at gameplay scale, confirm technical specifications and usage rights. No automatic integration or publication.\n'''
    (folder/'PROMPT.md').write_text(prompt,encoding='utf-8')
    return folder

def signature_ok(ext, head):
    if ext=='.png': return head.startswith(b'\x89PNG\r\n\x1a\n')
    if ext in {'.jpg','.jpeg'}: return head.startswith(b'\xff\xd8\xff')
    if ext=='.webp': return head[:4]==b'RIFF' and head[8:12]==b'WEBP'
    if ext=='.gif': return head[:6] in {b'GIF87a',b'GIF89a'}
    if ext=='.wav': return head[:4]==b'RIFF' and head[8:12]==b'WAVE'
    if ext=='.ogg': return head.startswith(b'OggS')
    if ext=='.mp3': return head.startswith(b'ID3') or (len(head)>=2 and head[0]==255 and head[1]&224==224)
    if ext=='.flac': return head.startswith(b'fLaC')
    if ext=='.glb': return head.startswith(b'glTF')
    if ext=='.mp4': return head[4:8]==b'ftyp'
    if ext=='.webm': return head.startswith(b'\x1a\x45\xdf\xa3')
    return False

def stage(project, source, origin, rights, home=studio.HOME):
    origin=required(origin,'Procedencia',1000); rights=required(rights,'Licencia o condiciones',2000)
    src=Path(source).expanduser()
    ext=src.suffix.lower()
    if ext not in FORMATS or studio.linked(src) or not src.is_file():
        raise ValueError('Solo archivos multimedia permitidos, regulares y sin enlaces simbólicos.')
    parent=area(home,project,'assets')
    ident=uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix='.stage-',dir=parent) as tmp:
        dest=Path(tmp)/('asset'+ext); digest=hashlib.sha256(); count=0
        with src.open('rb') as f, dest.open('xb') as out:
            head=f.read(32)
            if not signature_ok(ext,head): raise ValueError('Cabecera incompatible con la extensión.')
            f.seek(0)
            for block in iter(lambda:f.read(1024*1024),b''):
                count+=len(block)
                if count>MAX_BYTES: raise ValueError('Límite de 100 MiB por recurso.')
                digest.update(block); out.write(block)
        record={'schema':1,'id':ident,'project':project,'filename':src.name,'asset':dest.name,'sha256':digest.hexdigest(),'bytes':count,'origin':origin,'rights':rights,'status':'PENDING_REVIEW','created':dt.datetime.now(dt.timezone.utc).isoformat()}
        studio.write_json(Path(tmp)/'metadata.json',record)
        # Atomic directory move; unique destination; nothing is written in the game.
        folder=parent/ident
        Path(tmp).rename(folder)
    return folder

def inventory(project,home=studio.HOME):
    parent=area(home,project,'assets'); records=[]
    for folder in sorted(parent.iterdir()):
        if studio.linked(folder) or not folder.is_dir() or len(folder.name)!=32: continue
        try:
            meta=folder/'metadata.json'
            if studio.linked(meta) or not meta.is_file() or meta.stat().st_size>65536: raise ValueError('Metadatos no regulares o demasiado grandes')
            r=json.loads(meta.read_text(encoding='utf-8'))
            if r['id']!=folder.name or r['project']!=project or r['asset'] not in {'asset'+ext for ext in FORMATS}: raise ValueError('metadata inválida')
            file=folder/r['asset']; h=hashlib.sha256()
            if studio.linked(file) or not file.is_file() or file.stat().st_size>MAX_BYTES: raise ValueError('Archivo no regular o demasiado grande')
            if type(r['bytes']) is not int or not 0<=r['bytes']<=MAX_BYTES: raise ValueError('Tamaño de metadatos inválido')
            with file.open('rb') as f:
                count=0
                for block in iter(lambda:f.read(1024*1024),b''):
                    count+=len(block)
                    if count>MAX_BYTES: raise ValueError('Recurso demasiado grande')
                    h.update(block)
            r['integrity']='OK' if h.hexdigest()==r['sha256'] and file.stat().st_size==r['bytes'] else 'MISMATCH'
            records.append(r)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            records.append({'id':folder.name,'integrity':'ERROR','error':str(exc)})
    return records
