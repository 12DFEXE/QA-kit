package qakit.api;

import static io.restassured.RestAssured.given;

import io.restassured.http.ContentType;
import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;
import qakit.config.TestEnv;

/** Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este. */
public final class PostsClient {

    public record NewPost(int userId, String title, String body) {}

    private RequestSpecification spec() {
        return given().baseUri(TestEnv.apiBaseUrl()).contentType(ContentType.JSON);
    }

    public Response get(int id) {
        return spec().get("/posts/{id}", id);
    }

    public Response create(NewPost post) {
        return spec().body(post).post("/posts");
    }
}
