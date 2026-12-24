# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.56.0"]
# ///
"""Photograph the first scene of docs/ with the installed Chrome: uv run site/cover.py

cover.png heads the README. og.png is what a shared link shows, often as small as
a stamp, so its letters are larger and it is cut from a taller window, where the
camera comes closer."""
import functools
import http.server
import threading

from playwright.sync_api import sync_playwright

HIDDEN = 'nav,.tools,.actions,.skip{visibility:hidden}'
LARGE = HIDDEN + 'header{height:176px;padding-top:44px}.brand{font-size:32px}.lead{font-size:32px;flex:1}:root{--low:100px;--gutter:72px}'
SHOTS = {
    'cover.png': dict(window=(1280, 640), scale=1, style=HIDDEN, clip=(0, 0, 1280, 640)),
    'og.png': dict(window=(1200, 750), scale=2, style=LARGE, clip=(0, 60, 1200, 630)),
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory='docs'))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome')
    for name, shot in SHOTS.items():
        width, height = shot['window']
        page = browser.new_page(viewport={'width': width, 'height': height - 1}, device_scale_factor=shot['scale'],
                                color_scheme='light', reduced_motion='reduce')
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.wait_for_selector('.ready', state='attached')
        page.add_style_tag(content=shot['style'])
        page.set_viewport_size({'width': width, 'height': height})  # measure the scene again
        page.wait_for_timeout(800)
        page.screenshot(path=f'docs/assets/{name}', clip=dict(zip(('x', 'y', 'width', 'height'), shot['clip'])))
    browser.close()
