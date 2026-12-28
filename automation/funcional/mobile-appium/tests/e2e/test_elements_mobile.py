"""US1 · UI de elementos, desde el navegador de un celular"""

import pytest

from qakit_mobile.pages.add_remove_page import AddRemovePage

pytestmark = [pytest.mark.e2e, pytest.mark.mobile]


@pytest.mark.scenario("US1-S10")
def test_agregar_y_borrar_un_elemento_desde_el_celular(driver) -> None:
    page = AddRemovePage(driver).open()

    page.add_element()
    page.wait_for_delete_buttons(1)

    page.delete_first()
    page.wait_for_delete_buttons(0)
    assert page.delete_buttons_count() == 0
