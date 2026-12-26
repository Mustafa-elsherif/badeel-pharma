"""Opens the page in a real browser: search, shelves, safety, both languages, and no connection.

python tests/browser_smoke.py                     # needs playwright and a browser
BROWSER_CHANNEL=chrome python tests/browser_smoke.py
"""

from __future__ import annotations

import functools
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PHOTO = Path(__file__).resolve().parent / "photos" / "flagyl.jpg"
DOCS = Path(__file__).resolve().parent.parent / "docs"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def ask(page, text: str, brand: str, box: str) -> None:
    page.locator("#q").fill(text)
    expect(page.locator("#found li").first).to_be_visible()
    page.locator("#found li").filter(has=page.get_by_text(brand, exact=True)).first.click()
    if page.locator(".which:not(.chosen)").count():
        page.locator(".which button").filter(has_text=box).first.click()


def check(page, width: int, wrong: list[str]) -> None:
    ready = page.locator("#q:enabled")
    expect(ready).to_be_visible(timeout=20_000)
    for lang in ("ar", "en"):
        if page.locator("html").get_attribute("lang") != lang:
            page.locator("#lang").click()
        expect(page.locator("html")).to_have_attribute("dir", "rtl" if lang == "ar" else "ltr")

        ask(page, "اوجمنتين", "AUGMENTIN", "1 GM 14")  # misheard, in the other script
        expect(page.locator(".slip .rx")).to_contain_text("AMOXICILLIN + CLAVULANIC ACID")
        assert page.locator(".pack").count() > 5
        assert page.locator(".pack.yours").count() == 1
        prices = page.locator(".pack:not(.yours) .less")
        assert prices.count() > 3, "a dearer product should show what others save"

        ask(page, "glivec", "GLIVEC", "400")  # a cancer medicine
        expect(page.locator(".slip.stop")).to_be_visible()
        assert page.locator(".pack").count() == 0, "no alternatives to a cancer medicine"

        ask(page, "تجريتول", "TEGRETOL", "200MG 30")  # epilepsy: shown, with a warning
        expect(page.locator(".slip.care strong")).to_be_visible()
        assert page.locator(".less").count() == 0, "no savings are urged on an epilepsy medicine"

        assert page.locator("#price-chart circle").count() > 40
        assert page.locator("#maker-chart rect").count() == 6
        over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        if over > 0:
            wrong.append(f"{lang} at {width}: {over} px too wide")


def photograph(page) -> None:
    """A real box, lying on its side: read in the page, then confirmed by hand."""
    page.locator("#camera").set_input_files(PHOTO)
    choice = page.locator(".seen button").first
    expect(choice).to_contain_text("FLAGYL 500MG 20 TAB.", timeout=90_000)
    choice.click()
    expect(page.locator(".slip .rx")).to_contain_text("METRONIDAZOLE")
    assert page.locator(".pack.yours").count() == 1


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DOCS)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    wrong: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL"))
        for width in (320, 390, 1440):
            context = browser.new_context(viewport={"width": width, "height": 900})
            page = context.new_page()
            page.on("pageerror", lambda e: wrong.append(f"error: {e}"))
            page.on("console", lambda m: m.type == "error" and wrong.append(m.text))
            page.goto(url)
            check(page, width, wrong)
            context.close()

        # once opened, it must open again with no server and no network at all
        context = browser.new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        page.goto(url)
        page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30_000)
        expect(page.locator("#q:enabled")).to_be_visible(timeout=20_000)
        photograph(page)  # the first photo fetches the reader, and the page keeps it
        server.shutdown()
        server.server_close()
        context.set_offline(True)
        page.reload()
        check(page, 390, wrong)
        photograph(page)
        browser.close()
    print(*wrong, sep="\n") if wrong else print("The page works, with and without a connection")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
