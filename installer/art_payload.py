"""Optional offline artist runtime payload. Only locked browser bundles and notices."""
import json
from pathlib import Path

ART="docs/visual-prompt-engine/visual-engine"
PACKAGES=(
    ("", "konva", "10.13.0", "konva.min.js"),
    ("", "animejs", "4.2.2", "dist/bundles/anime.umd.min.js"),
    ("sprite", "gifenc", "1.0.3", "dist/gifenc.esm.js"),
    ("graphics", "two.js", "0.8.24", "build/two.min.js"),
)
def checked(root, path):
    if not path.is_file() or not path.resolve().is_relative_to(root) or any(p.is_symlink() or getattr(p,"is_junction",lambda:False)() for p in (path,*path.parents) if p.is_relative_to(root)):
        raise ValueError("Recurso artístico ausente o enlazado: "+str(path))
    return path

def payload(root):
    root=Path(root).resolve()
    for folder,name,version,bundle in PACKAGES:
        parent=root/ART/folder
        lock=json.loads(checked(root,parent/"package-lock.json").read_text(encoding="utf-8"))
        entry=lock["packages"]["node_modules/"+name]
        if entry.get("version")!=version or entry.get("license")!="MIT" or not entry.get("integrity","").startswith("sha512-"):
            raise ValueError("Lock artístico inesperado: "+name)
        pkg=parent/"node_modules"/name
        manifest=checked(root,pkg/"package.json")
        meta=json.loads(manifest.read_text(encoding="utf-8"))
        if meta.get("name")!=name or meta.get("version") not in (version,"v"+version) or meta.get("license")!="MIT":
            raise ValueError("Paquete artístico inesperado: "+name)
        licenses=[p for p in pkg.iterdir() if p.name.casefold() in ("license","license.md","license.txt","licence","licence.md","licence.txt","copying")]
        if not licenses:
            raise ValueError("No se encontró el texto de licencia distribuible: "+name)
        for p in (manifest,checked(root,pkg/bundle),*(checked(root,x) for x in sorted(licenses))):
            yield p.relative_to(root).as_posix(),p
