package qakit.posts;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/** Acepta el token configurado en posts.token (variable de entorno POSTS_TOKEN). Un test lo reemplaza por un doble. */
@Component
public class TokenValidator {
    private final String expected;

    public TokenValidator(@Value("${posts.token:}") String expected) {
        this.expected = expected;
    }

    public boolean isValid(String token) {
        return !expected.isEmpty() && expected.equals(token);
    }
}
