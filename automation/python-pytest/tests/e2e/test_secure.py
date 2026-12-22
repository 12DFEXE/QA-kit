"""US2 · Área privada"""

import pytest
from playwright.sync_api import Page, expect

from qakit import config
from qakit.pages.secure_page import SecurePage

pytestmark = pytest.mark.e2e


@pytest.fixture
def browser_context_args(browser_context_args, ui_session_state):
    """Los tests de este módulo arrancan con la sesión del usuario de prueba (login por API)."""
    return {**browser_context_args, "storage_state": ui_session_state}


@pytest.mark.scenario("US2-S03")
def test_usuario_que_ingreso_ve_su_nombre_en_area_privada(page: Page) -> None:
    secure = SecurePage(page).open()

    expect(secure.welcome).to_have_text(f"Hola, {config.credentials().username}")
