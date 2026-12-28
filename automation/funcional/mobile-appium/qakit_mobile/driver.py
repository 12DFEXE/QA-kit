"""Sesión de Appium contra Chrome de un celular o emulador Android.

Para probar una app nativa en vez de la web: quitar browserName y definir appium:app (ruta o URL del .apk)
o appium:appPackage + appium:appActivity. El resto del proyecto (regla, evidencia, reporte) no cambia.
"""

from appium import webdriver
from appium.options.android import UiAutomator2Options

from qakit_mobile import config

# Sin pantallas de bienvenida de Chrome: en un emulador recién creado bloquean el primer test
CHROME_ARGS = ["--disable-fre", "--no-first-run", "--no-default-browser-check", "--disable-notifications"]


def android_chrome_options() -> UiAutomator2Options:
    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.automation_name = "UiAutomator2"
    options.set_capability("browserName", "Chrome")
    options.set_capability("appium:chromeOptions", {"args": CHROME_ARGS, "w3c": True})
    options.set_capability("appium:newCommandTimeout", 180)
    # Un emulador en CI es lento la primera vez: más margen para instalar y levantar el servidor de UiAutomator2
    options.set_capability("appium:uiautomator2ServerInstallTimeout", 120_000)
    options.set_capability("appium:uiautomator2ServerLaunchTimeout", 120_000)
    options.set_capability("appium:adbExecTimeout", 120_000)
    if config.ANDROID_UDID:
        options.set_capability("appium:udid", config.ANDROID_UDID)
    if config.ANDROID_PLATFORM_VERSION:
        options.set_capability("appium:platformVersion", config.ANDROID_PLATFORM_VERSION)
    return options


def start_session() -> webdriver.Remote:
    driver = webdriver.Remote(config.APPIUM_URL, options=android_chrome_options())
    driver.implicitly_wait(0)  # las esperas son explícitas, en los page objects
    driver.set_page_load_timeout(60)
    return driver
