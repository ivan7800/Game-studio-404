"""OMEGA ART-DIRECTOR: bounded, read-only raster audit of a Git project."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import warnings

from PIL import Image, UnidentifiedImageError
import studio

FORMATS={'.png': 'PNG', '.jpg': 'JPEG', '.jpeg': 'JPEG', '.gif': 'GIF', '.webp': 'WEBP'}
MAX_FILES=500
MAX_BYTES=16*1024*1024
MAX_TOTAL=128*1024*1024
MAX_PIXELS=8_000_000
MAX_DECODE_PIXELS=32_000_000
MAX_PROFILE=128*1024
MAX_FRAMES=60
MAX_COLORS=256

def require(condition,message):
    if not condition: raise ValueError(message)

def path_name(value):
    return (isinstance(value,str) and 0<len(value)<=500 and '\\' not in value and
            not any(ord(c)<32 for c in value) and
            not any(p in ('','.','..') for p in value.split('/')) and
            not PurePosixPath(value).is_absolute() and ':' not in value)

def integer(value,lo,hi):
    return type(value) is int and lo<=value<=hi

def normalize_profile(data):
    require(isinstance(data,dict) and set(data)<= {'schema','assets'} and
            type(data.get('schema')) is int and data['schema']==1,'Perfil inválido')
    assets=data.get('assets')
    require(isinstance(assets,dict) and len(assets)<=MAX_FILES,'Recursos de perfil inválidos')
    result={}
    for name,r in assets.items():
        require(path_name(name) and Path(name).suffix.lower() in FORMATS,'Ruta raster inválida')
        require(isinstance(r,dict) and set(r)<= {'width','height','columns','rows','max_colors','allow_empty_cells'},'Regla inválida')
        for k in ('width','height'):
            if k in r: require(integer(r[k],1,8192),'Dimensión inválida')
        for k in ('columns','rows'):
            if k in r: require(integer(r[k],1,64),'Cuadrícula inválida')
        require(('columns' in r)==('rows' in r) and r.get('columns',1)*r.get('rows',1)<=1024,'Cuadrícula incompleta o excesiva')
        if 'max_colors' in r: require(integer(r['max_colors'],1,MAX_COLORS),'Límite de colores inválido')
        if 'allow_empty_cells' in r:
            require(type(r['allow_empty_cells']) is bool and 'columns' in r,'Regla de celdas inválida')
        result[name]=dict(r)
    return result

def load_profile(path):
    if path is None:return {}
    with Path(path).open('rb') as f:raw=f.read(MAX_PROFILE+1)
    require(len(raw)<=MAX_PROFILE,'Perfil demasiado grande')
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'Clave duplicada en perfil')
            d[k]=v
        return d
    return normalize_profile(json.loads(raw.decode('utf-8'),object_pairs_hook=pairs))

def issue(code,level,path,**details):
    return {'code':code,'level':level,'path':path,**details}

def safe_path(root,name):
    if not path_name(name):return None
    p=root/name
    if not p.resolve().is_relative_to(root):return None
    if any(studio.linked(q) for q in (p,*p.parents) if q!=root and q.is_relative_to(root)):return None
    return p if p.is_file() else None

def analyze_image(raw,name,rule,remaining_pixels):
    findings=[];suffix=Path(name).suffix.lower()
    def add(code,level,**kw):findings.append(issue(code,level,name,**kw))
    with warnings.catch_warnings():
        warnings.simplefilter('error',Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw)) as im:
            w,h=im.size
            if w*h>MAX_PIXELS or w*h>remaining_pixels:
                return None,[issue('PIXEL_LIMIT','review',name,width=w,height=h)],0
            fmt=im.format
            # Only approved codecs are decoded, regardless of filename.
            if fmt not in FORMATS.values():
                return None,[issue('UNSUPPORTED_CODEC','review',name,format=fmt)],0
            if fmt!=FORMATS[suffix]:add('FORMAT_MISMATCH','block',expected=FORMATS[suffix],actual=fmt)
            for k,v in (('width',w),('height',h)):
                if k in rule and rule[k]!=v:add('DIMENSION_MISMATCH','review',axis=k,expected=rule[k],actual=v)
            count=getattr(im,'n_frames',1)
            rec={'path':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
                 'width':w,'height':h,'format':fmt,'frames':count,'decoded_frames':0}
            if count>MAX_FRAMES or w*h*count>remaining_pixels:
                add('ANIMATION_LIMIT','review',frames=count)
                return rec,findings,0
            # Pillow verify plus complete pixel decode detects many truncated/corrupt files.
            im.verify()
        with Image.open(io.BytesIO(raw)) as im:
            visible=[];partial=[];durations=[]
            for index in range(count):
                im.seek(index)
                rgba=im.convert('RGBA')
                hist=rgba.getchannel('A').histogram()
                visible.append(w*h-hist[0]);partial.append(sum(hist[1:255]))
                durations.append(im.info.get('duration'))
                if count==1:
                    # Canonicalize invisible RGB before measuring exact visible colors or duplicate pixels.
                    mask=rgba.getchannel('A').point(lambda a:255 if a else 0)
                    canonical=Image.new('RGBA',(w,h))
                    canonical.paste(rgba,(0,0),mask)
                    rec['pixel_sha256']=hashlib.sha256(f'{w}x{h}:'.encode()+canonical.tobytes()).hexdigest()
                    colors=canonical.getcolors(MAX_COLORS+1)
                    n=None if colors is None else sum(1 for _,c in colors if c[3]!=0)
                    rec['visible_rgba_colors']=n if n is not None else f'>{MAX_COLORS}'
                    if 'max_colors' in rule and (n is None or n>rule['max_colors']):
                        add('COLOR_LIMIT','review',limit=rule['max_colors'],observed=rec['visible_rgba_colors'])
                    if 'columns' in rule:
                        cols,rows=rule['columns'],rule['rows']
                        if w%cols or h%rows:add('GRID_MISMATCH','review',columns=cols,rows=rows)
                        else:
                            cw,ch=w//cols,h//rows
                            empty=[y*cols+x for y in range(rows) for x in range(cols)
                                   if mask.crop((x*cw,y*ch,(x+1)*cw,(y+1)*ch)).getbbox() is None]
                            rec['grid']={'cell':[cw,ch],'empty_cells':empty}
                            if empty and not rule.get('allow_empty_cells',False):add('EMPTY_CELLS','review',count=len(empty))
                rec['decoded_frames']+=1
            if count>1 and ('columns' in rule or 'max_colors' in rule):
                add('STATIC_RULE_NOT_APPLIED','review')
            rec.update(visible_pixels_min=min(visible),visible_pixels_max=max(visible),
                       partial_alpha_pixels_max=max(partial),frame_durations_ms=durations)
            if not any(visible):add('FULLY_TRANSPARENT','review')
            if count>1 and any(v==0 for v in visible):add('TRANSPARENT_ANIMATION_FRAME','review')
            if count>1 and any(not isinstance(d,(int,float)) or d<=0 for d in durations):
                add('FRAME_TIMING_REVIEW','review')
    return rec,findings,w*h*count

def scan(root,paths,rules=None):
    root=Path(root).resolve(strict=True)
    rules=normalize_profile({'schema':1,'assets':rules or {}})
    candidates=sorted(set(n for n in paths if isinstance(n,str) and Path(n).suffix.lower() in FORMATS))
    rows=[];findings=[];bytes_read=0;pixels=0;partial=False;raw_hashes={};pixel_hashes={}
    if len(candidates)>MAX_FILES:
        partial=True;findings.append(issue('FILE_LIMIT','review','',omitted=len(candidates)-MAX_FILES))
    for name in candidates[:MAX_FILES]:
        try:
            p=safe_path(root,name)
            if p is None:
                partial=True;findings.append(issue('UNSAFE_OR_MISSING','review',name));continue
            with p.open('rb') as f:raw=f.read(min(MAX_BYTES,MAX_TOTAL-bytes_read)+1)
            if len(raw)>MAX_BYTES or len(raw)>MAX_TOTAL-bytes_read:
                partial=True;findings.append(issue('BYTE_LIMIT','review',name));continue
            bytes_read+=len(raw)
            rec,extra,decoded=analyze_image(raw,name,rules.get(name,{}),MAX_DECODE_PIXELS-pixels)
            findings.extend(extra);pixels+=decoded
            if rec is None or rec['decoded_frames']!=rec['frames']:partial=True
            if rec is not None:
                rows.append(rec);raw_hashes.setdefault(rec['sha256'],[]).append(name)
                if 'pixel_sha256' in rec:pixel_hashes.setdefault(rec['pixel_sha256'],[]).append(name)
        except (OSError,ValueError,TypeError,SyntaxError,Image.DecompressionBombWarning,Image.DecompressionBombError,UnidentifiedImageError):
            partial=True;findings.append(issue('DECODE_ERROR','block',name))
    for name in sorted(set(rules)-set(candidates)):
        findings.append(issue('EXPECTED_ASSET_MISSING','review',name))
    for groups,code in ((raw_hashes,'EXACT_DUPLICATE'),(pixel_hashes,'PIXEL_DUPLICATE')):
        for group in groups.values():
            if len(group)>1:findings.append(issue(code,'info',group[0],paths=group))
    return {'schema':1,'status':'BLOCKED' if any(f['level']=='block' for f in findings) else 'REVIEW_REQUIRED',
            'coverage':'partial' if partial else 'bounded','eligible':len(candidates),'inspected':len(rows),
            'decoded_pixels':pixels,'bytes_read':bytes_read,'assets':rows,'findings':findings,
            'note':'Raster técnico; no evalúa composición, estilo, contraste en contexto, derechos ni jugabilidad. No modifica archivos.'}

def run(project,profile=None,home=studio.HOME):
    root=studio.project_path(project,home).resolve()
    require(root.is_dir() and (root/'.git').exists() and not studio.linked(root/'.git'),'Clona primero el proyecto.')
    commit=studio.git(['rev-parse','HEAD'],root)
    dirty=bool(studio.git(['status','--porcelain','--untracked-files=all'],root))
    report=scan(root,studio.git_file_names(root,untracked=True),load_profile(profile))
    end=studio.git(['rev-parse','HEAD'],root)
    end_dirty=bool(studio.git(['status','--porcelain','--untracked-files=all'],root))
    report.update(project=project,commit=commit,end_commit=end,dirty=dirty,end_dirty=end_dirty)
    if dirty or end_dirty or commit!=end:
        report['coverage']='partial'
        report['findings'].append(issue('CHECKOUT_NOT_STABLE','review',''))
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project');p.add_argument('--profile')
    a=p.parse_args(argv)
    try:
        report=run(a.project,a.profile)
        print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
        return 1 if report['status']=='BLOCKED' else 2
    except (ValueError,OSError,RuntimeError) as e:
        print('ERROR: '+str(e),file=sys.stderr);return 1

if __name__=='__main__':sys.exit(main())
