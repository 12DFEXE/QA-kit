using Microsoft.Playwright;

namespace QaKit.Tests.Pages;

/// <summary>Page object de /dropdown.</summary>
public sealed class DropdownPage(IPage page)
{
    public ILocator Dropdown => page.Locator("#dropdown");

    public Task OpenAsync() => page.GotoAsync("/dropdown");

    public Task SelectAsync(string label) => Dropdown.SelectOptionAsync(new SelectOptionValue { Label = label });
}
