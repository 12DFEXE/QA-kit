package qakit.config;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Configuración por entorno. Prioridad (gana el primero con valor):
 *   1. variables de entorno reales (CI, terminal)
 *   2. archivo .env.&lt;TEST_ENV&gt; en la raíz del stack (p. ej. .env.qa)
 *   3. archivo .env en la raíz del stack
 *   4. valores por defecto (demo-app local)
 * Los .env no se suben a git (ver .env.example). Nunca escribir credenciales en el código.
 */
public final class TestEnv {

    public record Credentials(String username, String password) {
        @Override
        public String toString() {
            return "Credentials[username=" + username + ", password=***]";
        }
    }

    private static final Pattern LINE = Pattern.compile("^\\s*(?:export\\s+)?([A-Z][A-Z0-9_]*)\\s*=\\s*(.*?)\\s*$");
    private static final String NAME = envOr("TEST_ENV", "local");
    private static final Map<String, String> FILE_VARS = loadFiles();

    private TestEnv() {}

    public static String name() {
        return NAME;
    }

    public static String uiBaseUrl() {
        return get("UI_BASE_URL", "http://localhost:3000");
    }

    public static String apiBaseUrl() {
        return get("API_BASE_URL", "http://localhost:3000");
    }

    public static boolean headless() {
        return !"false".equalsIgnoreCase(get("HEADLESS", "true"));
    }

    /** Usuario de prueba. Falla con un mensaje claro si no está configurado. */
    public static Credentials credentials() {
        String user = get("QA_USER", "");
        String password = get("QA_PASSWORD", "");
        if (user.isEmpty() || password.isEmpty()) {
            throw new IllegalStateException("Faltan QA_USER y QA_PASSWORD para el entorno \"" + NAME
                    + "\" (variables de entorno o .env; ver .env.example).");
        }
        return new Credentials(user, password);
    }

    private static String get(String name, String fallback) {
        String fromEnv = System.getenv(name);
        if (fromEnv != null && !fromEnv.isBlank()) {
            return fromEnv;
        }
        String fromFile = FILE_VARS.get(name);
        return fromFile != null && !fromFile.isBlank() ? fromFile : fallback;
    }

    private static String envOr(String name, String fallback) {
        String value = System.getenv(name);
        return value == null || value.isBlank() ? fallback : value;
    }

    private static Map<String, String> loadFiles() {
        Map<String, String> vars = new HashMap<>();
        for (String file : new String[] {".env", ".env." + NAME}) {
            Path path = Path.of(file); // Maven corre los tests desde la raíz del stack
            if (!Files.isRegularFile(path)) {
                continue;
            }
            try {
                for (String line : Files.readAllLines(path, StandardCharsets.UTF_8)) {
                    Matcher m = LINE.matcher(line);
                    if (m.matches()) {
                        vars.put(m.group(1), m.group(2).replaceAll("^(['\"])(.*)\\1$", "$2"));
                    }
                }
            } catch (IOException e) {
                throw new IllegalStateException("No se pudo leer " + path, e);
            }
        }
        return vars;
    }
}
