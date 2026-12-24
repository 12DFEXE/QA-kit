---
description: Leer los repositorios de una empresa nueva y armar el mapa de QA (qa-map/mapa-qa.md)
argument-hint: <carpeta con repos | repo1 repo2 ...> [--out qa-map]
---

# Onboarding de QA

Objetivo: entender rápido un sistema nuevo desde el punto de vista de QA y dejarlo escrito en `qa-map/mapa-qa.md`.

Entrada: `$ARGUMENTS` (rutas a repos o a una carpeta que los contiene; opcional `--out <carpeta>`). Si está vacía, preguntá qué rutas analizar.

## 1. Inventario determinístico

Ubicá el script `qa_onboard.py` del QA Kit, en este orden: `$QA_KIT_HOME/onboarding/scripts/qa_onboard.py`, una carpeta `qa-kit` en el directorio actual o en el home del usuario. Si no lo encontrás, preguntá dónde está el kit.

Ejecutalo con las rutas recibidas (en Windows, si `python` no existe, usá `py`):

```
python <kit>/onboarding/scripts/qa_onboard.py <rutas> --out <salida>
```

Genera `inventory.json` (datos crudos) y `mapa-qa.md`, con las secciones 1 a 3 completas y las secciones 4 a 8 marcadas **(IA)** para completar.

Si el script avisa que una ruta no tiene repos, confirmá con el usuario si la ruta es correcta antes de seguir.

Si la salida ya tenía un inventario, el mapa trae "Cambios desde el inventario anterior". En ese caso no rehagas todo: actualizá las secciones 4 a 8 según esos cambios y conservá lo que el equipo ya validó.

## 2. Lectura dirigida

Leé `inventory.json` y, por cada repo, solo lo necesario:

- `README` y documentación de arquitectura, si existe.
- Pipelines de CI listados: qué jobs hay, a qué entornos despliegan y qué tests corren. `ci_corre_tests` trae los comandos de test encontrados; si está vacío, buscá si los tests se llaman desde un script o una acción aparte antes de confirmar la alerta "el CI no corre ningún test". `seguridad_en_ci` trae los análisis de seguridad encontrados (dependencias vulnerables, SAST, DAST, secretos, Dependabot); si está vacío, preguntá si se hacen en otra herramienta (por ejemplo, un escaneo en la plataforma del repo) antes de confirmar la alerta y proponer agregar uno.
- En un monorepo, `proyectos` lista cada carpeta con manifiesto, con sus lenguajes, sus tests por capa (`tests_por_capa`) y su stack sugerido: analizá cada proyecto por separado.
- `docker-compose` y charts: servicios, bases de datos, colas y puertos.
- Variables de entorno declaradas (solo los nombres): las `*_URL`, `*_HOST` y `*_ENDPOINT` muestran las integraciones entre servicios y con terceros.
- Specs de API: recursos principales y autenticación.
- Unos pocos tests existentes por repo: estilo y cómo se ejecutan. Confirmá la capa que el inventario asignó (`tests_por_capa`: unit, api, e2e o perf, heurística por carpeta, tipo de archivo y contenido) y corregila en el mapa si no coincide.
- Los archivos más cambiados: qué módulo son.

## 3. Completar las secciones (IA) de `mapa-qa.md`

Reemplazá cada marcador `<...>` de las secciones 4 a 8:

4. **Arquitectura e integraciones:** qué servicio llama a cuál, datos, colas y terceros. Si ayuda, sumá un diagrama Mermaid corto.
5. **Entornos y cómo correr los tests:** entornos que aparecen en CI y el comando exacto para correr cada suite.
6. **Zonas de riesgo:** dinero, autenticación y permisos, datos personales, integraciones externas y hotspots de cambios. Cada una con su motivo y su fuente (archivo).
7. **Plan inicial de QA:** reemplazá solo el marcador; la subsección "Para arrancar (comandos del kit)" la genera el script y se conserva. Por repo (y por proyecto en un monorepo), qué capa falta (unit, API o E2E; partí de las alertas de capa faltante del mapa), qué stack de `automation/` del kit conviene (empezá por el sugerido en la tabla) y qué 2 o 3 flujos cubrir primero con `sdd/` y `manual/`. Donde `reporte_junit` y la tabla «¿Ya hay automatización?» muestran un proyecto de tests existente, el plan usa ese proyecto: no recomiendes copiar un stack del kit ahí.
8. **Preguntas para el equipo:** lo que no se pudo deducir del código (accesos, datos de prueba, ambientes, ownership).

## Reglas

- Nunca abras ni copies el contenido de archivos `.env`, claves o credenciales. Si el inventario marca posibles secretos (por nombre en `posibles_secretos_versionados` o por contenido en `posibles_secretos_en_contenido`), informalos como alerta con archivo y línea, sin abrir esas líneas ni copiar el valor.
- No inventes: si algo no surge de los archivos, va a Preguntas.
- No modifiques los repos analizados. Solo escribís en la carpeta de salida.
- Al terminar, respondé con un resumen de 5 a 8 líneas: cantidad de repos, stack dominante, alertas principales y las 3 primeras acciones recomendadas.
