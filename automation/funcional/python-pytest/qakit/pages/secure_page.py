from urllib.parse import urlparse

from playwright.sync_api import Page


class SecurePage:
    """Page object de /secure (requiere sesión)."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.welcome = page.locator("#welcome")

    def open(self) -> "SecurePage":
        self.page.goto("/secure")
        return self

    @property
    def current_path(self) -> str:
        return urlparse(self.page.url).path
