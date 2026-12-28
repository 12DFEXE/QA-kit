"""US2 · Área privada sin sesión

Va en un módulo aparte porque test_secure.py arranca todos sus tests con la sesión cargada.
"""

import pytest
from playwright.sync_api import Page

from qakit.pages.secure_page import SecurePage

pytestmark = pytest.mark.e2e


@pytest.mark.scenario("US2-S04")
def test_sin_sesion_area_privada_redirige_al_login(page: Page) -> None:
    secure = SecurePage(page).open()

    assert secure.current_path == "/login"
