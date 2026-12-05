"""RC25: isolated, immutable playable snapshot of an unsaved level draft."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import uuid
import webbrowser

import combat
import asset_studio
import atmosphere
import creative
import designer
import runtime
import studio
import verify_export
import world_builder as world


def linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)() or (path.exists() and bool(getattr(path.lstat(), 'st_file_attributes', 0) & 0x400))


def safe_path(path):
    if any(linked(p) for p in (path, *path.parents)):
        raise ValueError('Ruta de vista previa enlazada.')
    return path


def prepare(project, draft, *, home=studio.HOME, sprites=None, audio_revision=None, rights_reviewed=False):
    """Use the real runtime exporter in a disposable workspace; never save the draft."""
    sprites = {} if sprites is None else sprites
    if not isinstance(sprites,dict) or len(sprites)>100:raise ValueError("Asignaciones de sprites inválidas.")
    if (sprites or audio_revision) and rights_reviewed is not True:raise ValueError("Revisa derechos y confirma los recursos de vista previa.")
    home = Path(home).absolute()
    name = studio.valid_name(project)
    url = studio.repo_url(studio.catalog(home)[name])
    source = json.loads(designer.canonical(draft))
    check = world.validate(source, project, home)
    if check['errors']:
        raise ValueError('Corrige la topología: ' + '; '.join(check['errors'][:8]))
    m = copy.deepcopy(source)
    binding = m['gdd']
    m['gdd'] = None
    exits = [e['ref'] for e in m['entities'] if e['kind'] == 'exit' and e['ref']]
    for e in m['entities']:
        if e['kind'] == 'exit': e['ref'] = ''
    required = {}
    for e in m['entities']:
        if e['kind'] in ('enemy', 'boss'):
            if e['ref'] in required and required[e['ref']] != e['kind']:
                raise ValueError('Una referencia no puede ser enemigo y jefe a la vez.')
            required[e['ref']] = e['kind']
    if sum(e['kind'] in ('enemy','boss') for e in m['entities']) > 40:
        raise ValueError('Máximo 40 enemigos y jefes por nivel en Runtime.')
    profile_path = safe_path(home/'creative'/project/'combat')
    records = combat.listing(project,home) if profile_path.is_dir() else []
    selected = {}; profiles = []
    for key,kind in sorted(required.items()):
        match = next((r for r in records if r['profile']['id']==key and r['profile']['kind']==kind and
                      (r['profile']['gdd'] or {}).get('revision') == (binding or {}).get('revision')), None)
        if match:
            profile=copy.deepcopy(match['profile']);profile['gdd']=None
            selected[key]={'source':'REVISION','revision':match['id'],'sha256':match['sha256']}
        else:
            profile=combat.template(kind); profile['id']=key
            distances=[combat.distance((e['x'],e['y']),p) for e in m['entities'] if e['ref']==key for p in e['patrol']]
            profile['leash']=max([profile['leash'],*distances])
            selected[key]={'source':'REFERENCE_TEMPLATE'}
        profiles.append(profile)
    parent=safe_path(home/'previews'/name);parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.preview-',dir=parent) as tmp:
        work=Path(tmp)/'workspace'; studio.write_json(work/'catalog.json',{name:url})
        mr=world.save(name,m,home=work)
        revisions=[combat.save(name,p,home=work)['id'] for p in profiles]
        # Re-stage only verified, explicitly selected media into the isolated workspace.
        imported={}; audio={}; media_sources={}
        if set(sprites)-(runtime.SPRITES|set(required)):raise ValueError('Rol de sprite desconocido.')
        for role,ident in sprites.items():
            if ident not in imported:
                image,meta=asset_studio.load(project,ident,home)
                if max(image.size)>512:raise ValueError('Sprite superior a 512 × 512.')
                file=Path(tmp)/'sprite.png';image.save(file)
                imported[ident]=creative.stage(name,file,'Vista previa de '+ident+'; SHA256='+meta['sha256'],meta['rights'],work).name
            media_sources[role]=ident
        if audio_revision:
            record=atmosphere.load(project,audio_revision,home);profile=copy.deepcopy(record['profile'])
            binding=profile['map']
            if binding and binding['sha256']!=hashlib.sha256(designer.canonical(source)).hexdigest():raise ValueError('La atmósfera corresponde a otro mapa o a un borrador diferente. Usa un perfil sin vínculo o guarda y vincula la revisión actual.')
            profile['map']=None
            for row in profile['layers']+profile['events']:
                ident=row['asset']
                if not ident:raise ValueError('Falta audio para '+row['id'])
                if ident not in imported:
                    path,meta,content=atmosphere.asset(project,ident,home)
                    file=Path(tmp)/('audio'+path.suffix);file.write_bytes(content)
                    imported[ident]=creative.stage(name,file,'Vista previa de '+ident+'; SHA256='+meta['sha256'],meta['rights'],work).name
                row['asset']=imported[ident]
            # Bind to the temporary map before validation (positional audio requires it).
            profile['map']={'revision':mr['id'],'sha256':mr['sha256']}
            audio[m['id']]=atmosphere.save(name,profile,home=work)['id']
        exported=runtime.export(name,{'maps':[mr['id']],'combat':revisions,'atmosphere':audio,'sprites':{k:imported[v] for k,v in sprites.items()},'player':{'health':120,'damage':20}},rights_reviewed=rights_reviewed,home=work)
        # Label the build explicitly; the canonical runtime is never modified.
        html=exported/'index.html'; text=html.read_text(encoding='utf-8')
        text=text.replace('PROTOTIPO · MOTOR DUAL','VISTA PREVIA AISLADA · MOTOR DUAL').replace('Runtime de referencia · Atlas pixel art de referencia · RC9 · Sin servicios externos','Vista previa de borrador · Salidas locales · '+('Sprites seleccionados' if sprites else 'Atlas de referencia')+' · '+('Audio seleccionado' if audio else 'Sin audio personalizado'))
        html.write_text(text,encoding='utf-8')
        manifest=json.loads((exported/'manifest.json').read_text(encoding='utf-8'))
        manifest['files']['index.html']=hashlib.sha256(html.read_bytes()).hexdigest()
        studio.write_json(exported/'manifest.json',manifest)
        integrity=verify_export.verify(exported)
        result=Path(tmp)/'result';result.mkdir();shutil.move(str(exported),str(result/'build'))
        ident=uuid.uuid4().hex; target=parent/ident
        report={'schema':1,'id':ident,'project':name,'draft_sha256':hashlib.sha256(designer.canonical(source)).hexdigest(),
                'status':'PREVIEW_READY_NOT_PLAYTESTED','topology':check,'profiles':selected,'redirected_exits':exits,
                'integrity':integrity,'media':{'sprites':media_sources,'audio_revision':audio_revision},'limitations':['Un solo nivel; todas las salidas terminan la vista previa.',
                'Sprites seleccionados o atlas de referencia; audio solo si se selecciona. Vida 120; daño 20.',
                'Perfiles guardados compatibles o plantillas de referencia identificadas en el informe.',
                'No guarda revisiones del proyecto ni certifica jugabilidad o publicación.']}
        studio.write_json(result/'report.json',report)
        result.rename(target)
    return target


def open_preview(folder):
    folder=safe_path(Path(folder).absolute()); build=safe_path(folder/'build')
    verify_export.verify(build)
    return webbrowser.open((build/'index.html').as_uri())


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project');p.add_argument('draft',type=Path);p.add_argument('--open',action='store_true');a=p.parse_args(argv)
    if a.draft.stat().st_size>designer.MAX_BYTES: p.error('Borrador demasiado grande')
    folder=prepare(a.project,json.loads(a.draft.read_text(encoding='utf-8-sig')))
    print(folder)
    if a.open and not open_preview(folder):return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
