package qakit.posts;

import java.util.ArrayList;
import java.util.List;

/** Modelo y validación del alta de posts. */
public final class Posts {
    private Posts() {}

    public record NewPost(Integer userId, String title, String body) {}

    public record Post(int id, int userId, String title, String body) {}

    public static List<String> errors(NewPost p) {
        List<String> errors = new ArrayList<>();
        if (p.userId() == null || p.userId() < 1) errors.add("userId debe ser un entero positivo");
        if (p.title() == null || p.title().isBlank()) errors.add("title es obligatorio");
        if (p.body() == null) errors.add("body debe ser texto");
        return errors;
    }
}
