package qakit.api;

import static io.restassured.RestAssured.given;

import io.restassured.http.ContentType;
import io.restassured.response.Response;
import java.util.Map;
import qakit.config.TestEnv;
import qakit.config.TestEnv.Credentials;

/** Cliente de /api/auth (con log de request y response, credenciales ocultas). */
public final class AuthClient {

    public Response login(String username, String password) {
        return given().filter(new RedactingLogFilter())
                .baseUri(TestEnv.apiBaseUrl()).contentType(ContentType.JSON)
                .body(Map.of("username", username, "password", password))
                .post("/api/auth/login");
    }

    /** Ingresa sin registrar nada en el log y falla con un mensaje claro si no puede. */
    static Response loginQuietly(Credentials credentials) {
        Response response = given().baseUri(TestEnv.apiBaseUrl()).contentType(ContentType.JSON)
                .body(Map.of("username", credentials.username(), "password", credentials.password()))
                .post("/api/auth/login");
        if (response.statusCode() != 200) {
            throw new IllegalStateException("No se pudo iniciar sesión: " + response.statusCode());
        }
        return response;
    }
}
