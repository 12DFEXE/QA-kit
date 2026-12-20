using Microsoft.Playwright;

namespace QaKit.Tests.Pages;

/// <summary>Page object de /add_remove_elements/.</summary>
public sealed class AddRemovePage(IPage page)
{
    public ILocator AddButton => page.GetByRole(AriaRole.Button, new() { Name = "Add Element" });
    public ILocator DeleteButtons => page.Locator("#elements").GetByRole(AriaRole.Button, new() { Name = "Delete" });

    public Task OpenAsync() => page.GotoAsync("/add_remove_elements/");

    public Task AddElementAsync() => AddButton.ClickAsync();

    public Task DeleteFirstAsync() => DeleteButtons.First.ClickAsync();
}
