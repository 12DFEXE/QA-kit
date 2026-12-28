---
description: "Analizar el impacto de la historia y escribir la Test Strategy con la Matriz de escenarios (ID y capa única)"
---

# QA · Impacto y Test Strategy

## Entrada del usuario

```text
$ARGUMENTS
```

Tené en cuenta la entrada del usuario (si no está vacía): puede acotar el alcance, marcar riesgos o pedir una capa en particular.

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only` y leé `FEATURE_DIR` y `FEATURE_SPEC` del JSON. Definí `QA_DIR = FEATURE_DIR/qa`. Si `FEATURE_SPEC` no existe, detenete y pedí correr primero `__SPECKIT_COMMAND_SPECIFY__`.
2. **Leer contexto.** Leé `spec.md` completo y, si existe, `QA_DIR/review.md` (preguntas abiertas y supuestos de la revisión: lo que siga sin respuesta va como supuesto o riesgo). Si ya existen, leé también `plan.md`, `data-model.md` y `contracts/` (este comando corre antes de `plan`, así que normalmente todavía no están). Mirá el código del repo solo donde haga falta para entender qué módulos toca el cambio.
3. **Analizar impacto.** Listá áreas afectadas, qué cambia en cada una y su riesgo (Alto/Medio/Bajo). El riesgo sube si hay dinero, datos personales, permisos, integraciones externas o flujos muy usados. Anotá la regresión a revisar y lo que queda fuera de alcance.
4. **Armar la Matriz de escenarios.** Por cada historia de usuario `User Story <n>` y cada criterio de aceptación o requisito `FR-###`, definí uno o más escenarios con comportamiento observable.
   - **ID:** `US<n>-S<nn>`, donde `<n>` es el número de la User Story de `spec.md` y `<nn>` es correlativo de dos dígitos (`S01`, `S02`…). Un ID nunca se reutiliza.
   - **Capa (una sola):** la capa más baja donde el comportamiento se puede observar y fallar por la razón correcta:
     - `unit` → reglas, cálculos y validaciones sin I/O: una función o una clase.
     - `component` → un servicio o un componente de UI entero, levantado dentro del test por su interfaz (sus endpoints, el componente renderizado), con las dependencias externas simuladas (base en memoria o en contenedor, otros servicios con mocks). No necesita entorno: corre en cada PR.
     - `api` → contratos, códigos de estado, permisos, persistencia vista desde la API, contra el sistema desplegado con sus dependencias reales (incluye la integración entre servicios).
     - `e2e` → recorridos del usuario que dependen de la UI integrada. Usar con moderación.
     - `perf` → tiempo de respuesta, throughput o errores bajo carga, cuando la spec tiene un requisito de rendimiento. El título dice el umbral con su número y la carga (por ejemplo `p95 < 500 ms y errores < 1 % con 20 usuarios`): sin número es error `E023`. Si la spec pide rendimiento sin un número, va como pregunta abierta, no como escenario.
   - **Seguridad (tipo, no capa):** si el impacto tiene un riesgo Alto de login, sesión, permisos, datos personales o dinero, sumá escenarios de seguridad en la capa donde se observan: sin token o con un token inválido (`api`), acceso a datos de otro usuario (`api`), área privada sin sesión (`e2e`). En el `.feature` llevan la etiqueta `@seguridad` además de la capa; sin ninguno, el lint da `W022`. Un escaneo DAST de la aplicación desplegada es un escenario más, con `@seguridad @dast`, que corre `automation/seguridad/zap`.
   - Un mismo comportamiento **no** se repite en dos capas. Si parece necesario, son dos escenarios distintos con dos IDs y dos comportamientos distintos.
   - **Requisitos:** los `FR-###` que cubre, solo los que existen en `spec.md`. Todo `FR-###` de `spec.md` debe quedar cubierto por al menos un escenario.
   - **Prioridad:** `Alta`, `Media` o `Baja` (otro valor es error `E014`).
5. **Escribir** `QA_DIR/strategy.md` usando la plantilla `.specify/extensions/qa/templates/strategy-template.md`. Conservá exactamente las columnas de la Matriz (`ID | Escenario | Capa | Requisitos | Prioridad`): la lee el validador. Reemplazá **todos** los textos `<...>` de la plantilla; si algo no se sabe todavía, escribilo como pregunta abierta (un texto de la plantilla que quede es error `E016`). Si `strategy.md` ya existe, actualizalo sin cambiar IDs existentes; los escenarios nuevos toman el siguiente número libre.
6. **Informar** en la respuesta: ruta del archivo, cantidad de escenarios por capa, riesgos altos y preguntas abiertas para el equipo. Próximo paso sugerido: `__SPECKIT_COMMAND_QA_BDD__`.

## Reglas

- No escribas credenciales, tokens ni datos personales reales en ningún archivo.
- No inventes requisitos: si algo no está en `spec.md`, va como pregunta abierta o supuesto.
