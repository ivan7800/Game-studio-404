"""RC28: accessible navigation helpers. Finding a tool never executes it."""
import unicodedata

PALETTE = {'bg':'#10151f','panel':'#181f2c','surface':'#222d3e','text':'#edf3fc','muted':'#a9b9ce','accent':'#70e1ce','select':'#245566','border':'#40516a','danger':'#ffb3aa','warning':'#ffd78a'}


def normalize(text):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c)).split())


def find_tools(query, modules, actions):
    """Return (module, action or None, display) in stable module order."""
    tokens=normalize(query).split(); results=[]
    for module,(label,description) in modules.items():
        rows=[(None,label)]+[(action,label+'  /  '+action) for action in actions.get(module,())]
        for action,title in rows:
            hay=normalize(' '.join((module,title,description)))
            if all(word in hay for word in tokens):results.append((module,action,title))
    return results


def action_columns(width):
    return 3 if width>=1050 else 2 if width>=570 else 1


def status_tag(state):
    return {'LOCAL':'local','DIRECTORIO EXISTENTE':'review','SIN CLONAR':'pending','RUTA INSEGURA':'danger'}.get(state,'pending')


def matches_asset(record, query='', kind='Todos', integrity='Todos'):
    filename=record.get('filename',record.get('id',''))
    fmt=record.get('asset','').rsplit('.',1)[-1].upper()
    category='Imagen' if fmt in {'PNG','JPG','JPEG','WEBP','GIF','SVG'} else 'Audio' if fmt in {'WAV','OGG','MP3','FLAC'} else 'Vídeo / 3D' if fmt in {'MP4','WEBM','GLB','GLTF','OBJ','FBX'} else 'Otros'
    return (all(t in normalize(filename+' '+fmt+' '+record.get('id','')) for t in normalize(query).split()) and (kind=='Todos' or kind==category) and (integrity=='Todos' or (record.get('integrity')=='OK')==(integrity=='Íntegro')))
