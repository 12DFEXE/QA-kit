# Test Strategy — US<n> <título de la historia>

> Generado por `speckit.qa.impact`. La Matriz de escenarios es la fuente de verdad de la capa de cada escenario.

## 1. Impacto

| Área | Cambio | Riesgo (Alto/Medio/Bajo) | Motivo |
|---|---|---|---|
| <módulo, servicio o pantalla> | <qué cambia> | <riesgo> | <por qué: dinero, datos, seguridad, uso, integración> |

**Regresión a revisar:** <funcionalidades existentes que pueden romperse>
**Fuera de alcance:** <lo que explícitamente no se prueba y por qué>

## 2. Enfoque por capa

| Capa | Qué se prueba ahí | Herramienta |
|---|---|---|
| unit | Reglas y cálculos aislados | <framework del repo> |
| component | El servicio o el componente de UI solo, con dependencias simuladas (corre en cada PR) | <framework del repo> |
| api | Contratos, códigos de estado, validaciones, permisos | <stack de automation/> |
| e2e | Recorridos de usuario de punta a punta por la UI | <stack de automation/> |
| perf | Tiempo de respuesta y errores bajo carga, con umbral y carga explícitos (solo si la spec pide rendimiento) | <k6 u otra herramienta del equipo> |

**Seguridad** (tipo de prueba, no capa; etiqueta `@seguridad`): <qué casos de seguridad hay y en qué capa: sin sesión, token inválido, datos de otro usuario, escaneo DAST con `@dast`; o por qué no aplica>

## 3. Matriz de escenarios

| ID | Escenario | Capa | Requisitos | Prioridad |
|---|---|---|---|---|
| US<n>-S01 | <comportamiento observable> | <unit\|component\|api\|e2e\|perf> | FR-001 | <Alta\|Media\|Baja> |

## 4. Entornos y datos

- **Entornos:** <dónde se prueba; URLs por variables de entorno>
- **Datos:** <qué datos hacen falta y cómo se preparan>
- **Dependencias externas:** <servicios de terceros, mocks o sandbox>

## 5. Riesgos y supuestos

| Riesgo o supuesto | Mitigación |
|---|---|
| <riesgo> | <cómo se reduce> |

## 6. Criterios de salida

- Escenarios de prioridad Alta en estado OK.
- Sin bugs abiertos de severidad Crítica o Alta.
- <otros>
