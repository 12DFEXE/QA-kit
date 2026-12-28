# performance — capa `perf`

Tiempos de respuesta y errores bajo carga, con el umbral de cada escenario como condición de pasa o falla. Los dos dejan un reporte JUnit por escenario que lee `sdd verify`.

| Herramienta | Carpeta | Cuándo elegirla |
|---|---|---|
| k6 | [k6/](k6/) | Scripts en JavaScript; la opción por defecto |
| JMeter | [jmeter/](jmeter/) | Si el equipo ya usa JMeter o planes `.jmx` |

No dependen del lenguaje del equipo: prueban la aplicación desplegada desde afuera.
