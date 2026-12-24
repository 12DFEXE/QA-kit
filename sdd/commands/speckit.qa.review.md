---
description: "Revisar si la spec se puede probar: criterios ambiguos, requisitos sin criterio, casos borde y preguntas para clarify"
---

# QA · Revisión de la spec

## Entrada del usuario

```text
$ARGUMENTS
```

Tené en cuenta la entrada del usuario (si no está vacía): puede acotar la revisión a una historia o a ciertos requisitos.

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y `FEATURE_SPEC`, y definí `QA_DIR = FEATURE_DIR/qa`. Si `FEATURE_SPEC` no existe, detenete y pedí correr primero `__SPECKIT_COMMAND_SPECIFY__`.
2. **Hallazgos automáticos.** Ejecutá:
   `python .specify/extensions/qa/scripts/qa_check.py review --spec "<FEATURE_SPEC>"`
   (en Windows, si `python` no existe, usá `py`). Señala aclaraciones pendientes (`R001`), términos vagos (`R002`), historias sin escenarios de aceptación (`R003`), requisitos no obligatorios (`R004`), spec sin requisitos (`R005`), falta de casos borde (`R006`) y specs que hablan de login, permisos, datos personales o pagos sin ningún requisito que diga qué pasa sin permiso o con credenciales inválidas (`R007`).
3. **Revisión de criterio.** Leé `spec.md` completo y, por cada requisito `FR-###` y cada historia, preguntate:
   - ¿El resultado esperado es observable y medible (un valor, un estado, un mensaje, un código), o depende de una opinión?
   - ¿Está el caso negativo (dato inválido, sin permiso, recurso inexistente) y qué debe pasar?
   - ¿Hay límites (mínimos, máximos, vacíos, longitudes, cantidades) sin valor definido?
   - ¿Hay reglas que se contradicen o dependen de algo no especificado (otro sistema, un rol, una configuración)?
   - Seguridad: ¿qué pasa sin sesión, con un token inválido o vencido, con el rol equivocado o con los datos de otro usuario? ¿Hay datos que no deben mostrarse (enmascarados) ni quedar en logs? ¿Hay bloqueo por intentos fallidos?
   - ¿Hay requisitos no funcionales (rendimiento, seguridad, accesibilidad) sin un umbral que se pueda verificar? Para rendimiento, preguntá el número, la carga y el entorno donde vale (por ejemplo "p95 menor a 500 ms con 200 usuarios en UAT"): sin eso no se puede escribir un escenario `perf`.
4. **Escribir** `QA_DIR/review.md` con la plantilla `.specify/extensions/qa/templates/review-template.md`. Cada pregunta tiene que poder responderse con un dato concreto y nombra el requisito o la historia que afecta.
5. **No modifiques `spec.md`**: la revisión informa; la spec la cambia el equipo (por ejemplo con `__SPECKIT_COMMAND_CLARIFY__`, usando estas preguntas).
6. **Informar**: veredicto de la revisión, cantidad de hallazgos y las 3 preguntas más importantes. Próximo paso sugerido: `__SPECKIT_COMMAND_CLARIFY__` si hay preguntas abiertas; si no, `__SPECKIT_COMMAND_PLAN__` (antes de planificar se ofrece `__SPECKIT_COMMAND_QA_IMPACT__`).

## Reglas

- No inventes respuestas: lo que la spec no dice va como pregunta o como supuesto explícito.
- No escribas credenciales, tokens ni datos personales reales.
