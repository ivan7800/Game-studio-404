"""RC24: pure draft operations for the existing map v1 contract."""
from collections import deque
from copy import deepcopy
import world_builder as world


class History:
    def __init__(self, limit=40):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Límite de historial inválido')
        self.limit=limit
        self.past=[]
        self.future=[]

    def record(self, before):
        self.past.append(deepcopy(before))
        self.past=self.past[-self.limit:]
        self.future.clear()

    def undo(self, current):
        if not self.past: return current
        self.future.append(deepcopy(current))
        return self.past.pop()

    def redo(self, current):
        if not self.future: return current
        self.past.append(deepcopy(current))
        self.past=self.past[-self.limit:]
        return self.future.pop()


def point(data, xy):
    if not isinstance(xy,(tuple,list)) or len(xy)!=2:
        raise ValueError('Coordenadas inválidas')
    return world.coord(*xy,data['width'],data['height'])


def paint(data, changes):
    """Atomic copy; no tile operation can bury an entity or a patrol waypoint."""
    protected={(e['x'],e['y']) for e in data['entities']}
    protected.update(tuple(p) for e in data['entities'] for p in e['patrol'])
    cells={}
    for xy,tile in changes.items():
        xy=point(data,xy)
        if tile not in world.TILES: raise ValueError('Material inválido')
        if xy in protected and tile not in world.WALKABLE:
            raise ValueError('La operación bloquearía una entidad o patrulla.')
        cells[xy]=tile
    out=deepcopy(data)
    rows=[list(r) for r in data['tiles']]
    for (x,y),tile in cells.items(): rows[y][x]=tile
    out['tiles']=[''.join(r) for r in rows]
    return out


def rectangle(data, a, b, tile='.', room=False):
    x,y=point(data,a); u,v=point(data,b)
    x0,x1=sorted((x,u)); y0,y1=sorted((y,v))
    if room and (x1-x0<2 or y1-y0<2):
        raise ValueError('Habitación: mínimo 3 × 3 casillas.')
    return paint(data,{(i,j):('#' if i in (x0,x1) or j in (y0,y1) else '.') if room else tile
                       for j in range(y0,y1+1) for i in range(x0,x1+1)})


def fill(data, xy, tile):
    x,y=point(data,xy); old=data['tiles'][y][x]
    if tile not in world.TILES: raise ValueError('Material inválido')
    if old==tile:return deepcopy(data)
    queue=deque([(x,y)]); seen={(x,y)}
    while queue:
        x,y=queue.popleft()
        for a,b in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if 0<=a<data['width'] and 0<=b<data['height'] and (a,b) not in seen and data['tiles'][b][a]==old:
                seen.add((a,b));queue.append((a,b))
    return paint(data,{p:tile for p in seen})


def move(data, ident, xy):
    x,y=point(data,xy)
    entity=next((e for e in data['entities'] if e['id']==ident),None)
    if entity is None: raise ValueError('Selecciona una entidad existente.')
    if data['tiles'][y][x] not in world.WALKABLE or any(e['id']!=ident and (e['x'],e['y'])==(x,y) for e in data['entities']):
        raise ValueError('Destino ocupado o no transitable.')
    # Waypoints are absolute coordinates; keep them, reject a disconnected patrol.
    if entity['patrol']:
        reachable=world.flood(data['tiles'],(x,y))
        if any(tuple(p) not in reachable for p in entity['patrol']):
            raise ValueError('El destino desconecta la patrulla.')
    out=deepcopy(data)
    next(e for e in out['entities'] if e['id']==ident).update(x=x,y=y)
    return out


def overlay(data):
    """Static grid only: no key, door condition, hitbox or runtime physics simulation."""
    blocked={(x,y) for y,row in enumerate(data['tiles']) for x,t in enumerate(row) if t not in world.WALKABLE}
    spawns=[(e['x'],e['y']) for e in data['entities'] if e['kind']=='spawn']
    reachable=world.flood(data['tiles'],spawns[0]) if len(spawns)==1 else set()
    unreachable={(x,y) for y,row in enumerate(data['tiles']) for x,t in enumerate(row) if t in world.WALKABLE and (x,y) not in reachable}
    return {'blocked':blocked,'reachable':reachable,'unreachable':unreachable,'spawn_valid':len(spawns)==1}
