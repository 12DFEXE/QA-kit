package qakit.posts;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.stereotype.Component;

@Component
public class MemoryPostStore implements PostStore {
    private final Map<Integer, Posts.Post> posts = new ConcurrentHashMap<>();
    private final AtomicInteger next = new AtomicInteger();

    @Override
    public Posts.Post add(Posts.NewPost p) {
        Posts.Post post = new Posts.Post(next.incrementAndGet(), p.userId(), p.title(), p.body());
        posts.put(post.id(), post);
        return post;
    }

    @Override
    public Optional<Posts.Post> get(int id) {
        return Optional.ofNullable(posts.get(id));
    }
}
