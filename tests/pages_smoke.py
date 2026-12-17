"""Browser acceptance of the static presentation, no app execution."""
import argparse
import contextlib
import functools
import http.server
import pathlib
import threading
import time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = "https://github.com/ivan7800/Game-studio-404"
RELEASE = REPO + "/releases/download/v3.3.0-rc.1/"
ASSETS = {
    "download-exe": "GAME-STUDIO-404-PRO-3.3.0-rc.1-Setup-x64.exe",
    "download-exe-secondary": "GAME-STUDIO-404-PRO-3.3.0-rc.1-Setup-x64.exe",
    "download-zip": "GAME-STUDIO-404-PRO-v3.3.0-rc.1.zip",
    "download-sha": "SHA256SUMS.txt",
    "download-manual": "GUIDED-CREATOR-404.md",
}

@contextlib.contextmanager
def local_site():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "docs"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

def check(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in [(1440, 900), (390, 844)]:
            context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce")
            page = context.new_page()
            for attempt in range(10):
                try:
                    response = page.goto(url, wait_until="networkidle", timeout=25000)
                    assert response and response.ok
                    assert "Web 2026-12-17.1" in page.locator("footer").inner_text()
                    break
                except Exception:
                    if attempt == 9:
                        raise
                    time.sleep(5)
            assert page.locator("h1").is_visible()
            assert page.locator("#academy-link").get_attribute("href")=="academy.html"
            assert page.locator(".preview img").evaluate("(el) => { el.scrollIntoView(); return true; }")
            page.wait_for_function("document.querySelector('.preview img').naturalWidth > 0")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            # Actual clicks on each local anchor, checking URL and matching section.
            for link in page.locator("a[href^='#']").all():
                target = link.get_attribute("href")
                assert page.locator(target).count() == 1, target
                link.click()
                assert urlparse(page.url).fragment == target[1:], target
                assert page.locator(target).is_visible(), target
            for key, filename in ASSETS.items():
                assert page.locator("#" + key).get_attribute("href") == RELEASE + filename
            assert page.locator("#release-notes").get_attribute("href") == REPO + "/releases/tag/v3.3.0-rc.1"
            assert page.locator(".card-link").count() == 9
            assert "3.3.0 RC1" in page.locator(".chip").inner_text()
            assert page.locator("#godot").is_visible() and page.locator("#validation").is_visible()
            # Intercept the external navigation to validate the click target without
            # downloading/executing the EXE or relying on a third-party page layout.
            for link in page.locator("a[href^='https://']").all():
                href = link.get_attribute("href")
                assert href.startswith(REPO), href
                prefix = REPO + '/blob/main/'
                if href.startswith(prefix):
                    local = ROOT / href[len(prefix):]
                    assert local.is_file(), f'Missing linked manual: {href}'
            selectors = ["#" + key for key in ASSETS] + ["#release-notes"] + [
                "#manual-" + key for key in ("designer", "canvas", "agents", "quality", "mcp", "projects", "godot", "lab", "build")
            ]
            selectors += ["#qa-results", "#security-results", "#export-results"]
            for selector in selectors:
                page.goto(url, wait_until="domcontentloaded")
                link = page.locator(selector)
                expected = link.get_attribute("href")
                page.route("https://github.com/**", lambda route: route.fulfill(status=200, content_type="text/plain", body="Navigation test"))
                link.click()
                page.wait_for_url(expected)
                assert page.url == expected
                page.unroute("https://github.com/**")
            print(f"PASS: {width}x{height}, all internal anchors, 5 download controls, release, 9 manuals, 3 evidence links, image and layout")
            context.close()
        browser.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url")
    args = parser.parse_args()
    if args.url:
        check(args.url)
    else:
        with local_site() as url:
            check(url)
