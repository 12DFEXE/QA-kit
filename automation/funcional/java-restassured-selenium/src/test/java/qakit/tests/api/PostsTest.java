package qakit.tests.api;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.restassured.response.Response;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.api.PostsClient;
import qakit.api.PostsClient.NewPost;
import qakit.api.PostsClient.Post;
import qakit.data.PostData;
import qakit.support.Contract;

@Tag("api")
@DisplayName("US1 · API de posts")
class PostsTest {

    private final PostsClient posts = new PostsClient();
    private final PostData data = new PostData(posts);

    @AfterEach
    void cleanup() {
        data.cleanup();
    }

    @Test
    @Tag("US1-S01")
    @DisplayName("@US1-S01 obtener un post existente devuelve el recurso completo")
    void getExistingPost() {
        Post existente = data.create();

        Response response = posts.get(existente.id());

        response.then().statusCode(200);
        Contract.assertValid("post", response.asString());
        assertEquals(existente, response.as(Post.class));
    }

    @Test
    @Tag("US1-S02")
    @DisplayName("@US1-S02 crear un post devuelve 201 con los datos enviados")
    void createPost() {
        NewPost nuevo = PostData.newPost();

        Response response = posts.create(nuevo);

        response.then().statusCode(201);
        Post creado = response.as(Post.class);
        data.track(creado.id());
        Contract.assertValid("post", response.asString());
        assertEquals(nuevo, new NewPost(creado.userId(), creado.title(), creado.body()));
    }

    @Test
    @Tag("US1-S05")
    @DisplayName("@US1-S05 crear un post sin token devuelve 401")
    void createPostWithoutToken() {
        PostsClient.anonymous().create(PostData.newPost())
            .then()
            .statusCode(401);
    }

    @Test
    @Tag("US1-S09")
    @DisplayName("@US1-S09 crear un post con un token inválido devuelve 401")
    void createPostWithInvalidToken() {
        PostsClient.withToken("token-invalido-qa-kit").create(PostData.newPost())
            .then()
            .statusCode(401);
    }
}
