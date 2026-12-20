from playwright.sync_api import Page


class DropdownPage:
    """Page object de /dropdown."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.dropdown = page.locator("#dropdown")

    def open(self) -> "DropdownPage":
        self.page.goto("/dropdown")
        return self

    def select(self, label: str) -> None:
        self.dropdown.select_option(label=label)
