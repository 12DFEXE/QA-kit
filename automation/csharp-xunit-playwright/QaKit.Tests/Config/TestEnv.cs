namespace QaKit.Tests.Config;

/// <summary>
/// Configuración por variables de entorno. Nunca escribir credenciales acá:
/// los secretos se pasan por el entorno (o por el gestor de secretos del CI).
/// </summary>
public static class TestEnv
{
    public static string UiBaseUrl => Get("UI_BASE_URL", "https://the-internet.herokuapp.com");
    public static string ApiBaseUrl => Get("API_BASE_URL", "https://jsonplaceholder.typicode.com");
    public static bool Headless => !string.Equals(Get("HEADLESS", "true"), "false", StringComparison.OrdinalIgnoreCase);

    private static string Get(string name, string fallback) =>
        Environment.GetEnvironmentVariable(name) is { Length: > 0 } value ? value : fallback;
}
