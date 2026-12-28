# csharp-xunit-playwright

Plantilla de automatización en C# (.NET 10) con xUnit: capa **API** (HttpClient) y capa **E2E** (Playwright para .NET).

**Requisitos:** .NET SDK 10 y PowerShell 7 (`pwsh`) para instalar el navegador.

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) y definir `QA_USER` / `QA_PASSWORD` (las mismas que la demo-app).

```bash
cd QaKit.Tests
dotnet build
pwsh bin/Debug/net10.0/playwright.ps1 install chromium   # una vez
dotnet test                                    # toda la suite
dotnet test --filter "Layer=api"               # solo capa API
dotnet test --filter "Scenario=US1-S03"        # un escenario por ID
dotnet test --logger "trx;LogFileName=results.trx" --results-directory ../reports   # reporte que lee sdd verify
```

**Estructura:** `Config` (variables de entorno), `Api` (clientes de API), `Pages` (page objects), `Support` (fixture del navegador y nombres de Trait), `Tests/Api` y `Tests/E2E`.

**Nuevo test:** `[Fact(DisplayName = "@US<n>-S<nn> ...")]` + `[Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US<n>-S<nn>")]`. Los E2E se escriben como `=> browser.RunAsync(async page => { ... })`.

**Regla del kit:** `Guard/QaRuleTests` falla si un test no tiene un único ID y una única capa, si el `DisplayName` no coincide con el ID o si la capa no coincide con la carpeta. Corre en cada `dotnet test` completo (`--filter "Layer=guard"` para correrlo solo).

**Evidencia al fallar:** E2E guarda captura y trace en `reports/evidence/<test>/`, y cada contexto del navegador se cierra siempre. API escribe el request y la response en la salida del test, con `Authorization` y `Cookie` ocultos.

**Configuración:** copiar `.env.example` a `.env` (o `.env.<TEST_ENV>`) y completar `QA_USER` / `QA_PASSWORD`; las variables de entorno tienen prioridad. Ver [automation/README](../../README.md#configuración-por-entorno). Los `.env` no se versionan.

**Autenticación:** `ApiSession.TokenAsync()` hace login una sola vez por corrida y comparte el token (`new PostsClient(output, token)`; sin token para probar el 401). Los E2E que necesitan sesión usan `browser.RunAsync(..., authenticated: true)`, que reutiliza el estado de login.

**Datos y contratos:** `PostData` crea posts únicos por API y los borra en `DisposeAsync` (`Data/PostData.cs`, builder `PostBuilder.New()`). `Contract.AssertValid("post", json)` valida contra `../contracts` con JsonSchema.Net (`Support/Contract.cs`).

Estado: funcional. Ejemplos contra la [demo-app](../../soporte/demo-app/) local.
