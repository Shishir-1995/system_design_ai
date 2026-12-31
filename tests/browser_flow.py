"""Optional real Chromium UI smoke, using only an already installed browser.
Run after the Pages build/vendor steps: python tests/browser_flow.py
Set CHROMIUM_EXECUTABLE to an existing binary if Playwright's bundled one is absent.
"""
import os
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

def main():
    from playwright.sync_api import sync_playwright, expect
    site = Path(__file__).resolve().parents[1] / "_site"
    if not (site / "release.json").is_file():
        raise SystemExit("Build and vendor the existing Pyodide runtime first.")
    release = json.loads((site / "release.json").read_text())["release"]
    if not (site / "releases" / release / "assets/runtime/pyodide.asm.wasm").is_file():
        raise SystemExit("Build and vendor the existing Pyodide runtime first.")
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_): pass
    with TemporaryDirectory() as temp:
        (Path(temp)/"system_design_ai").symlink_to(site, target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=temp))
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/system_design_ai/"
        try:
            with sync_playwright() as p:
                executable = os.getenv("CHROMIUM_EXECUTABLE", p.chromium.executable_path)
                if not Path(executable).is_file():
                    raise SystemExit("No installed Chromium executable. No download attempted. Use an existing browser via CHROMIUM_EXECUTABLE.")
                browser = p.chromium.launch(executable_path=executable)
                try:
                    page = browser.new_page(viewport={"width": 390, "height": 844})
                    failures, outside, mixed = [], [], []
                    page.on("pageerror", lambda e: failures.append(str(e)))
                    page.on("request", lambda r: outside.append(r.url) if not r.url.startswith(base) else None)
                    # Any old code URL indicates possible reuse of cached bytes.
                    page.on("request", lambda r: mixed.append(r.url) if
                            r.url.startswith(base) and
                            (r.url.startswith(base+"assets/") or r.url.startswith(base+"common/") or
                             r.url.rsplit("/",1)[-1] in ("backend.py","spec.json","manifest.json") and
                             not r.url.startswith(base+"releases/"+release+"/")) else None)
                    page.goto(base)
                    links = page.locator(".lab-card a").evaluate_all("(nodes) => nodes.map(a => a.href)")
                    assert len(links) == 11
                    for url in links:
                        page.goto(url)
                        expect(page.locator("#status")).to_have_text("Ready", timeout=60000)
                        expect(page.locator("#load-status")).to_have_text("Ready to simulate.", timeout=60000)
                        page.locator("#actions form button").first.click()
                        expect(page.locator("#status")).to_contain_text("Simulation completed")
                        manual_state = page.locator("#state").inner_text()
                        page.locator("#load-rate").fill("30")
                        page.locator("#load-duration").fill("6")
                        page.locator("#load-workers").fill("2")
                        page.locator("#load-seed").fill("42")
                        page.locator("#load-challenge").check()
                        page.locator("#load-run").click()
                        expect(page.locator("#load-status")).to_contain_text("Simulation complete")
                        expect(page.locator("#load-results")).to_be_visible()
                        expect(page.locator("#load-diagnosis")).to_be_visible()
                        expect(page.locator("#load-answer")).to_be_hidden()
                        assert page.locator("#load-answer").inner_text() == ""
                        result = page.locator("#load-results").inner_text()
                        page.locator("#load-baseline").click()
                        expect(page.locator("#load-results")).to_contain_text("Healthy baseline")
                        page.locator("#load-hint").click()
                        expect(page.locator("#load-hints li")).to_have_count(1)
                        page.locator("#load-guess").select_option("0")
                        page.locator("#load-check").click()
                        expect(page.locator("#load-feedback")).not_to_have_text("")
                        expect(page.locator("#load-answer")).to_be_hidden()
                        page.locator("#load-reveal").click()
                        expect(page.locator("#load-answer")).to_be_visible()
                        page.locator("#load-run").click()
                        expect(page.locator("#load-status")).to_contain_text("Simulation complete")
                        assert page.locator("#load-results").inner_text() == result
                        expect(page.locator("#load-answer")).to_be_hidden()
                        assert page.locator("#state").inner_text() == manual_state
                        page.locator("#load-reset").click()
                        expect(page.locator("#load-status")).to_contain_text("Workload reset")
                        expect(page.locator("#load-results")).to_be_hidden()
                        expect(page.locator("#load-diagnosis")).to_be_hidden()
                        expect(page.locator("#load-seed")).to_have_value("42")
                        assert page.locator("#state").inner_text() == manual_state
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), url
                        page.get_by_role("link", name="Architecture").click()
                        expect(page.locator("article.doc h1")).to_be_visible()
                        print("BROWSER PASS", url)
                    assert not failures, failures
                    assert not outside, outside
                    assert not mixed, mixed
                finally:
                    browser.close()
        finally:
            server.shutdown()

if __name__ == "__main__":
    main()
