"""Drive an unmodified, local masonicGIT/pacman checkout through Chromium."""

import hashlib
import os
from pathlib import Path
from urllib.parse import urlparse

REVISION = "7407174c1d6a38be8cd230577489e39e0873145b"
DIGEST = "79ff0778c7aa1702e4d8f972771c4496fd814ffb0c155f908e9ec1baf5eeaffa"
ORIGIN = "http://arcade.test/"


def simulator_files(checkout):
    if not checkout:
        raise ValueError(
            "Supply --simulator or PACMAN_DIR pointing to masonicGIT/pacman"
        )
    root = Path(checkout).resolve()
    script = root / "pacman.js"
    if (
        not script.is_file()
        or hashlib.sha256(script.read_bytes()).hexdigest() != DIGEST
    ):
        raise ValueError(f"Expected pacman.js from masonicGIT/pacman at {REVISION}")
    bridge = Path(__file__).with_name("bridge.js").read_text()
    prefix, end, tail = script.read_text().rpartition("})();")
    if not end or tail.strip():
        raise ValueError("Unexpected simulator bundle structure")
    instrumented = prefix + "\n" + bridge + "\n" + end

    def serve(route):
        url = route.request.url
        if not url.startswith(ORIGIN):
            return route.abort()
        path = (root / urlparse(url).path.lstrip("/")).resolve()
        if path == script:
            return route.fulfill(
                body=instrumented, content_type="application/javascript"
            )
        if path.is_relative_to(root) and path.is_file():
            return route.fulfill(path=path)
        return route.abort()

    return serve


class BrowserGame:
    def __init__(self, checkout, variant, frames):
        self.serve = simulator_files(checkout)
        self.ms = variant == "ms-pacman"
        self.frames = frames

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        self.runtime = sync_playwright().start()
        try:
            self.browser = self.runtime.chromium.launch(
                executable_path=os.getenv("ARCADE_CHROMIUM")
            )
            self.page = self.browser.new_page(viewport={"width": 320, "height": 400})
            self.page.route("**/*", self.serve)
            self.page.add_init_script("window.requestAnimationFrame = () => 0;")
            self.page.goto(ORIGIN + "index.html")
            self.page.evaluate("document.fonts.ready.then(() => true)")
            return self
        except BaseException:
            self.runtime.stop()
            raise

    def __exit__(self, *exc):
        try:
            self.browser.close()
        finally:
            self.runtime.stop()

    @property
    def unwrapped(self):
        return self

    def get_action_meanings(self):
        return self.actions

    def reset(self, seed):
        obs = self.page.evaluate(
            "args => arcade.start(args)", {"seed": seed, "ms": self.ms}
        )
        self.score = obs["score"]
        return obs["frame"], {}

    def step(self, action):
        obs = self.page.evaluate(
            "args => arcade.step(args)",
            {"move": self.actions[action], "frames": self.frames},
        )
        reward = obs["score"] - self.score
        self.score = obs["score"]
        return obs["frame"], reward, obs["done"], False, {}

    actions = ("NOOP", "UP", "RIGHT", "DOWN", "LEFT")
