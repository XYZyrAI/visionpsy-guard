"""Strict pixel-only Playwright Chrome bridge (`ScreenBridge`).

Anti-cheat guarantee:
- Public API consists strictly of:
  1. `screenshot() -> bytes`     (fresh PNG bytes of current viewport only)
  2. `click(x_px, y_px) -> None` (integer pixel click inside viewport bounds)
  3. `get_viewport() -> (w, h)`  (configured viewport dimensions only)
  4. `close() -> None`           (clean shutdown)
- NO DOM, HTML, CSS selectors, locators, accessibility trees, text extraction,
  bounding boxes, page title, or JavaScript evaluation are ever exposed to callers.
"""

from __future__ import annotations

from urllib.parse import urlparse


def _validate_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Expected http/https URL, got {url!r}.")
    return url


def _validate_viewport(width: int, height: int) -> tuple[int, int]:
    if isinstance(width, bool) or not isinstance(width, int) or width < 320:
        raise ValueError(f"Viewport width must be an int >= 320, got {width!r}.")
    if isinstance(height, bool) or not isinstance(height, int) or height < 240:
        raise ValueError(f"Viewport height must be an int >= 240, got {height!r}.")
    return width, height


def _validate_pixel_coords(x_px: int, y_px: int, width: int, height: int) -> tuple[int, int]:
    if isinstance(x_px, bool) or not isinstance(x_px, int):
        raise ValueError(f"x_px must be an int, got {type(x_px).__name__}.")
    if isinstance(y_px, bool) or not isinstance(y_px, int):
        raise ValueError(f"y_px must be an int, got {type(y_px).__name__}.")
    if not (0 <= x_px < width):
        raise ValueError(f"x_px={x_px} out of viewport bounds [0, {width - 1}].")
    if not (0 <= y_px < height):
        raise ValueError(f"y_px={y_px} out of viewport bounds [0, {height - 1}].")
    return x_px, y_px


class ScreenBridge:
    """Pixel-only headless Chrome bridge backed by Playwright.

    Uses the installed system Chrome (`channel="chrome"`) with
    `device_scale_factor=1` so PNG pixel coordinates map 1:1 to mouse clicks.
    """

    __slots__ = (
        "__width",
        "__height",
        "__post_click_wait_ms",
        "__closed",
        "__playwright",
        "__browser",
        "__context",
        "__page",
    )

    def __init__(
        self,
        url: str,
        width: int = 1024,
        height: int = 768,
        *,
        post_click_wait_ms: int = 200,
        nav_timeout_ms: int = 15000,
        headless: bool = True,
        channel: str = "chrome",
    ) -> None:
        safe_url = _validate_url(url)
        w, h = _validate_viewport(width, height)
        if isinstance(post_click_wait_ms, bool) or post_click_wait_ms < 0:
            raise ValueError("post_click_wait_ms must be a non-negative int.")

        # Lazy import so static/API validation works even outside the Playwright venv.
        from playwright.sync_api import sync_playwright

        self.__width = w
        self.__height = h
        self.__post_click_wait_ms = post_click_wait_ms
        self.__closed = False
        self.__playwright = None
        self.__browser = None
        self.__context = None
        self.__page = None

        try:
            self.__playwright = sync_playwright().start()
            self.__browser = self.__playwright.chromium.launch(
                channel=channel,
                headless=headless,
            )
            self.__context = self.__browser.new_context(
                viewport={"width": w, "height": h},
                device_scale_factor=1,
            )
            self.__page = self.__context.new_page()
            self.__page.goto(safe_url, wait_until="networkidle", timeout=nav_timeout_ms)
            # Allow initial render frame & webfonts/layout paint to settle.
            self.__page.wait_for_timeout(120)
        except Exception:
            self.close()
            raise

    def __enter__(self) -> ScreenBridge:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def get_viewport(self) -> tuple[int, int]:
        """Return configured viewport `(width, height)` in pixels."""
        return (self.__width, self.__height)

    def screenshot(self) -> bytes:
        """Capture and return a fresh PNG screenshot of the current viewport."""
        if self.__closed or self.__page is None:
            raise RuntimeError("ScreenBridge is closed.")
        return self.__page.screenshot(type="png", full_page=False)

    def click(self, x_px: int, y_px: int) -> None:
        """Left-click pixel `(x_px, y_px)` inside the current viewport."""
        if self.__closed or self.__page is None:
            raise RuntimeError("ScreenBridge is closed.")
        x, y = _validate_pixel_coords(x_px, y_px, self.__width, self.__height)
        self.__page.mouse.click(x, y)
        if self.__post_click_wait_ms > 0:
            self.__page.wait_for_timeout(self.__post_click_wait_ms)

    def close(self) -> None:
        """Close the Playwright page, context, browser, and driver idempotently."""
        if self.__closed:
            return
        self.__closed = True
        for obj, method in (
            (self.__page, "close"),
            (self.__context, "close"),
            (self.__browser, "close"),
            (self.__playwright, "stop"),
        ):
            if obj is not None:
                try:
                    getattr(obj, method)()
                except Exception:
                    pass
        self.__page = None
        self.__context = None
        self.__browser = None
        self.__playwright = None
