# python-pytest

Plantilla de automatización en Python con pytest.

- Capas: API (cliente HTTP) y E2E (navegador), según lo que fije la Test Strategy.
- Cada test se marca con su ID `@US<n>-S<nn>` (por ejemplo, como marker de pytest).
- Credenciales y URLs por variables de entorno, nunca en el repo.

Estado: pendiente.
