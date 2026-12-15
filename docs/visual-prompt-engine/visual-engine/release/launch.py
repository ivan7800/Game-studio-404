"""Local-only launch of ART DEPARTMENT-404 RC1; no install or provider actions."""
import argparse
import functools
import http.server
import json
import pathlib
import sys
import socket
import urllib.parse
import webbrowser

ART = pathlib.Path(__file__).resolve().parents[2]
ENGINE = ART / "visual-engine"
DEPENDENCIES = {
    ENGINE: {"konva": ("10.13.0", "konva.min.js"),
             "animejs": ("4.2.2", "dist/bundles/anime.umd.min.js")},
    ENGINE / "sprite": {"gifenc": ("1.0.3", "dist/gifenc.esm.js")},
    ENGINE / "graphics": {"two.js": ("0.8.24", "build/two.min.js")},
}
ENTRYPOINTS = ("workspace.html", "director.html", "production.html",
               "visual-engine/unified/index.html", "visual-engine/index.html",
               "visual-engine/animation.html", "visual-engine/cinematic/index.html",
               "visual-engine/sprite/index.html", "visual-engine/vfx/index.html",
               "visual-engine/graphics/index.html")

def version_matches(actual, expected):
    # Two.js upstream publishes its manifest with a leading 'v'.
    # Permit only that exact spelling variation, never another release.
    return isinstance(actual, str) and actual in (expected, "v" + expected)

def check():
    issues = []
    for path in ENTRYPOINTS:
        if not (ART / path).is_file():
            issues.append("Falta " + path)
    for folder, packages in DEPENDENCIES.items():
        for package, (version, bundle) in packages.items():
            root = folder / "node_modules" / package
            try:
                meta = json.loads((root / "package.json").read_text(encoding="utf-8"))
                if not version_matches(meta.get("version"), version):
                    issues.append(f"{folder.relative_to(ART)}: {package} versión instalada {meta.get('version')!r}, esperada {version}")
                if not (root / bundle).is_file():
                    issues.append(f"{folder.relative_to(ART)}: falta bundle {package}/{bundle}")
            except (OSError, ValueError) as exc:
                issues.append(f"{folder.relative_to(ART)}: manifiesto {package}@{version} no legible ({exc})")
    return issues

class ExclusiveServer(http.server.ThreadingHTTPServer):
    """Never share a listener with another process, including on Windows."""
    allow_reuse_address = False
    allow_reuse_port = False

    def server_bind(self):
        if sys.platform == "win32":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.mjs': 'text/javascript', '.js': 'text/javascript',
                      '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json'}

    def list_directory(self, path):
        self.send_error(403, "Directory listing disabled")
        return None

    def send_head(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403, "Local host required")
            return None
        raw = urllib.parse.urlsplit(self.path).path
        segments = urllib.parse.unquote(raw).split("/")
        if any(s.startswith(".") or "\\" in s for s in segments if s):
            self.send_error(403, "Forbidden path")
            return None
        try:
            target = pathlib.Path(self.translate_path(self.path)).resolve()
            target.relative_to(ART.resolve())
        except (ValueError, OSError):
            self.send_error(403, "Forbidden path")
            return None
        # Do not expose local scripts, packaging logs, credentials or arbitrary files.
        if target.is_dir():
            target = (target / "index.html").resolve()
            try:
                target.relative_to(ART.resolve())
            except (ValueError, OSError):
                self.send_error(403, "Forbidden index")
                return None
        if target.suffix.lower() not in {".html",".css",".js",".mjs",".json",".png",".jpg",".jpeg",".webp",".svg",".woff2",".ico",".map"}:
            self.send_error(403, "Unsupported resource")
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check bundles without starting a server")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Open browser after startup")
    args = parser.parse_args()
    issues = check()
    if issues:
        print("\n".join(issues), file=sys.stderr)
        print("Run release/prepare.py from a trusted checkout; no packages were installed.", file=sys.stderr)
        return 2
    if args.check:
        print("Required entrypoints and exact installed versions verified.")
        return 0
    if not 1024 <= args.port <= 65535:
        parser.error("Use a port between 1024 and 65535")
    handler = functools.partial(Handler, directory=str(ART))
    try:
        with ExclusiveServer(("127.0.0.1", args.port), handler) as server:
            url = f"http://127.0.0.1:{server.server_port}/visual-engine/unified/"
            print(url, flush=True)
            print("Local only. Ctrl+C to stop.", flush=True)
            if args.open:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except OSError as exc:
        print(f"Cannot open local port: {exc}", file=sys.stderr)
        return 3
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
