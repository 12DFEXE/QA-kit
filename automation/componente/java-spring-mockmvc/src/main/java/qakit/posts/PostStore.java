package qakit.posts;

import java.util.Optional;

/** Donde se guardan los posts. Un test de componente lo reemplaza por un doble. */
public interface PostStore {
    Posts.Post add(Posts.NewPost post);

    Optional<Posts.Post> get(int id);
}
