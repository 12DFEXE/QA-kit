# component — Plantillas de tests de componente

**Qué es la capa `component`:** un servicio o un componente de UI entero, levantado **dentro del test** por su interfaz (sus endpoints, el componente renderizado), con las dependencias externas reemplazadas por dobles: base de datos, otros servicios, autenticación. No necesita un entorno desplegado, así que corre en cada PR.

**Dónde van:** en el **repo de la app**, junto al código, con el framework de tests que ya usa desarrollo. No van en el proyecto de tests de QA, porque tienen que importar la app. Por eso estas plantillas no se copian enteras: muestran el patrón de cada framework para escribir el primer test.

| Plantilla | Framework | Cómo levanta el componente | Cómo reemplaza las dependencias | Correr |
|---|---|---|---|---|
| [node-test/](node-test/) | `node:test` (Node 22+) | `createApp()` de la [demo-app](../soporte/demo-app/) en un puerto libre del proceso | `store` inyectado (un espía que registra lo que se guarda) | `npm test` |
| [dotnet-webapplicationfactory/](dotnet-webapplicationfactory/) | xUnit + `WebApplicationFactory` | `TestServer` en memoria | `ConfigureTestServices` | `dotnet test PostsService.Tests` |
| [java-spring-mockmvc/](java-spring-mockmvc/) | JUnit + Spring `@WebMvcTest` | `MockMvc`, sin servidor HTTP | `@MockitoBean` | `./mvnw test` |
| [python-fastapi/](python-fastapi/) | pytest + `TestClient` | la app FastAPI en el proceso | `app.dependency_overrides` | `uv run pytest` |

Las cuatro implementan el mismo escenario, `@US1-S06`: crear un post con datos inválidos devuelve 400 con el detalle de cada campo **y no lo guarda**. Eso último solo se puede comprobar en esta capa, porque el test controla el store. La de Node prueba la demo-app real; las otras tres traen un servicio de ejemplo mínimo que replica esa validación, porque el componente tiene que estar escrito en el lenguaje del test.

**Reglas que siguen las cuatro:**
- El ID `@US<n>-S<nn>` va en el nombre del test y cada una deja un reporte JUnit XML o TRX, como los stacks: `sdd verify --capas component` lo lee.
- Se reemplazan las **dependencias**, nunca la lógica que se prueba: si se reemplaza la validación, el test ya no prueba nada.
- Los tokens y claves los genera el test y solo viven ahí: no hay credenciales en archivos ni en variables de entorno.

**En tu proyecto:** copiá el test de la plantilla de tu framework al repo de la app, cambiá el import por tu app y los dobles por los de tus dependencias. Después, `qa_check.py config --init` (en [sdd](../../sdd/)) con `carpetas.component` apuntando a esa carpeta, para que `sdd tasks` mande ahí los escenarios `component`.

Estado: funcional.
