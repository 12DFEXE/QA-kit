package qakit.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.Select;
import qakit.config.TestEnv;

/** Page object de /dropdown. */
public final class DropdownPage {

    private static final By DROPDOWN = By.id("dropdown");

    private final WebDriver driver;

    public DropdownPage(WebDriver driver) {
        this.driver = driver;
    }

    public DropdownPage open() {
        driver.get(TestEnv.uiBaseUrl() + "/dropdown");
        return this;
    }

    public void select(String label) {
        dropdown().selectByVisibleText(label);
    }

    public String selectedValue() {
        return dropdown().getFirstSelectedOption().getAttribute("value");
    }

    private Select dropdown() {
        return new Select(driver.findElement(DROPDOWN));
    }
}
