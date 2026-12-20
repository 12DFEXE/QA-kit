package qakit.support;

import java.time.Duration;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import qakit.config.TestEnv;

/** Un navegador nuevo por test. Selenium Manager resuelve el driver de Chrome solo. */
public abstract class BaseE2ETest {

    protected WebDriver driver;

    @BeforeEach
    void startBrowser() {
        ChromeOptions options = new ChromeOptions();
        if (TestEnv.headless()) {
            options.addArguments("--headless=new");
        }
        options.addArguments("--window-size=1280,800");
        if (System.getenv("CI") != null) {
            // Contenedores Linux de CI: sin sandbox y sin depender de /dev/shm chico
            options.addArguments("--no-sandbox", "--disable-dev-shm-usage");
        }
        driver = new ChromeDriver(options);
        driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(5));
    }

    @AfterEach
    void stopBrowser() {
        if (driver != null) {
            driver.quit();
        }
    }
}
