package qakit.tests.e2e;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.pages.AddRemovePage;
import qakit.pages.DropdownPage;
import qakit.support.BaseE2ETest;

@Tag("e2e")
@DisplayName("US1 · UI de elementos")
class ElementsTest extends BaseE2ETest {

    @Test
    @Tag("US1-S03")
    @DisplayName("@US1-S03 agregar y borrar un elemento")
    void addAndRemoveElement() {
        AddRemovePage page = new AddRemovePage(driver).open();

        page.addElement();
        assertEquals(1, page.deleteButtons().size());

        page.deleteFirst();
        assertEquals(0, page.deleteButtons().size());
    }

    @Test
    @Tag("US1-S04")
    @DisplayName("@US1-S04 elegir una opción del dropdown la deja seleccionada")
    void selectDropdownOption() {
        DropdownPage page = new DropdownPage(driver).open();

        page.select("Option 2");

        assertEquals("2", page.selectedValue());
    }
}
