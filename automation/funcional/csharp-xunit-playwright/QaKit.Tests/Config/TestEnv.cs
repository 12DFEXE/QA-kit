using System.Text.RegularExpressions;

namespace QaKit.Tests.Config;

/// <summary>
/// Configuración por entorno. Prioridad (gana el primero con valor):
///   1. variables de entorno reales (CI, terminal)
///   2. archivo .env.&lt;TEST_ENV&gt; en la raíz del stack (p. ej. .env.qa)
///   3. archivo .env en la raíz del stack
///   4. valores por defecto (demo-app local)
/// Los .env no se suben a git (ver .env.example). Nunca escribir credenciales en el código.
/// </summary>
public static partial class TestEnv
{
    /// <summary>Carpeta del stack (la que contiene QaKit.Tests/).</summary>
    public static string StackRoot { get; } = ResolveStackRoot();

    public static string Name { get; } = Environment.GetEnvironmentVariable("TEST_ENV") is { Length: > 0 } e ? e : "local";

    private static readonly Dictionary<string, string> FileVars = LoadFiles();

    public static string UiBaseUrl => Get("UI_BASE_URL", "http://localhost:3000");
    public static string ApiBaseUrl => Get("API_BASE_URL", "http://localhost:3000");
    public static bool Headless => !string.Equals(Get("HEADLESS", "true"), "false", StringComparison.OrdinalIgnoreCase);

    /// <summary>Usuario de prueba. Falla con un mensaje claro si no está configurado.</summary>
    public static (string Username, string Password) Credentials()
    {
        var user = Get("QA_USER", "");
        var password = Get("QA_PASSWORD", "");
        if (user.Length == 0 || password.Length == 0)
            throw new InvalidOperationException(
                $"Faltan QA_USER y QA_PASSWORD para el entorno \"{Name}\" (variables de entorno o .env; ver .env.example).");
        return (user, password);
    }

    private static string Get(string name, string fallback) =>
        Environment.GetEnvironmentVariable(name) is { Length: > 0 } value ? value
        : FileVars.TryGetValue(name, out var fromFile) && fromFile.Length > 0 ? fromFile
        : fallback;

    private static Dictionary<string, string> LoadFiles()
    {
        var vars = new Dictionary<string, string>();
        foreach (var file in new[] { ".env", $".env.{Name}" })
        {
            var path = Path.Combine(StackRoot, file);
            if (!File.Exists(path)) continue;
            foreach (var line in File.ReadAllLines(path))
            {
                var m = EnvLine().Match(line);
                if (m.Success) vars[m.Groups[1].Value] = m.Groups[2].Value.Trim().Trim('"', '\'');
            }
        }
        return vars;
    }

    private static string ResolveStackRoot()
    {
        // bin/Debug/net10.0 → subir hasta la carpeta del .csproj; la raíz del stack es su padre
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && dir.GetFiles("*.csproj").Length == 0) dir = dir.Parent;
        return dir?.Parent?.FullName ?? AppContext.BaseDirectory;
    }

    [GeneratedRegex(@"^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$")]
    private static partial Regex EnvLine();
}
