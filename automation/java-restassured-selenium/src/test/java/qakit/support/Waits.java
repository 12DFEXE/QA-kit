package qakit.support;

import java.time.Duration;
import java.util.function.Function;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.WebDriverWait;

/** Esperas explícitas. Un elemento que no aparece en 15 s es una falla, no una espera. */
public final class Waits {

    public static final Duration DEFAULT = Duration.ofSeconds(15);

    private Waits() {}

    public static WebDriverWait on(WebDriver driver) {
        return new WebDriverWait(driver, DEFAULT);
    }

    /**
     * Espera hasta que el valor sea el esperado y devuelve el último valor leído.
     * No lanza excepción por timeout: así el assert del test muestra esperado vs. obtenido.
     */
    public static <T> T eventually(WebDriver driver, Function<WebDriver, T> read, T expected) {
        try {
            on(driver).until(d -> expected.equals(read.apply(d)));
        } catch (org.openqa.selenium.TimeoutException ignored) {
            // el assert del test reporta la diferencia
        }
        return read.apply(driver);
    }
}
