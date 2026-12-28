#!/usr/bin/env bash
# Corre los escenarios mobile en el emulador que ya levantó el CI (o en un celular conectado por adb).
# Uso, desde la carpeta del proyecto:  bash ci/run-android.sh
set -euo pipefail
adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 2; done
if ! adb shell pm list packages | grep -q '^package:com.android.chrome$'; then
  echo "El dispositivo no tiene Chrome (com.android.chrome): usá una imagen google_apis o instalalo." >&2
  exit 1
fi
# Chrome sin pantallas de bienvenida (en un emulador debuggable lee este archivo al arrancar)
adb shell "echo '_ --disable-fre --no-first-run --no-default-browser-check' > /data/local/tmp/chrome-command-line"
adb shell am set-debug-app --persistent com.android.chrome >/dev/null 2>&1 || true
mkdir -p reports
uv run pytest "$@"
