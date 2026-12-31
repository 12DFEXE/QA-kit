package qakit.tests.api;

import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.restassured.response.Response;
import java.util.List;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import qakit.api.PostsClient;
import qakit.api.PostsClient.Post;
import qakit.data.PostData;
import qakit.support.Contract;

@Tag("api")
@DisplayName("US3 · Gestión de posts por API")
class PostsManagementTest {

    /** Un ID que la API no asignó nunca. */
    private static final int MISSING_ID = 999_999_999;

    private final PostsClient posts = new PostsClient();
    private final PostData data = new PostData(posts);

    @AfterEach
    void cleanup() {
        data.cleanup();
    }

    @Test
    @Tag("US3-S01")
    @DisplayName("@US3-S01 consultar un post que no existe devuelve 404 con el formato de error")
    void getMissingPost() {
        Response response = posts.get(MISSING_ID);

        response.then().statusCode(404);
        Contract.assertValid("error", response.asString());
    }

    @Test
    @Tag("US3-S02")
    @DisplayName("@US3-S02 listar los posts incluye el creado y cada uno cumple el contrato")
    void listPosts() {
        Post creado = data.create();

        Response response = posts.list();

        response.then().statusCode(200);
        JsonNode json = readTree(response.asString());
        assertTrue(json.isArray(), "la respuesta no es una lista");
        json.forEach(post -> Contract.assertValid("post", post.toString()));
        List<Post> lista = List.of(response.as(Post[].class));
        assertTrue(lista.contains(creado), "la lista no incluye el post creado");
    }

    @Test
    @Tag("US3-S03")
    @DisplayName("@US3-S03 borrar un post devuelve 204 y después ya no existe")
    void deletePost() {
        Post creado = data.create();

        posts.delete(creado.id()).then().statusCode(204);

        posts.get(creado.id()).then().statusCode(404);
    }

    @Test
    @Tag("US3-S04")
    @DisplayName("@US3-S04 borrar un post sin token devuelve 401 y el post sigue existiendo")
    void deletePostWithoutToken() {
        Post creado = data.create();

        Response response = PostsClient.anonymous().delete(creado.id());

        response.then().statusCode(401);
        Contract.assertValid("error", response.asString());
        posts.get(creado.id()).then().statusCode(200);
    }

    @Test
    @Tag("US3-S05")
    @DisplayName("@US3-S05 borrar un post que no existe devuelve 404")
    void deleteMissingPost() {
        Response response = posts.delete(MISSING_ID);

        response.then().statusCode(404);
        Contract.assertValid("error", response.asString());
    }

    private static JsonNode readTree(String body) {
        try {
            return new ObjectMapper().readTree(body);
        } catch (JsonProcessingException e) {
            throw new AssertionError("la respuesta no es JSON: " + e.getMessage(), e);
        }
    }
}
