"""Log de requests y responses para clientes de API (pytest lo muestra si el test falla).

Oculta credenciales: headers Authorization/Cookie y campos JSON como password o token.
"""

import logging
import re

import requests

log = logging.getLogger("qakit.api")
SENSITIVE_HEADERS = {"authorization", "cookie", "set-cookie", "x-api-key"}
SECRET_FIELD = re.compile(r'"(password|token|access_token|refresh_token|secret)"\s*:\s*"[^"]*"', re.I)
MAX_BODY = 2000


def _headers(headers) -> str:
    return "".join(f"\n   {k}: {'***' if k.lower() in SENSITIVE_HEADERS else v}" for k, v in headers.items())


def _body(body) -> str:
    if not body:
        return ""
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    text = SECRET_FIELD.sub(r'"\1":"***"', text)
    return "\n   " + (text[:MAX_BODY] + "…(truncado)" if len(text) > MAX_BODY else text)


def log_exchange(response: requests.Response, *args, **kwargs) -> None:
    """Hook de requests: session.hooks["response"].append(log_exchange)."""
    req = response.request
    log.info("→ %s %s%s%s", req.method, req.url, _headers(req.headers), _body(req.body))
    log.info("← %s %s%s%s", response.status_code, response.reason, _headers(response.headers), _body(response.text))


def logged_session() -> requests.Session:
    session = requests.Session()
    session.hooks["response"].append(log_exchange)
    return session
