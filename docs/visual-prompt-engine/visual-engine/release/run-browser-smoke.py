"""Run all existing browser smoke scripts with deterministic module MIME types.
Windows MIME registry values must not decide whether Chromium loads ES modules.
No test is skipped, no exception is swallowed.
"""
import http.server
import pathlib
import runpy
import sys
import urllib.request
import functools
import threading
import tempfile

http.server.SimpleHTTPRequestHandler.extensions_map = {
    **http.server.SimpleHTTPRequestHandler.extensions_map,
    ".mjs": "text/javascript", ".js": "text/javascript",
    ".css": "text/css", ".json": "application/json",
    ".svg": "image/svg+xml",
}

def verify_mime():
    with tempfile.TemporaryDirectory() as tmp:
        path=pathlib.Path(tmp)
        (path/"module.mjs").write_text("export const value=1;",encoding="utf-8")
        handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=tmp)
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/module.mjs",timeout=5) as response:
                    assert response.headers.get_content_type()=="text/javascript"
                    assert response.read()==b"export const value=1;"
            finally:
                server.shutdown()

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: run-browser-smoke.py PATH")
    script=pathlib.Path(sys.argv[1]).resolve()
    art=pathlib.Path(__file__).resolve().parents[2]
    script.relative_to(art)
    if script.name!="browser-smoke.py" or not script.is_file():
        raise SystemExit("Expected existing art browser-smoke.py")
    verify_mime()
    print("Explicit ES module MIME verified; executing "+str(script),flush=True)
    sys.path.insert(0,str(script.parent))
    sys.argv=[str(script)]
    runpy.run_path(str(script),run_name="__main__")
