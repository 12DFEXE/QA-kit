using QaKit.Tests.Config;
using QaKit.Tests.Pages;
using QaKit.Tests.Support;
using static Microsoft.Playwright.Assertions;

namespace QaKit.Tests.Tests.E2E;

/// <summary>US2 · Área privada</summary>
public sealed class SecureTests(BrowserFixture browser) : IClassFixture<BrowserFixture>
{
    // authenticated: true → la sesión llega lista (login por API), sin pasar por la pantalla de login.
    [Fact(DisplayName = "@US2-S03 un usuario que ingresó ve su nombre en el área privada")]
    [Trait(Layer.Name, Layer.E2E), Trait(Scenario.Name, "US2-S03")]
    public Task LoggedUserSeesSecureArea() => browser.RunAsync(async page =>
    {
        var secure = new SecurePage(page);

        await secure.OpenAsync();

        await Expect(secure.Welcome).ToHaveTextAsync($"Hola, {TestEnv.Credentials().Username}");
    }, authenticated: true);

    // authenticated: false → contexto sin cookies: nadie ingresó.
    [Fact(DisplayName = "@US2-S04 sin sesión el área privada redirige al login")]
    [Trait(Layer.Name, Layer.E2E), Trait(Scenario.Name, "US2-S04")]
    public Task AnonymousIsRedirectedToLogin() => browser.RunAsync(async page =>
    {
        var secure = new SecurePage(page);

        await secure.OpenAsync();

        Assert.Equal("/login", secure.CurrentPath);
    });
}
