using Microsoft.Playwright;
using QaKit.Tests.Pages;
using QaKit.Tests.Support;
using static Microsoft.Playwright.Assertions;

namespace QaKit.Tests.Tests.E2E;

/// <summary>US1 · UI de elementos</summary>
public sealed class ElementsTests(BrowserFixture browser) : IClassFixture<BrowserFixture>
{
    [Fact(DisplayName = "@US1-S03 agregar y borrar un elemento")]
    [Trait(Layer.Name, Layer.E2E), Trait(Scenario.Name, "US1-S03")]
    public async Task AddAndRemoveElement()
    {
        var page = await browser.NewPageAsync();
        var addRemove = new AddRemovePage(page);
        await addRemove.OpenAsync();

        await addRemove.AddElementAsync();
        await Expect(addRemove.DeleteButtons).ToHaveCountAsync(1);

        await addRemove.DeleteFirstAsync();
        await Expect(addRemove.DeleteButtons).ToHaveCountAsync(0);
    }

    [Fact(DisplayName = "@US1-S04 elegir una opción del dropdown la deja seleccionada")]
    [Trait(Layer.Name, Layer.E2E), Trait(Scenario.Name, "US1-S04")]
    public async Task SelectDropdownOption()
    {
        var page = await browser.NewPageAsync();
        var dropdown = new DropdownPage(page);
        await dropdown.OpenAsync();

        await dropdown.SelectAsync("Option 2");

        await Expect(dropdown.Dropdown).ToHaveValueAsync("2");
    }
}
