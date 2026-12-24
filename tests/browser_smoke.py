"""Open the page on a phone and a desktop size, and use every control."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


def exercise(page, port, width, shot=None):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: msg.type == "error" and errors.append(msg.text))
    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
    page.wait_for_function("document.querySelector('#t-peak').textContent !== '–'")
    assert page.locator("#chart polygon.band").count() == 1
    assert page.locator("#chart circle.seen").count() == 24
    assert "14 Apr 2018" in page.inner_text("#c-title")
    storm = page.inner_text("#t-err")
    page.click("#what button[data-what='snow']")
    assert "snowed" in page.inner_text("#c-note")
    page.click("#what button[data-what='holiday']")
    page.click("#what button[data-what='recorded']")
    assert page.inner_text("#t-err") == storm
    page.select_option("#made", "5")
    assert "From 06:00" in page.inner_text("#c-title")
    page.fill("#day-pick", "2018-06-14")
    page.dispatch_event("#day-pick", "change")
    assert "14 Jun 2018" in page.inner_text("#c-title")
    assert page.evaluate("location.hash") == "#2018-06-14/5"
    assert page.locator("#drop-list button").count() == 10
    page.locator("#drop-list button").first.click()
    assert "14 Apr 2018" in page.inner_text("#c-title")
    assert page.locator("#week i").count() == 168
    assert page.locator("#totals div").count() == 3
    # The photograph and the typefaces come from the site itself.
    assert page.evaluate("document.querySelector('.shot img').naturalWidth") > 0
    assert page.evaluate("document.fonts.check('700 40px Overpass')")
    assert page.locator("#weather .bar").count() >= 6
    assert page.locator("#facts li").count() == 4
    page.goto(f"http://127.0.0.1:{port}/#2018-01-22/snow", wait_until="networkidle")
    page.wait_for_function("document.querySelector('#c-title').textContent.includes('22 Jan')")
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    if shot:
        page.goto(f"http://127.0.0.1:{port}/#2018-04-14", wait_until="networkidle")
        page.wait_for_timeout(900)
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        page.wait_for_timeout(300)
        page.screenshot(path=shot)
    assert not errors, errors


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
            for width, height in ((390, 844), (1440, 1100)):
                tab = browser.new_page(
                    viewport={"width": width, "height": height}, device_scale_factor=1.25
                )
                shot = os.getenv("CAPTURE") and width > 1000 and "/tmp/tariq-roads-screen.png"
                exercise(tab, http.server_port, width, shot)
                print("passed", width)
                tab.close()
            browser.close()
        http.shutdown()
