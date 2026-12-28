package qakit.posts;

import java.net.URI;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/posts")
public class PostsController {
    private final PostStore store;
    private final TokenValidator tokens;

    public PostsController(PostStore store, TokenValidator tokens) {
        this.store = store;
        this.tokens = tokens;
    }

    @PostMapping
    public ResponseEntity<Object> create(@RequestHeader(value = "Authorization", required = false) String auth,
                                         @RequestBody Posts.NewPost post) {
        String token = auth != null && auth.regionMatches(true, 0, "Bearer ", 0, 7) ? auth.substring(7).trim() : "";
        if (!tokens.isValid(token)) return ResponseEntity.status(401).body(Map.of("error", "falta un token válido"));
        List<String> details = Posts.errors(post);
        if (!details.isEmpty()) return ResponseEntity.badRequest().body(Map.of("error", "datos inválidos", "details", details));
        Posts.Post created = store.add(post);
        return ResponseEntity.created(URI.create("/api/posts/" + created.id())).body(created);
    }

    @GetMapping("/{id}")
    public ResponseEntity<Object> get(@PathVariable int id) {
        return store.get(id).<ResponseEntity<Object>>map(ResponseEntity::ok)
            .orElseGet(() -> ResponseEntity.status(404).body(Map.of("error", "no existe")));
    }
}
