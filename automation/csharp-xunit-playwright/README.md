# csharp-xunit-playwright

Plantilla de automatización en C# (.NET 10) con xUnit: capa **API** (HttpClient) y capa **E2E** (Playwright para .NET).

**Requisitos:** .NET SDK 10 y PowerShell 7 (`pwsh`) para instalar el navegador.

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

**Nuevo test:** `[Fact(DisplayName = "@US<n>-S<nn> ...")]` + `[Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US<n>-S<nn>")]`.

**Configuración:** `UI_BASE_URL`, `API_BASE_URL` y `HEADLESS=false`. Los secretos van en variables de entorno, nunca en el repo.

Estado: funcional. Ejemplos contra una demo pública.
