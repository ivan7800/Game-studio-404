"""Actual browser navigation and filters of the Academy, local or deployed."""
import argparse
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright
from pages_smoke import local_site

def check(base):
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for width,height in ((1440,900),(390,844)):
            page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            response=page.goto(base,wait_until="networkidle")
            assert response and response.ok
            page.locator("#academy-link").click()
            page.wait_for_url("**/academy.html*")
            assert page.locator(".lesson:visible").count()==8
            page.locator("#course-query").fill("exportacion")
            assert page.locator(".lesson:visible").count()>0
            page.locator("#course-query").fill("___no_match___")
            assert page.locator(".lesson:visible").count()==0 and page.locator("#course-empty").is_visible()
            page.locator("#course-reset").click()
            assert page.locator(".lesson:visible").count()==8
            page.locator("#course-category").select_option("Calidad")
            assert page.locator(".lesson:visible").count()==2
            assert page.locator("#course-count").inner_text()=="2 de 8 cursos"
            page.locator("#course-reset").click()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.locator(".lesson details summary").first.click()
            assert page.locator(".lesson details[open] pre").first.is_visible()
            assert not errors,errors
            page.get_by_role("link",name="Volver a GAME-STUDIO-404").click()
            assert page.locator("#academy-link").is_visible()
            print(f"PASS Academy {width}x{height}: 8 lessons, search, categories, reset, commands and navigation")
            page.close()
        browser.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--url");a=p.parse_args()
    if a.url:check(a.url)
    else:
        with local_site() as base:check(base)
