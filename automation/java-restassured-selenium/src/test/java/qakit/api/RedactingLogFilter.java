package qakit.api;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.restassured.filter.Filter;
import io.restassured.filter.FilterContext;
import io.restassured.http.Headers;
import io.restassured.response.Response;
import io.restassured.specification.FilterableRequestSpecification;
import io.restassured.specification.FilterableResponseSpecification;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Registra cada request y response (Surefire lo guarda en target/surefire-reports/*-output.txt).
 * Oculta credenciales: headers Authorization/Cookie y campos JSON como password o token.
 */
public final class RedactingLogFilter implements Filter {

    private static final int MAX_BODY = 2000;
    private static final Set<String> SENSITIVE = Set.of("authorization", "cookie", "set-cookie", "x-api-key");
    private static final Pattern SECRET_FIELD =
            Pattern.compile("\"(password|token|access_token|refresh_token|secret)\"\\s*:\\s*\"[^\"]*\"", Pattern.CASE_INSENSITIVE);
    private static final ObjectMapper JSON = new ObjectMapper();

    @Override
    public Response filter(FilterableRequestSpecification req, FilterableResponseSpecification res, FilterContext ctx) {
        System.out.println("→ " + req.getMethod() + " " + req.getURI() + headers(req.getHeaders()) + body(bodyOf(req.getBody())));
        Response response = ctx.next(req, res);
        System.out.println("← " + response.getStatusLine() + headers(response.getHeaders()) + body(response.asString()));
        return response;
    }

    private static String bodyOf(Object body) {
        if (body == null || body instanceof String) {
            return (String) body;
        }
        try {
            return JSON.writeValueAsString(body); // nunca toString(): podría exponer campos sensibles
        } catch (JsonProcessingException e) {
            return "<body no serializable>";
        }
    }

    private static String headers(Headers headers) {
        StringBuilder out = new StringBuilder();
        headers.forEach(h -> out.append("\n   ").append(h.getName()).append(": ")
                .append(SENSITIVE.contains(h.getName().toLowerCase()) ? "***" : h.getValue()));
        return out.toString();
    }

    private static String body(String body) {
        if (body == null || body.isEmpty()) {
            return "";
        }
        String redacted = SECRET_FIELD.matcher(body).replaceAll("\"$1\":\"***\"");
        return "\n   " + (redacted.length() > MAX_BODY ? redacted.substring(0, MAX_BODY) + "…(truncado)" : redacted);
    }
}
