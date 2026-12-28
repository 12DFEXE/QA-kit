# funcional/mobile-appium — E2E en el celular (Python + pytest + Appium)

Pruebas **end-to-end en un celular o emulador Android**, con [Appium](https://appium.io) y su driver UiAutomator2. Los escenarios son de capa `e2e` y llevan además la etiqueta `@mobile`: así `sdd` los separa de los E2E de la web.

El ejemplo abre la [demo-app](../../soporte/demo-app/) en **Chrome del celular** (US1-S10: agregar y borrar un elemento). Para probar una **app nativa** (`.apk`), se cambia solo [qakit_mobile/driver.py](qakit_mobile/driver.py): en vez de `browserName`, `appium:app` con la ruta del `.apk` (o `appPackage` y `appActivity`). La regla, la evidencia y el reporte no cambian.

## Qué hace falta

| Pieza | Para qué | Cómo |
|---|---|---|
| Python 3.11+ y [uv](https://docs.astral.sh/uv/) | correr los tests | `uv sync` |
| Node 22.22+ o 24.15+ | el servidor de Appium | `npm i -g appium@4` y `appium driver install uiautomator2` |
| Android SDK (adb y emulator) | el emulador, o un celular con depuración USB | Android Studio, o las command-line tools |
| Un dispositivo con Chrome | donde corre el test | emulador con imagen **google_apis** (trae Chrome) o un celular real |

## Correr

```bash
# 1. el emulador (o un celular conectado: adb devices lo tiene que listar)
emulator -avd <nombre-del-avd> &

# 2. la demo-app en tu máquina (el emulador la ve en http://10.0.2.2:3000)
QA_USER=qa-bot QA_PASSWORD='<la que quieras>' node ../../soporte/demo-app/server.js &

# 3. Appium, con permiso para bajar el chromedriver que corresponde a la versión de Chrome del celular
appium server --allow-insecure "uiautomator2:chromedriver_autodownload" &

# 4. los tests
bash ci/run-android.sh                       # espera al dispositivo, saca las pantallas de bienvenida de Chrome y corre pytest
uv run pytest --scenario US1-S10             # un escenario
```

En un **celular real**, `UI_BASE_URL` tiene que ser una dirección que el celular alcance (la IP de tu máquina en la misma red, o la URL del entorno de QA), no `10.0.2.2`.

## Configuración por entorno

Igual que los otros proyectos: variables de entorno → `.env.<TEST_ENV>` → `.env` → valores por defecto. Ver [.env.example](.env.example).

| Variable | Para qué | Default |
|---|---|---|
| `APPIUM_URL` | servidor de Appium | `http://127.0.0.1:4723` |
| `UI_BASE_URL` | la app web, vista desde el celular | `http://10.0.2.2:3000` (tu máquina, desde el emulador) |
| `ANDROID_UDID` | qué dispositivo usar si hay varios | — |
| `ANDROID_PLATFORM_VERSION` | versión de Android esperada | — |

## Regla del kit y evidencia

- Cada test lleva **un** `@pytest.mark.scenario("US<n>-S<nn>")`, la capa `@pytest.mark.e2e` y `@pytest.mark.mobile`. Si falta algo, la corrida no arranca.
- El ID viaja al reporte `reports/junit.xml` (`<property name="scenario">`), que lee `sdd verify --etiqueta mobile`.
- Si un test falla, quedan la captura de pantalla del celular y el HTML de la página en `reports/artifacts/`.
- Una sola sesión de Appium por corrida: abrir Chrome en el emulador es lo más lento.

## En el CI

El job `mobile-appium` de [.github/workflows/ci.yml](../../../.github/workflows/ci.yml) habilita KVM, levanta un emulador Android (API 34, google_apis, x86_64) con [android-emulator-runner](https://github.com/ReactiveCircus/android-emulator-runner), arranca la demo-app y Appium, y corre `ci/run-android.sh`. Tarda varios minutos más que los otros jobs: el emulador es lo más pesado. También se puede usar una granja de dispositivos (BrowserStack, Sauce Labs): se cambia `APPIUM_URL` por la de la granja y las capacidades que pida.

Estado: funcional en el CI (emulador Android). iOS no está incluido: necesita macOS y XCUITest.
