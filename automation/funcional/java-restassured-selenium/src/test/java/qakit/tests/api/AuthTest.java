package qakit.tests.api;

import static org.hamcrest.Matchers.matchesPattern;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.api.AuthClient;
import qakit.config.TestEnv;
import qakit.config.TestEnv.Credentials;

@Tag("api")
@DisplayName("US2 · Acceso con usuario y clave")
class AuthTest {

    private final AuthClient auth = new AuthClient();

    @Test
    @Tag("US2-S01")
    @DisplayName("@US2-S01 ingresar con credenciales válidas devuelve un token")
    void loginWithValidCredentials() {
        Credentials credentials = TestEnv.credentials();

        auth.login(credentials.username(), credentials.password())
            .then()
            .statusCode(200)
            .body("token", matchesPattern("^\\S{16,}$"));
    }

    @Test
    @Tag("US2-S02")
    @DisplayName("@US2-S02 ingresar con una clave incorrecta devuelve 401")
    void loginWithWrongPassword() {
        auth.login(TestEnv.credentials().username(), "clave-incorrecta")
            .then()
            .statusCode(401);
    }
}
