package qakit.tests.api;

import static org.hamcrest.Matchers.emptyOrNullString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.instanceOf;
import static org.hamcrest.Matchers.not;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.api.PostsClient;
import qakit.api.PostsClient.NewPost;

@Tag("api")
@DisplayName("US1 · API de posts")
class PostsTest {

    private final PostsClient posts = new PostsClient();

    @Test
    @Tag("US1-S01")
    @DisplayName("@US1-S01 obtener un post existente devuelve el recurso completo")
    void getExistingPost() {
        posts.get(1)
            .then()
            .statusCode(200)
            .body("id", equalTo(1))
            .body("userId", instanceOf(Integer.class))
            .body("title", not(emptyOrNullString()))
            .body("body", not(emptyOrNullString()));
    }

    @Test
    @Tag("US1-S02")
    @DisplayName("@US1-S02 crear un post devuelve 201 con los datos enviados")
    void createPost() {
        NewPost nuevo = new NewPost(1, "qa-kit", "post de prueba");

        posts.create(nuevo)
            .then()
            .statusCode(201)
            .body("userId", equalTo(nuevo.userId()))
            .body("title", equalTo(nuevo.title()))
            .body("body", equalTo(nuevo.body()))
            .body("id", greaterThan(0));
    }

    @Test
    @Tag("US1-S05")
    @DisplayName("@US1-S05 crear un post sin token devuelve 401")
    void createPostWithoutToken() {
        PostsClient.anonymous().create(new NewPost(1, "sin token", "-"))
            .then()
            .statusCode(401);
    }
}
