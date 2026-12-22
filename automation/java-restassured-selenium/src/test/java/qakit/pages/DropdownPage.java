package qakit.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.Select;
import qakit.config.TestEnv;
import qakit.support.Waits;

/** Page object de /dropdown. */
public final class DropdownPage {

    private static final By DROPDOWN = By.id("dropdown");

    private final WebDriver driver;

    public DropdownPage(WebDriver driver) {
        this.driver = driver;
    }

    public DropdownPage open() {
        driver.get(TestEnv.uiBaseUrl() + "/dropdown");
        Waits.on(driver).until(ExpectedConditions.visibilityOfElementLocated(DROPDOWN));
        return this;
    }

    public void select(String label) {
        new Select(driver.findElement(DROPDOWN)).selectByVisibleText(label);
    }

    /** Valor seleccionado, esperando (hasta 15 s) a que sea el esperado. */
    public String selectedValue(String expected) {
        return Waits.eventually(driver, d -> d.findElement(DROPDOWN).getDomProperty("value"), expected);
    }
}
