package qakit.tests.e2e;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.config.TestEnv;
import qakit.pages.SecurePage;
import qakit.support.BaseE2ETest;

@Tag("e2e")
@DisplayName("US2 · Área privada")
class SecureTest extends BaseE2ETest {

    @Test
    @Tag("US2-S03")
    @DisplayName("@US2-S03 un usuario que ingresó ve su nombre en el área privada")
    void loggedUserSeesSecureArea() {
        SecurePage page = new SecurePage(driver).openLoggedIn();

        assertEquals("Hola, " + TestEnv.credentials().username(), page.welcomeText());
    }

    @Test
    @Tag("US2-S04")
    @DisplayName("@US2-S04 sin sesión el área privada redirige al login")
    void anonymousIsRedirectedToLogin() {
        SecurePage page = new SecurePage(driver).openAnonymous();

        assertEquals("/login", page.currentPath());
    }
}
