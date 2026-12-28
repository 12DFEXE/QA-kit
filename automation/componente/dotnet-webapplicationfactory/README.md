# componente/dotnet-webapplicationfactory

Test de componente con xUnit y `WebApplicationFactory<Program>` (paquete `Microsoft.AspNetCore.Mvc.Testing`), para servicios ASP.NET Core.

```bash
dotnet test PostsService.Tests --logger "trx;LogFileName=results.trx" --results-directory reports
```

- `PostsService/` es un servicio de ejemplo (minimal API) que replica la validación del alta de posts de la demo-app. Sus dependencias (`IPostStore`, `ITokenValidator`) entran por inyección.
- El test levanta el servicio en un `TestServer` en memoria y las reemplaza con `ConfigureTestServices`: un store espía y un validador que acepta solo el token que genera el test.
- `public partial class Program;` en `Program.cs` es lo que necesita `WebApplicationFactory` para encontrar la app: en tu servicio va igual.

Escenario: `@US1-S06` (ver [component](../README.md)). Estado: funcional.
