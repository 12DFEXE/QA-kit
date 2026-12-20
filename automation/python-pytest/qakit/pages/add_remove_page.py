from playwright.sync_api import Page


class AddRemovePage:
    """Page object de /add_remove_elements/."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.add_button = page.get_by_role("button", name="Add Element")
        self.delete_buttons = page.locator("#elements").get_by_role("button", name="Delete")

    def open(self) -> "AddRemovePage":
        self.page.goto("/add_remove_elements/")
        return self

    def add_element(self) -> None:
        self.add_button.click()

    def delete_first(self) -> None:
        self.delete_buttons.first.click()
