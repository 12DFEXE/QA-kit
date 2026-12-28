#!/usr/bin/env python3
"""Corre cada plan de plans/*.yaml con ZAP y convierte los reportes a JUnit XML (reports/junit-<ID>.xml).

Configuración: variables de entorno > .env.<TEST_ENV> > .env (como los otros stacks).
ZAP_MODE: auto (ZAP instalado si lo encuentra; si no, Docker), local o docker.

    python run.py                                   # todos los planes
    python run.py plans/US2-S05_escaneo_pasivo.yaml

El escaneo es pasivo y sin usuario: no necesita credenciales y no envía ataques.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zap_to_junit  # noqa: E402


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


def local_zap(cfg: dict[str, str]) -> str | None:
    names = ("zap.bat", "zap.sh") if os.name == "nt" else ("zap.sh",)
    home = cfg.get("ZAP_HOME")
    if home:
        for name in names:
            if (Path(home) / name).exists():
                return str(Path(home) / name)
    for name in (*names, "zap"):
        found = shutil.which(name)
        if found:
            return found
    return None


def docker_target(url: str) -> tuple[str, list[str]]:
    """URL vista desde el contenedor y opciones de red: en Linux, la red del host; si no, host.docker.internal."""
    if platform.system() == "Linux":
        return url, ["--network", "host"]
    parts = urlsplit(url)
    if parts.hostname in ("localhost", "127.0.0.1"):
        netloc = "host.docker.internal" + (f":{parts.port}" if parts.port else "")
        url = urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    return url, []


def run_plan(plan: Path, cfg: dict[str, str], reports: Path) -> int:
    target = (cfg.get("ZAP_TARGET") or cfg.get("UI_BASE_URL") or "http://localhost:3000").rstrip("/")
    mode = cfg.get("ZAP_MODE", "auto").lower()
    zap = local_zap(cfg) if mode in ("auto", "local") else None
    if mode == "local" and not zap:
        sys.exit("No se encontró ZAP: definí ZAP_HOME, agregá zap al PATH o usá ZAP_MODE=docker.")
    log = reports / f"{plan.stem}.log"
    if zap:
        with tempfile.TemporaryDirectory(prefix="zap-home-") as home:  # perfil propio: no toca el de un ZAP abierto
            env = {**os.environ, "ZAP_TARGET": target, "ZAP_REPORT_DIR": str(reports)}
            cmd = [zap, "-cmd", "-dir", home, "-autorun", str(plan)]
            print(f"ZAP local · {plan.name} → {target}")
            with log.open("w", encoding="utf-8") as out:
                return subprocess.run(cmd, cwd=Path(zap).parent, env=env, stdout=out, stderr=subprocess.STDOUT).returncode
    if not shutil.which("docker"):
        sys.exit("No se encontró ZAP ni Docker: instalá uno de los dos (ver README).")
    url, network = docker_target(target)
    rel = plan.resolve().relative_to(HERE).as_posix()
    cmd = ["docker", "run", "--rm", *network, "-v", f"{HERE}:/zap/wrk:rw",
           "-e", f"ZAP_TARGET={url}", "-e", "ZAP_REPORT_DIR=/zap/wrk/reports",
           cfg.get("ZAP_IMAGE", "ghcr.io/zaproxy/zaproxy:stable"), "zap.sh", "-cmd", "-autorun", f"/zap/wrk/{rel}"]
    print(f"ZAP en Docker · {plan.name} → {url}")
    with log.open("w", encoding="utf-8") as out:
        return subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT).returncode


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cfg = settings()
    plans = [Path(p).resolve() for p in argv] or sorted((HERE / "plans").glob("*.yaml"))
    reports = HERE / "reports"
    reports.mkdir(exist_ok=True)
    if os.name != "nt":
        reports.chmod(0o777)  # el usuario del contenedor de ZAP no es el del runner
    found = []
    for plan in plans:
        scenario = zap_to_junit.scenario_of(plan)
        report = reports / f"zap-{scenario}.json"
        report.unlink(missing_ok=True)
        (reports / f"junit-{scenario}.xml").unlink(missing_ok=True)  # sin restos de una corrida anterior
        rc = run_plan(plan, cfg, reports)
        if report.exists():
            found.append(report)
        else:
            print(f"{scenario}: ZAP no dejó el reporte (código {rc}); revisá reports/{plan.stem}.log")
    if not found:
        return 1
    rc = zap_to_junit.main([*map(str, found), "--umbrales", str(HERE / "umbrales.json"), "--out-dir", str(reports)])
    return rc or (1 if len(found) < len(plans) else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
