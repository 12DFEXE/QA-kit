using System.Runtime.CompilerServices;
using Microsoft.Playwright;
using QaKit.Tests.Config;

namespace QaKit.Tests.Support;

/// <summary>
/// Un navegador por clase de test. Cada test corre en su propio contexto aislado, que se cierra
/// siempre al terminar. Si el test falla, guarda captura y trace en reports/evidence/&lt;test&gt;/.
/// Con authenticated: true el contexto arranca con la sesión del usuario de prueba (login por API,
/// una sola vez por clase), sin pasar por la pantalla de login.
/// </summary>
public sealed class BrowserFixture : IAsyncLifetime
{
    private IPlaywright? _playwright;
    private string? _sessionState;
    public IBrowser Browser { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        _playwright = await Playwright.CreateAsync();
        Browser = await _playwright.Chromium.LaunchAsync(new() { Headless = TestEnv.Headless });
    }

    /// <summary>Ejecuta el cuerpo del test con una página nueva. Uso: await browser.RunAsync(async page => { ... });</summary>
    public async Task RunAsync(Func<IPage, Task> body, bool authenticated = false, [CallerMemberName] string testName = "")
    {
        var options = new BrowserNewContextOptions { BaseURL = TestEnv.UiBaseUrl };
        if (authenticated) options.StorageState = await SessionStateAsync();
        var context = await Browser.NewContextAsync(options);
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

    /// <summary>Ingresa por API una vez y guarda las cookies de sesión para reutilizarlas.</summary>
    private async Task<string> SessionStateAsync()
    {
        if (_sessionState is not null) return _sessionState;
        var (user, password) = TestEnv.Credentials();
        await using var api = await _playwright!.APIRequest.NewContextAsync(new() { BaseURL = TestEnv.ApiBaseUrl });
        var response = await api.PostAsync("/api/auth/login", new() { DataObject = new { username = user, password } });
        if (!response.Ok) throw new InvalidOperationException($"No se pudo iniciar sesión: {response.Status}");
        _sessionState = await api.StorageStateAsync();
        return _sessionState;
    }

    public async Task DisposeAsync()
    {
        await Browser.CloseAsync();
        _playwright?.Dispose();
    }
}
