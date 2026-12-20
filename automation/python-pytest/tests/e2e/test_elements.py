"""US1 · UI de elementos"""

import pytest
from playwright.sync_api import Page, expect

from qakit.pages.add_remove_page import AddRemovePage
from qakit.pages.dropdown_page import DropdownPage

pytestmark = pytest.mark.e2e


@pytest.mark.scenario("US1-S03")
def test_agregar_y_borrar_un_elemento(page: Page) -> None:
    add_remove = AddRemovePage(page).open()

    add_remove.add_element()
    expect(add_remove.delete_buttons).to_have_count(1)

    add_remove.delete_first()
    expect(add_remove.delete_buttons).to_have_count(0)


@pytest.mark.scenario("US1-S04")
def test_elegir_opcion_del_dropdown_la_deja_seleccionada(page: Page) -> None:
    dropdown = DropdownPage(page).open()

    dropdown.select("Option 2")

    expect(dropdown.dropdown).to_have_value("2")
