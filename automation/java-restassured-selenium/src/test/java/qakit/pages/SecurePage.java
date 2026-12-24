package qakit.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.Cookie;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import qakit.api.ApiSession;
import qakit.config.TestEnv;
import qakit.support.Waits;

/** Page object de /secure (requiere sesión). */
public final class SecurePage {

    private static final By WELCOME = By.id("welcome");

    private final WebDriver driver;

    public SecurePage(WebDriver driver) {
        this.driver = driver;
    }

    /**
     * Abre el área privada con la sesión del usuario de prueba (login por API, una vez por corrida),
     * sin pasar por la pantalla de login. Selenium solo acepta cookies del dominio abierto: primero
     * se abre la raíz del sitio.
     */
    public SecurePage openLoggedIn() {
        driver.get(TestEnv.uiBaseUrl() + "/");
        driver.manage().addCookie(new Cookie.Builder("sid", ApiSession.sessionCookie()).path("/").isHttpOnly(true).build());
        driver.get(TestEnv.uiBaseUrl() + "/secure");
        Waits.on(driver).until(ExpectedConditions.visibilityOfElementLocated(WELCOME));
        return this;
    }

    /** Abre el área privada sin sesión (el navegador no tiene cookies). */
    public SecurePage openAnonymous() {
        driver.get(TestEnv.uiBaseUrl() + "/secure");
        return this;
    }

    public String currentPath() {
        return java.net.URI.create(driver.getCurrentUrl()).getPath();
    }

    public String welcomeText() {
        return driver.findElement(WELCOME).getText();
    }
}
