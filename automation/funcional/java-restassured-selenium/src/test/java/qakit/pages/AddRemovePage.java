package qakit.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import qakit.config.TestEnv;
import qakit.support.Waits;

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
        Waits.on(driver).until(ExpectedConditions.elementToBeClickable(ADD_BUTTON));
        return this;
    }

    public void addElement() {
        Waits.on(driver).until(ExpectedConditions.elementToBeClickable(ADD_BUTTON)).click();
    }

    public void deleteFirst() {
        Waits.on(driver).until(ExpectedConditions.elementToBeClickable(DELETE_BUTTONS)).click();
    }

    /** Cantidad de botones "Delete", esperando (hasta 15 s) a que sea la esperada. */
    public int deleteButtonCount(int expected) {
        return Waits.eventually(driver, d -> d.findElements(DELETE_BUTTONS).size(), expected);
    }
}
