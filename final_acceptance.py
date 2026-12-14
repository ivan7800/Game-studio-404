"""RC20: safe acceptance probes; never certify GOLD or publish automatically."""
import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid
import studio
import mcp_probe
import playtest

ROOT = Path(__file__).resolve().parent
MANUAL = ('windows_11_install_upgrade_uninstall', 'physical_gui_gamepad_audio_art_performance',
          'codex_real_task', 'rea_optional_contract', 'ohmygame_real_playtest_and_paid_generation',
          'github_test_repo_actions_pages', 'dependency_vulnerability_and_license_review', 'authenticode', 'omega_game_anything_live_harness', 'omega_opengame_live_mcp',
          'omega_real_game_adapters_and_human_balance', 'omega_token_savings_benchmark', 'godot_windows_export_runtime', 'godot_web_export_runtime',
          'godot_real_game_integration', 'godot_physical_controller_visual_audio', 'external_ecosystem_adapters', 'mandatory_release_guard_integration')


def result(status, **details):
    return {'status': status, **details}


def tool(name):
    exe = shutil.which(name)
    if not exe:
        return result('BLOCKED', reason='No disponible en PATH')
    if Path(exe).suffix.lower() in {'.cmd', '.bat', '.ps1'}:
        return result('PARTIAL', reason='Solo shim; ejecución directa no validada')
    try:
        r = subprocess.run([exe, '--version'], capture_output=True, timeout=15, check=False)
        return result('PASS' if r.returncode == 0 else 'FAIL', exit_code=r.returncode,
                      scope='Solo disponibilidad y código de salida; no prueba funcional')
    except (OSError, subprocess.TimeoutExpired):
        return result('FAIL', reason='No se pudo ejecutar --version')


def dependencies():
    versions = {}
    for line in (ROOT / 'requirements.txt').read_text(encoding='utf-8').splitlines():
        name, expected = line.split('==', 1)
        try: actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: actual = None
        versions[name] = {'expected': expected, 'installed': actual}
    try:
        p = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, timeout=45)
        code = p.returncode
    except (OSError, subprocess.TimeoutExpired): code = None
    ok = all(v['installed'] == v['expected'] for v in versions.values())
    return result('PASS' if ok and code == 0 else 'PARTIAL' if ok else 'FAIL',
                  direct=versions, pip_check_exit=code, scope='Entorno Python actual; no es auditoría CVE')


def browser(folder, executable=None):
    with tempfile.TemporaryDirectory(prefix='gs404-acceptance-') as tmp:
        home = Path(tmp).resolve()
        p = studio.project_path('AcceptanceFixture', home)
        p.mkdir(parents=True)
        (p/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>404 acceptance</title><canvas></canvas>', encoding='utf-8')
        try:
            studio.git(['init','-b','main'], p)
            studio.git(['add','index.html'], p)
            studio.git(['-c','user.name=Acceptance','-c','user.email=acceptance@example.invalid','commit','-m','fixture'], p)
            report, evidence = playtest.run('AcceptanceFixture', trusted=True, home=home, executable=executable, wait_ms=100)
            shutil.copyfile(evidence/'report.json', folder/'browser.json')
            capture = evidence/'desktop.png'
            if capture.is_file(): shutil.copyfile(capture, folder/'browser.png')
            ok = report['status'] == 'PASS_SMOKE' and report.get('canvas_count') == 1 and capture.is_file()
            return result('PASS' if ok else 'FAIL', smoke=report['status'], evidence='browser.json', screenshot=capture.is_file())
        except (OSError, RuntimeError, ValueError, ImportError, subprocess.TimeoutExpired) as e:
            return result('BLOCKED', reason=type(e).__name__)


def mcp(config, trust):
    if not config or not trust:
        return result('NOT_RUN', reason='Requiere configuración y consentimiento explícito')
    try:
        report = mcp_probe.probe(config)
        return result('PASS' if report['status'] == 'DISCOVERY_OK' else 'PARTIAL',
                      protocol=report['protocol'], missing=report['expected_missing'], scope='Solo tools/list; sin generación ni costes')
    except Exception as e:
        return result('FAIL', reason=type(e).__name__)


def source_identity():
    from installer.build import payload_paths
    h = hashlib.sha256(); count = 0
    for name,p in sorted(payload_paths(ROOT)):
        if name in {'ACCEPTANCE-RESULT.json','QA-RESULTS.txt'}: continue
        h.update(name.encode('utf-8')+b'\0'+hashlib.sha256(p.read_bytes()).digest()); count += 1
    return {'sha256': h.hexdigest(), 'files': count, 'scope': 'Inventario del instalador, excepto informes QA'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=studio.HOME/'final-acceptance')
    p.add_argument('--mcp-config', type=Path)
    p.add_argument('--trust-mcp', action='store_true')
    p.add_argument('--browser-executable', help='Chromium alternativo autorizado')
    p.add_argument('--skip-browser', action='store_true')
    args = p.parse_args(argv)
    if args.trust_mcp and not args.mcp_config: p.error('--trust-mcp requiere --mcp-config')
    if args.skip_browser and args.browser_executable: p.error('Opciones de navegador incompatibles')
    folder = args.output.resolve()/uuid.uuid4().hex; folder.mkdir(parents=True, exist_ok=False)
    probes = {name: tool(name) for name in ('git','node','bun','codex','rea','gh')}
    probes['dependencies'] = dependencies()
    probes['browser'] = result('NOT_RUN') if args.skip_browser else browser(folder,args.browser_executable)
    probes['ohmygame_discovery'] = mcp(args.mcp_config,args.trust_mcp)
    report = {'schema':1,'version':studio.VERSION,'timestamp':dt.datetime.now(dt.timezone.utc).isoformat(),
              'platform':sys.platform,'source_identity':source_identity(), 'probes':probes,
              'manual_pending':list(MANUAL),'stable_certified':False,'status':'ACCEPTANCE_INCOMPLETE'}
    studio.write_json(folder/'report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2)); print('Informe:',folder)
    return 0 if all(probes[k]['status']=='PASS' for k in ('git','node','dependencies','browser')) else 1

if __name__ == '__main__': raise SystemExit(main())
