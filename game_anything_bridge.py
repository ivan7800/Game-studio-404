"""OMEGA-404: optional Game-Anything verification bridge, not a release gate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import studio
import swarm_bridge

UPSTREAM = 'https://github.com/HKUDS/Game-Anything'
PIN = '5385cdc91bf689bab9e91b7a0bc9b7df40207bcd'
LIMIT = 16 * 1024 * 1024
STATUSES = {'PASS', 'FAIL', 'NOT_RUN', 'NOT_APPLICABLE'}
HEX = re.compile(r'[a-f0-9]{64}\Z')

def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Clave JSON duplicada.')
        result[key] = value
    return result

def reject_constant(value):
    raise ValueError('Constante JSON no válida.')

def summarize(raw):
    if not isinstance(raw, bytes) or len(raw) > LIMIT:
        raise ValueError('Informe demasiado grande o inválido.')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)
    if not isinstance(data, dict) or data.get('scope') != 'full':
        raise ValueError('Se requiere un informe completo, no un subconjunto.')
    digest = data.get('buildDigest')
    if not isinstance(digest, str) or not HEX.fullmatch(digest):
        raise ValueError('buildDigest inválido.')
    suites = data.get('suites')
    if not isinstance(suites, dict) or not 1 <= len(suites) <= 100:
        raise ValueError('Colección de suites inválida.')
    checks = {}
    for name, suite in suites.items():
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}', name):
            raise ValueError('Nombre de suite inválido.')
        if not isinstance(suite, dict) or not isinstance(suite.get('status'), str):
            raise ValueError('Estado de suite inválido.')
        status = suite['status']
        if status not in STATUSES:
            raise ValueError('Estado de suite desconocido; revisa la versión del proveedor.')
        checks[name] = status
    counts = {status: list(checks.values()).count(status) for status in sorted(STATUSES)}
    return {'source': 'Game-Anything', 'scope': 'full', 'build_digest': digest,
            'report_sha256': hashlib.sha256(raw).hexdigest(),
            'suites': checks, 'counts': counts,
            'status': 'FAIL_REPORTED' if counts['FAIL'] else 'REVIEW_REQUIRED',
            'note': 'Datos del proveedor; no certifican autenticidad, cobertura, calidad artística ni permiso de publicación.'}

def inspect(path):
    with Path(path).open('rb') as f:
        return summarize(f.read(LIMIT + 1))

def harness_path(path):
    root = Path(path).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Selecciona el checkout de Game-Anything.')
    origin = studio.git(['remote', 'get-url', 'origin'], root)
    if origin.removesuffix('.git') != UPSTREAM:
        raise ValueError('Origen Game-Anything inesperado.')
    if studio.git(['rev-parse', 'HEAD'], root) != PIN:
        raise ValueError('La revisión del harness no coincide con la fijada.')
    if studio.git(['status', '--porcelain', '--untracked-files=all'], root):
        raise ValueError('Checkout del harness con cambios.')
    entry = root / 'harness' / 'cli' / 'ga.mjs'
    if not entry.is_file() or entry.resolve() != entry or any(studio.linked(p) for p in (entry, entry.parent, entry.parent.parent)):
        raise ValueError('CLI del harness no disponible o enlazada.')
    return root, entry

def run(project, harness, output, *, trusted=False, home=studio.HOME):
    if not trusted:
        raise ValueError('Revisa el juego, el harness y sus dependencias; autoriza con --trust-execution.')
    if not sys.platform.startswith('linux'):
        raise ValueError('Ejecuta el harness desde Linux/WSL. En Windows puedes inspeccionar el JSON.')
    repo, commit = swarm_bridge.context(project, home)
    game = studio.project_path(project, home).resolve()
    if not (game / 'ga.json').is_file() or studio.linked(game / 'ga.json'):
        raise ValueError('El juego necesita un ga.json y la Game API adaptada.')
    root, entry = harness_path(harness)
    if game.is_relative_to(root) or root.is_relative_to(game):
        raise ValueError('Usa checkouts independientes.')
    node = shutil.which('node')
    if not node:
        raise ValueError('Node.js no disponible.')
    version = studio.command([node, '--version'], timeout=15)
    if version.returncode or not studio.version_at_least(version.stdout.strip(), (20, 10, 0)):
        raise ValueError('Se requiere Node.js 20.10 o posterior.')
    dest = Path(output).resolve()
    if dest.is_relative_to(game) or dest.is_relative_to(root):
        raise ValueError('Guarda evidencias fuera de ambos checkouts.')
    dest.mkdir(mode=0o700, parents=False, exist_ok=False)
    # No shell, no auto-install, no policy auto-approval. Trusted local execution is not a sandbox.
    result = None
    try:
        with (dest / 'report.json').open('xb') as stdout, (dest / 'stderr.log').open('xb') as stderr:
            result = subprocess.run([node, str(entry), 'verify', str(game), '--json',
                                     '--evidence-dir', str(dest / 'evidence')],
                                    cwd=root, stdin=subprocess.DEVNULL, stdout=stdout,
                                    stderr=stderr, timeout=900, check=False)
        summary = inspect(dest / 'report.json')
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as exc:
        # Keep incomplete execution evidence and never reinterpret it as a pass.
        summary = {'status': 'EXECUTION_REVIEW_REQUIRED', 'reason': type(exc).__name__}
    summary.update(repository=repo, commit=commit, harness_commit=PIN,
                   exit_code=None if result is None else result.returncode, execution='LOCAL_TRUSTED')
    try:
        unchanged = swarm_bridge.context(project, home) == (repo, commit)
    except (ValueError, RuntimeError, OSError):
        unchanged = False
    summary['checkout_unchanged'] = unchanged
    if not unchanged or result is None or result.returncode not in (0, 1):
        summary['status'] = 'EXECUTION_REVIEW_REQUIRED'
    with (dest / 'summary.json').open('x', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    a = sub.add_parser('inspect'); a.add_argument('report')
    a = sub.add_parser('run'); a.add_argument('project'); a.add_argument('harness'); a.add_argument('output')
    a.add_argument('--trust-execution', action='store_true')
    args = parser.parse_args(argv)
    try:
        info = inspect(args.report) if args.action == 'inspect' else run(
            args.project, args.harness, args.output, trusted=args.trust_execution)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 1 if info['status'] in {'FAIL_REPORTED','EXECUTION_REVIEW_REQUIRED'} else 2
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
