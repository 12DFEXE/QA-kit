#!/usr/bin/env python3
"""Corre cada plan de plans/*.jmx con JMeter y convierte los resultados a JUnit XML (reports/junit-<ID>.xml).

Configuración: variables de entorno > .env.<TEST_ENV> > .env (como los otros stacks). QA_USER y QA_PASSWORD
llegan a JMeter en un archivo de propiedades temporal (-q) que se borra al terminar: nunca en la línea de comandos. JMeter: JMETER_HOME o `jmeter` en el PATH.

    python run.py                         # todos los planes
    python run.py plans/US1-S08_consulta_post.jmx
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jtl_to_junit  # noqa: E402


def env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                out[key.replace("export ", "").strip()] = value.strip().strip("'\"")
    return out


def settings() -> dict[str, str]:
    base = env_file(HERE / ".env")
    test_env = os.environ.get("TEST_ENV") or base.get("TEST_ENV") or "local"
    merged = {**base, **env_file(HERE / f".env.{test_env}")}
    merged.update({k: v for k, v in os.environ.items() if v})
    return merged


def jmeter_bin(cfg: dict[str, str]) -> str:
    home = cfg.get("JMETER_HOME")
    if home:
        for name in ("jmeter.bat", "jmeter") if os.name == "nt" else ("jmeter",):
            if (Path(home) / "bin" / name).exists():
                return str(Path(home) / "bin" / name)
    found = shutil.which("jmeter")
    if not found:
        sys.exit("No se encontró JMeter: definí JMETER_HOME o agregá jmeter al PATH.")
    return found


def main(argv: list[str]) -> int:
    cfg = settings()
    missing = [n for n in ("QA_USER", "QA_PASSWORD") if not cfg.get(n)]
    if missing:
        sys.exit(f"Faltan {' y '.join(missing)}: definilas como variables de entorno o en .env (ver .env.example).")
    plans = [Path(p).resolve() for p in argv] or sorted((HERE / "plans").glob("*.jmx"))
    reports = HERE / "reports"
    reports.mkdir(exist_ok=True)
    for old in reports.glob("junit-*.xml"):  # un JUnit de una corrida anterior no puede pasar por resultado
        old.unlink()
    env = {**os.environ, **cfg}
    fd, secret_props = tempfile.mkstemp(suffix=".properties")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(f"QA_USER={_escape(cfg['QA_USER'])}\nQA_PASSWORD={_escape(cfg['QA_PASSWORD'])}\n")
        jtls = run_plans(plans, reports, cfg, env, secret_props)
    finally:
        os.unlink(secret_props)
    if not jtls:
        sys.exit("JMeter no dejó resultados: revisá reports/*.log.")
    return jtl_to_junit.main([*map(str, jtls), "--umbrales", str(HERE / "umbrales.json"), "--out-dir", str(reports)])


def _escape(value: str) -> str:
    """Valor seguro para un .properties de Java (barras, espacios iniciales y caracteres especiales)."""
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace(":", "\\:").replace("=", "\\=").replace("#", "\\#").replace("!", "\\!")


def run_plans(plans: list[Path], reports: Path, cfg: dict[str, str], env: dict[str, str], secret_props: str) -> list[Path]:
    jtls = []
    for plan in plans:
        jtl = reports / f"{plan.stem}.jtl"
        jtl.unlink(missing_ok=True)  # JMeter agrega al final de un .jtl existente
        cmd = [jmeter_bin(cfg), "-n", "-t", str(plan), "-l", str(jtl), "-j", str(reports / f"{plan.stem}.log"), "-q", secret_props,
               f"-JAPI_BASE_URL={cfg.get('API_BASE_URL', 'http://localhost:3000')}",
               f"-JVUS={cfg.get('VUS', '20')}", f"-JDURATION={cfg.get('DURATION', '30')}"]
        print(f"JMeter: {plan.name}")
        subprocess.run(cmd, env=env, check=False, stdout=subprocess.DEVNULL)
        if jtl.exists():
            jtls.append(jtl)
    return jtls


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
