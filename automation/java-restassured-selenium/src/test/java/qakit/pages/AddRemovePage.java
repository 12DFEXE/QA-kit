package qakit.pages;

import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import qakit.config.TestEnv;

/** Page object de /add_remove_elements/. */
public final class AddRemovePage {

    private static final By ADD_BUTTON = By.xpath("//button[normalize-space()='Add Element']");
    private static final By DELETE_BUTTONS = By.cssSelector("#elements button");

    private final WebDriver driver;

    public AddRemovePage(WebDriver driver) {
        this.driver = driver;
    }

    public AddRemovePage open() {
        driver.get(TestEnv.uiBaseUrl() + "/add_remove_elements/");
        return this;
    }

    public void addElement() {
        driver.findElement(ADD_BUTTON).click();
    }

    public void deleteFirst() {
        deleteButtons().getFirst().click();
    }

    public List<WebElement> deleteButtons() {
        return driver.findElements(DELETE_BUTTONS);
    }
}
