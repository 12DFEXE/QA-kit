from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from qakit_mobile import config


class AddRemovePage:
    """Page object de /add_remove_elements/ en Chrome del celular."""

    ADD = (By.XPATH, "//button[normalize-space()='Add Element']")
    DELETE = (By.CSS_SELECTOR, "#elements button")

    def __init__(self, driver, timeout: float = 20) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def open(self) -> "AddRemovePage":
        self.driver.get(f"{config.UI_BASE_URL}/add_remove_elements/")
        self.wait.until(EC.element_to_be_clickable(self.ADD))
        return self

    def add_element(self) -> None:
        self.driver.find_element(*self.ADD).click()

    def delete_first(self) -> None:
        self.driver.find_elements(*self.DELETE)[0].click()

    def delete_buttons_count(self) -> int:
        return len(self.driver.find_elements(*self.DELETE))

    def wait_for_delete_buttons(self, count: int) -> None:
        self.wait.until(lambda d: len(d.find_elements(*self.DELETE)) == count,
                        message=f"esperaba {count} botón(es) Delete")
