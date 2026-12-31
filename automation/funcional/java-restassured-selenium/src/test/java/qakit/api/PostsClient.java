package qakit.api;

import static io.restassured.RestAssured.given;

import io.restassured.http.ContentType;
import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;
import qakit.config.TestEnv;

/**
 * Cliente del recurso /api/posts. Los tests hablan con la API solo a través de clientes como este.
 * Con token envía Authorization: Bearer; sin token sirve para probar los 401.
 */
public final class PostsClient {

    public record Post(int id, int userId, String title, String body) {}

    public record NewPost(int userId, String title, String body) {}

    private final String token;

    /** Cliente autenticado con el token del usuario de prueba. */
    public PostsClient() {
        this(ApiSession.token());
    }

    private PostsClient(String token) {
        this.token = token;
    }

    /** Cliente con un token que el servidor no emitió, para probar el rechazo. */
    public static PostsClient withToken(String token) {
        return new PostsClient(token);
    }

    /** Cliente SIN token, para probar los 401. */
    public static PostsClient anonymous() {
        return new PostsClient(null);
    }

    private RequestSpecification spec() {
        RequestSpecification spec = given().filter(new RedactingLogFilter())
                .baseUri(TestEnv.apiBaseUrl()).contentType(ContentType.JSON);
        return token == null ? spec : spec.auth().oauth2(token);
    }

    public Response list() {
        return spec().get("/api/posts");
    }

    public Response get(int id) {
        return spec().get("/api/posts/{id}", id);
    }

    public Response create(NewPost post) {
        return spec().body(post).post("/api/posts");
    }

    public Response delete(int id) {
        return spec().delete("/api/posts/{id}", id);
    }
}
