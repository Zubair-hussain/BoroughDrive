"""Exercise the real browser UI and optionally capture frames for the explainer."""
import argparse
import os
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def web_server():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT / "web")) as service:
        thread = Thread(target=service.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{service.server_port}/"
        finally:
            service.shutdown()
            thread.join()


def run(capture=None, standalone=None):
    if capture:
        capture.mkdir(parents=True, exist_ok=True)
    with web_server() as url, sync_playwright() as using:
        browser = using.chromium.launch(executable_path=os.environ.get("BOROUGHSIGNAL_CHROMIUM") or shutil.which("chromium"),
                                        args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.locator("#start").wait_for()
        page.wait_for_function("!document.querySelector('#start').disabled")
        assert page.locator("#borough option").count() == 5
        assert page.locator("#route option").count() == 5
        assert page.locator("#eta").inner_text() != "—"
        page.wait_for_function("document.querySelector('#renderer').textContent === 'Three.js'")
        if capture:
            page.screenshot(path=capture / "manhattan.png")
        page.select_option("#borough", label="Brooklyn")
        page.select_option("#route", label="Route 03")
        assert page.locator("#map-borough").inner_text() == "Brooklyn"
        if capture:
            page.screenshot(path=capture / "brooklyn.png")
        page.click("#view")
        assert page.locator("#view").get_attribute("aria-pressed") == "true"
        page.select_option("#speed", "2")
        page.click("#start")
        if capture:
            panel = page.locator(".workspace")
            for index in range(42):
                panel.screenshot(path=capture / f"replay-{index:03}.png", scale="css")
                page.wait_for_timeout(48)
        page.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        page.wait_for_function("document.querySelector('#status').textContent === 'Delivered'")
        page.select_option("#borough", label="Queens")
        assert page.locator("#percent").inner_text() == "0%"
        assert page.locator("#status").inner_text() == "Ready to replay"
        page.emulate_media(reduced_motion="reduce")
        mobile = browser.new_page(viewport={"width":390,"height":844}, reduced_motion="reduce", is_mobile=True,
                                  device_scale_factor=1, has_touch=True)
        mobile.goto(url)
        mobile.wait_for_function("!document.querySelector('#start').disabled")
        assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth")
        mobile.click("#start")
        mobile.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        if standalone:
            offline = browser.new_page(viewport={"width":1100,"height":760}, reduced_motion="reduce")
            offline.on("pageerror", lambda error: errors.append(str(error)))
            offline.context.set_offline(True)
            offline.goto(standalone.resolve().as_uri())
            offline.wait_for_function("document.querySelector('#renderer').textContent === 'Three.js'")
            offline.click("#start")
            offline.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        assert not errors, errors
        browser.close()
    print("Desktop and mobile Chromium controls, route switching, ETA, camera, replay and reduced motion passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--standalone", type=Path)
    args = parser.parse_args()
    run(args.capture,args.standalone)
