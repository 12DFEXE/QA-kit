package qakit.support;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.function.Supplier;
import org.junit.jupiter.api.extension.AfterTestExecutionCallback;
import org.junit.jupiter.api.extension.ExtensionContext;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebDriverException;

/**
 * Si el test falló, guarda captura y HTML de la página. Corre después del test y ANTES de
 * {@code @AfterEach}, mientras el navegador sigue abierto.
 */
public final class EvidenceOnFailure implements AfterTestExecutionCallback {

    private final Supplier<WebDriver> driver;

    public EvidenceOnFailure(Supplier<WebDriver> driver) {
        this.driver = driver;
    }

    @Override
    public void afterTestExecution(ExtensionContext context) throws IOException {
        WebDriver d = driver.get();
        if (context.getExecutionException().isEmpty() || d == null) {
            return;
        }
        String name = (context.getRequiredTestClass().getSimpleName() + "." + context.getRequiredTestMethod().getName())
                .replaceAll("[^\\w.\\-]+", "_");
        Path dir = evidenceRoot().resolve(name);
        Files.createDirectories(dir);
        try {
            byte[] png = ((TakesScreenshot) d).getScreenshotAs(OutputType.BYTES);
            Files.write(dir.resolve("screenshot.png"), png);
            Files.writeString(dir.resolve("page.html"), d.getPageSource(), StandardCharsets.UTF_8);
            Files.writeString(dir.resolve("url.txt"), d.getCurrentUrl(), StandardCharsets.UTF_8);
        } catch (WebDriverException e) {
            Files.writeString(dir.resolve("error.txt"), "No se pudo capturar evidencia: " + e.getMessage());
        }
    }

    private static Path evidenceRoot() {
        String custom = System.getenv("EVIDENCE_DIR");
        return custom == null || custom.isBlank() ? Path.of("target", "evidence") : Path.of(custom);
    }
}
