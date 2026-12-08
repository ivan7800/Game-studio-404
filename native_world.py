"""Shared map construction and static isometric preview of Rust export geometry."""
import world_builder as world
import native_project_exchange as exchange

def rooms(count, *, theme='archive'):
    if type(count) is not int or count not in (2,3,4):
        raise ValueError('Selecciona entre dos y cuatro salas')
    if theme not in ('archive','bunker','dungeon'):
        raise ValueError('Estilo desconocido')
    # 7x9 rooms share a one-cell dividing wall; every partition has a 2-cell opening.
    w=6*count+1;h=9
    d=world.template(w,h)
    d['title']={'archive':'Archivo modular','bunker':'Búnker modular','dungeon':'Mazmorra modular'}[theme]
    rows=[list(r) for r in d['tiles']]
    for i in range(1,count):
        x=i*6
        for y in range(1,h-1):
            rows[y][x]='.' if y in (4,5) else '#'
    # Optional architecture only; no new tile types or implicit obstacles in paths.
    if theme in ('bunker','dungeon'):
        for i in range(count):
            for x,y in ((6*i+2,2),(6*i+4,6)):
                rows[y][x]='#'
    if theme=='dungeon':
        for i in range(count):
            rows[2][6*i+4]='#'
    d['tiles']=[''.join(r) for r in rows]
    check=world.validate(d)
    if check['errors']:
        raise ValueError('Generador produjo mapa inválido')
    return d

def _shade(rgb, factor):
    return '#'+''.join(f'{max(0,min(255,round(c*255*factor))):02x}' for c in rgb)

def project_faces(data, *, wall_height=3.0, allow_adaptation=False):
    """Orthographic projection, not a 3D renderer. Faces derive from exact export AABBs."""
    project,report=exchange.convert(data,wall_height=wall_height,allow_adaptation=allow_adaptation)
    objects=project['scenes'][0]['objects']
    def iso(v):
        x,y,z=v
        return (x-z,(x+z)*0.5-y)
    faces=[]
    # Whole ground first; use stable painter order on remaining boxes.
    ordered=sorted(objects,key=lambda o:(o['name']!='Ground' or o['kind']!='Solid',
                     o['position'][0]+o['position'][2],o['id']))
    for o in ordered:
        x,y,z=o['position'];sx,sy,sz=o['size']
        a,b=x-sx/2,x+sx/2;c,d=y-sy/2,y+sy/2;e,f=z-sz/2,z+sz/2
        top=((a,d,e),(b,d,e),(b,d,f),(a,d,f))
        sides=((1,((b,c,e),(b,c,f),(b,d,f),(b,d,e)),.70),
               (2,((a,c,f),(b,c,f),(b,d,f),(a,d,f)),.84),
               (0,top,1.0))
        for _,verts,factor in sides:
            faces.append({'id':o['id'],'kind':o['kind'],'points':[iso(v) for v in verts],
                          'color':_shade(o['color'],factor)})
    pts=[p for face in faces for p in face['points']]
    return {'faces':faces,'bounds':(min(x for x,y in pts),min(y for x,y in pts),
                                   max(x for x,y in pts),max(y for x,y in pts)),
            'report':report,'project':project}
