package qakit.data;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import qakit.api.PostsClient;
import qakit.api.PostsClient.NewPost;
import qakit.api.PostsClient.Post;

/**
 * Datos de prueba de posts: los crea por API (precondición del test) y borra todo lo creado
 * o registrado al final, pase o falle el test (llamar a {@link #cleanup()} en {@code @AfterEach}).
 */
public final class PostData {

    private final PostsClient posts;
    private final List<Integer> created = new ArrayList<>();

    public PostData(PostsClient posts) {
        this.posts = posts;
    }

    /** Sufijo único por llamada: evita choques entre tests en paralelo y corridas repetidas. */
    public static String uniqueSuffix() {
        return Long.toString(System.currentTimeMillis(), 36) + "-" + UUID.randomUUID().toString().substring(0, 6);
    }

    /** Builder de un post válido con datos únicos. */
    public static NewPost newPost() {
        return new NewPost(1, "qa-kit " + uniqueSuffix(), "post de prueba del kit");
    }

    /** Crea un post por API y lo registra para borrarlo al final. */
    public Post create() {
        Post post = posts.create(newPost()).then().statusCode(201).extract().as(Post.class);
        created.add(post.id());
        return post;
    }

    /** Registra un post que creó el propio test, para borrarlo al final. */
    public void track(int id) {
        created.add(id);
    }

    public void cleanup() {
        for (int id : created) {
            int status = posts.delete(id).statusCode();
            if (status != 204 && status != 404) {
                System.err.println("No se pudo borrar el post " + id + ": " + status);
            }
        }
        created.clear();
    }
}
