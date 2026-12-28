package qakit.api;

import io.restassured.response.Response;
import qakit.config.TestEnv;

/**
 * Sesión del usuario de prueba: se ingresa UNA vez por corrida y se reutiliza.
 * token() para la API (Bearer) y sessionCookie() para la UI (cookie sid).
 */
public final class ApiSession {

    private static Response login;

    private ApiSession() {}

    private static synchronized Response login() {
        if (login == null) {
            login = AuthClient.loginQuietly(TestEnv.credentials());
        }
        return login;
    }

    public static String token() {
        return login().jsonPath().getString("token");
    }

    public static String sessionCookie() {
        return login().getCookie("sid");
    }
}
