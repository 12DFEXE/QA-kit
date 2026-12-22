using System.Runtime.CompilerServices;
using Microsoft.Playwright;
using QaKit.Tests.Config;

namespace QaKit.Tests.Support;

/// <summary>
/// Un navegador por clase de test. Cada test corre en su propio contexto aislado, que se cierra
/// siempre al terminar. Si el test falla, guarda captura y trace en reports/evidence/&lt;test&gt;/.
/// </summary>
public sealed class BrowserFixture : IAsyncLifetime
{
    private IPlaywright? _playwright;
    public IBrowser Browser { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        _playwright = await Playwright.CreateAsync();
        Browser = await _playwright.Chromium.LaunchAsync(new() { Headless = TestEnv.Headless });
    }

    /// <summary>Ejecuta el cuerpo del test con una página nueva. Uso: await browser.RunAsync(async page => { ... });</summary>
    public async Task RunAsync(Func<IPage, Task> body, [CallerMemberName] string testName = "")
    {
        var context = await Browser.NewContextAsync(new() { BaseURL = TestEnv.UiBaseUrl });
        context.SetDefaultTimeout(15_000); // un elemento que no aparece en 15 s es una falla, no una espera
        await context.Tracing.StartAsync(new() { Screenshots = true, Snapshots = true });
        var page = await context.NewPageAsync();
        try
        {
            await body(page);
            await context.Tracing.StopAsync();
        }
        catch
        {
            var dir = Evidence.DirFor(testName);
            try { await page.ScreenshotAsync(new() { Path = Path.Combine(dir, "screenshot.png"), FullPage = true }); }
            catch (PlaywrightException) { /* la página pudo haberse cerrado */ }
            await context.Tracing.StopAsync(new() { Path = Path.Combine(dir, "trace.zip") });
            throw;
        }
        finally
        {
            await context.CloseAsync();
        }
    }

    public async Task DisposeAsync()
    {
        await Browser.CloseAsync();
        _playwright?.Dispose();
    }
}
