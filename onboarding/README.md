# onboarding — Mapa de QA para una empresa nueva

Lee los repositorios de una empresa y arma `qa-map/mapa-qa.md`: qué hay, cómo se prueba hoy, dónde está el riesgo y por dónde empezar.

## 1. Inventario (script, sin IA)

```bash
python scripts/qa_onboard.py ~/empresa/repos              # carpeta que contiene varios repos
python scripts/qa_onboard.py ../api ../web --out qa-map    # repos sueltos; --dias 90 para la ventana de git
```

Detecta, por repo:

- Lenguajes y frameworks de app y de test (npm, .NET, Maven/Gradle, Python, Go).
- Cantidad y ubicación de los tests, los `.feature` y los IDs del kit (`US<n>-S<nn>`).
- CI, contenedores e infraestructura, y specs de API (OpenAPI, proto, GraphQL, Postman).
- Variables de entorno declaradas en `.env.example`: **solo los nombres**.
- Actividad de git y archivos más cambiados (hotspots).
- **Posibles secretos versionados**: se informan, pero no se leen.

Genera `inventory.json` y `mapa-qa.md` (con tabla de repos, alertas, detalle y stack sugerido de `automation/`).

## 2. Comando de IA `/qa-onboard`

[commands/qa-onboard.md](commands/qa-onboard.md) corre el script, lee los archivos clave y completa las secciones de criterio: arquitectura e integraciones, entornos, zonas de riesgo, plan inicial de QA y preguntas para el equipo.

Instalación para Claude Code: copiar el archivo a `~/.claude/commands/` (para todos los proyectos) o a `.claude/commands/` del proyecto. Para que encuentre el script, definir la variable `QA_KIT_HOME` con la ruta del kit. Uso: `/qa-onboard ~/empresa/repos`.

Tests: `python -m unittest discover -s onboarding/tests` (desde la raíz del kit).

Estado: funcional.
