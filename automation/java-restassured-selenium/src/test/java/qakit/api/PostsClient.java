package qakit.api;

import static io.restassured.RestAssured.given;

import io.restassured.config.LogConfig;
import io.restassured.config.RestAssuredConfig;
import io.restassured.http.ContentType;
import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;
import qakit.config.TestEnv;

/** Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este. */
public final class PostsClient {

    public record NewPost(int userId, String title, String body) {}

    /** Si una validación del test falla, se imprimen request y response (con credenciales ocultas). */
    private static final RestAssuredConfig CONFIG = RestAssuredConfig.config().logConfig(
            LogConfig.logConfig()
                    .enableLoggingOfRequestAndResponseIfValidationFails()
                    .blacklistHeaders(java.util.List.of("Authorization", "Cookie", "Set-Cookie", "X-Api-Key")));

    private RequestSpecification spec() {
        return given().config(CONFIG).baseUri(TestEnv.apiBaseUrl()).contentType(ContentType.JSON);
    }

    public Response get(int id) {
        return spec().get("/posts/{id}", id);
    }

    public Response create(NewPost post) {
        return spec().body(post).post("/posts");
    }
}
