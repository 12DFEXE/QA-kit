using Microsoft.Playwright;

namespace QaKit.Tests.Pages;

/// <summary>Page object de /secure (requiere sesión).</summary>
public sealed class SecurePage(IPage page)
{
    public ILocator Welcome => page.Locator("#welcome");

    public Task OpenAsync() => page.GotoAsync("/secure");

    public string CurrentPath => new Uri(page.Url).AbsolutePath;
}
