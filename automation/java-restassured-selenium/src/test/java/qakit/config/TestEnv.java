package qakit.config;

/**
 * Configuración por variables de entorno. Nunca escribir credenciales acá:
 * los secretos se pasan por el entorno (o por el gestor de secretos del CI).
 */
public final class TestEnv {

    private TestEnv() {}

    public static String uiBaseUrl() {
        return get("UI_BASE_URL", "https://the-internet.herokuapp.com");
    }

    public static String apiBaseUrl() {
        return get("API_BASE_URL", "https://jsonplaceholder.typicode.com");
    }

    public static boolean headless() {
        return !"false".equalsIgnoreCase(get("HEADLESS", "true"));
    }

    private static String get(String name, String fallback) {
        String value = System.getenv(name);
        return value == null || value.isBlank() ? fallback : value;
    }
}
