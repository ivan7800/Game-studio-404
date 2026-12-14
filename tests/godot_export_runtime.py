"""Run exported fixture, not arbitrary untrusted builds. CI only."""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import godot_build
import godot_adapter

def windows(root,marker,flag,count=None):
    with tempfile.TemporaryDirectory() as temp:
        log=Path(temp)/"godot.log"
        run=godot_adapter.run_command(str(root/"Game.exe"),
            ["--headless","--log-file",str(log),"--quit-after","600","--",flag],root,45)
        raw=log.read_bytes()[:2*1024*1024] if log.is_file() else b""
        text=raw.decode("utf-8",errors="replace")
        output=run["log"]+"\n"+text
        passed=(run["exit_code"]==0 and not run["truncated"] and not godot_adapter.ERROR.search(output)
                and marker in output.splitlines() and (count is None or count in output.splitlines()))
        return {"status":"PASS_RUNTIME" if passed else "FAIL_RUNTIME","process":run,"engine_log":text}

def web(root,output,expected,count=None):
    from playwright.sync_api import sync_playwright
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=str(root)))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base="http://127.0.0.1:"+str(server.server_port)
    messages=[]; errors=[]; blocked=[]; failed=[]; marker=False; visible=False
    def route(r):
        if r.request.url.startswith(base+"/"):
            r.continue_()
        else:
            blocked.append(r.request.url[:300]);r.abort()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
            try:
                context=browser.new_context(viewport={"width":960,"height":540},service_workers="block")
                context.route("**/*",route)
                page=context.new_page()
                page.on("console",lambda m:messages.append(m.text[:4000]) if len(messages)<500 else None)
                page.on("pageerror",lambda e:errors.append(str(e)[:4000]))
                page.on("requestfailed",lambda r:failed.append(r.url[:300]))
                page.goto(base+"/index.html",wait_until="domcontentloaded",timeout=30000)
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    page.wait_for_timeout(250)
                    if any(expected in m for m in messages):
                        marker=True;break
                if marker:
                    page.wait_for_timeout(1000)
                    visible=page.locator("canvas").first.is_visible()
                    page.screenshot(path=str(output/"web-runtime.png"),timeout=10000)
                context.close()
            finally:
                browser.close()
    except Exception as exc:
        errors.append(str(exc)[:4000])
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)
    passed=marker and (count is None or any(count in m for m in messages)) and visible and not errors and not blocked and not failed and not any(godot_adapter.ERROR.search(m) for m in messages)
    return {"status":"PASS_RUNTIME" if passed else "FAIL_RUNTIME","marker":marker,"canvas_visible":visible,
            "console":messages,"page_errors":errors,"blocked":blocked,"failed_requests":failed,
            "note":"Software WebGL in Chromium; not physical GPU or interactive gameplay acceptance."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("target",choices=("windows","web"))
    p.add_argument("build",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--profile",choices=("starter","lab"),default="starter")
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    root=a.build.resolve()
    try:
        verification=godot_build.verify(root)
        if verification["target"]!=a.target:
            raise ValueError("Wrong target")
        import godot_framework
        marker="404_LAB_OK" if a.profile=="lab" else godot_adapter.MARKER
        flag="--qa-lab" if a.profile=="lab" else "--qa-smoke"
        count=f"404_LAB_CHECKS:{godot_framework.LAB_CHECK_COUNT}:0" if a.profile=="lab" else None
        result=windows(root,marker,flag,count) if a.target=="windows" else web(root,a.output,marker,count)
        result["verification"]=verification
    except (ValueError,OSError,RuntimeError) as exc:
        result={"status":"ERROR","error":str(exc)}
    (a.output/"runtime.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(a.target,result["status"],flush=True)
    if result["status"]!="PASS_RUNTIME": print(json.dumps(result),flush=True)
    return 0 if result["status"]=="PASS_RUNTIME" else 1

if __name__=="__main__":
    sys.exit(main())
