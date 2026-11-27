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
        page = browser.new_page(viewport={"width": 1440, "height": 810})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.wait_for_function("document.querySelector('#renderer').textContent === 'Three.js'")
        assert page.locator("#borough option").count() == 5
        assert page.locator("#route option").count() == 5
        assert page.locator("#traffic").get_attribute("aria-pressed") == "true"
        assert page.locator(".map-panel").get_attribute("data-view") == "traffic"
        assert page.locator("#traffic-count").is_visible()
        assert page.locator("#traffic-count").inner_text().endswith(" nearby")
        assert page.locator("#eta").inner_text() != "—"
        assert page.locator("#maneuver").inner_text() == "Turn right"
        assert page.locator("#street").inner_text() == "E 30 St"

        if capture:
            page.clock.install()
            page.clock.pause_at(page.evaluate("Date.now()") + 300)
            page.locator(".map-panel").screenshot(path=capture / "cover.png")
            page.locator("#start").click()
            for mode, frames in (("traffic",108),("drive",64),("view",45)):
                page.locator(f"#{mode}").click()
                for index in range(frames):
                    page.clock.run_for(69)
                    page.screenshot(path=capture / f"{mode}-{index:03}.jpg", quality=92)
            page.locator("#traffic").click()
            page.clock.run_for(4200)
        else:
            page.select_option("#speed", "4")
            page.locator("#start").click()

        page.wait_for_function("document.querySelector('#status').textContent === 'Delivered'")
        assert page.locator("#percent").inner_text() == "100%"
        assert page.locator("#maneuver").inner_text() == "Destination reached"
        assert page.locator("#remaining").inner_text() == "0 m"
        assert page.locator("#vehicle-speed").inner_text() == "0"
        page.select_option("#borough", label="Brooklyn")
        page.select_option("#route", label="Route 03")
        assert page.locator("#map-borough").inner_text() == "Brooklyn"
        assert page.locator("#percent").inner_text() == "0%"
        assert page.locator("#status").inner_text() == "Ready to replay"
        page.locator("#view").click()
        assert page.locator("#view").get_attribute("aria-pressed") == "true"
        if capture:
            page.screenshot(path=capture / "brooklyn.png")
        assert not page.locator("#traffic-count").is_visible()
        page.locator("#drive").click()
        assert page.locator(".map-panel").get_attribute("data-view") == "city"
        assert not page.locator("#traffic-count").is_visible()
        page.locator("#traffic").click()
        assert page.locator("#view").get_attribute("aria-pressed") == "false"
        assert page.locator("#traffic-count").is_visible()

        mobile = browser.new_page(viewport={"width":390,"height":844}, reduced_motion="reduce", is_mobile=True,
                                  device_scale_factor=1, has_touch=True)
        mobile.on("pageerror", lambda error: errors.append(str(error)))
        mobile.goto(url)
        mobile.wait_for_function("document.querySelector('#renderer').textContent === 'Three.js'")
        assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth")
        assert mobile.get_by_role("group", name="Map camera").is_visible()
        mobile.locator("#start").click()
        mobile.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        if capture:
            mobile.screenshot(path=capture / "mobile.png")
        if standalone:
            offline = browser.new_page(viewport={"width":1100,"height":760}, reduced_motion="reduce")
            offline.on("pageerror", lambda error: errors.append(str(error)))
            offline.context.set_offline(True)
            offline.goto(standalone.resolve().as_uri())
            offline.wait_for_function("document.querySelector('#renderer').textContent === 'Three.js'")
            offline.click("#start")
            offline.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        fallback = browser.new_page(reduced_motion="reduce")
        fallback.on("pageerror", lambda error: errors.append(str(error)))
        fallback.goto(url + "?renderer=canvas")
        fallback.wait_for_function("document.querySelector('#renderer').textContent === 'Canvas preview'")
        fallback.locator("#view").click()
        fallback.locator("#start").click()
        fallback.wait_for_function("document.querySelector('#percent').textContent === '100%'")
        assert not errors, errors
        browser.close()
    print("Chromium passed traffic, city and route cameras, turn guidance, replay, mobile layout and Canvas fallback.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--standalone", type=Path)
    args = parser.parse_args()
    run(args.capture,args.standalone)
