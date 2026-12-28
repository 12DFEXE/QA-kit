using System.Collections.Concurrent;
using System.Text.Json;
using Json.Schema;
using QaKit.Tests.Config;

namespace QaKit.Tests.Support;

/// <summary>
/// Valida respuestas contra los contratos compartidos (automation/funcional/contracts/&lt;nombre&gt;.schema.json, o CONTRACTS_DIR).
/// Uso: <c>Contract.AssertValid("post", json);</c> → si no cumple, el test falla listando cada violación.
/// </summary>
public static class Contract
{
    private static readonly string Dir =
        Environment.GetEnvironmentVariable("CONTRACTS_DIR") is { Length: > 0 } dir
            ? dir
            : Path.GetFullPath(Path.Combine(TestEnv.StackRoot, "..", "contracts"));

    private static readonly ConcurrentDictionary<string, Lazy<JsonSchema>> Cache = new();

    /// <summary>Falla el test con la lista completa de violaciones si <paramref name="data"/> no cumple el contrato.</summary>
    public static void AssertValid(string name, JsonElement data)
    {
        var errors = Errors(name, data);
        if (errors.Count > 0)
            Assert.Fail($"La respuesta no cumple el contrato \"{name}\":\n - {string.Join("\n - ", errors)}");
    }

    /// <summary>Violaciones del contrato (lista vacía = cumple).</summary>
    public static IReadOnlyList<string> Errors(string name, JsonElement data)
    {
        var schema = Cache.GetOrAdd(name, n => new Lazy<JsonSchema>(() => Load(n))).Value;
        var result = schema.Evaluate(data, new EvaluationOptions { OutputFormat = OutputFormat.List, IncludeApplicatorErrors = false });
        if (result.IsValid) return [];
        return new[] { result }.Concat(result.Details ?? [])
            .Where(r => r.Errors is { Count: > 0 })
            .SelectMany(r => r.Errors!.Select(e => $"{Location(r)}: {e.Value}"))
            .Distinct()
            .ToList();
    }

    private static string Location(EvaluationResults r) => r.InstanceLocation.ToString() is { Length: > 0 } p and not "#" ? p : "/";

    private static JsonSchema Load(string name)
    {
        var file = Path.Combine(Dir, $"{name}.schema.json");
        if (!File.Exists(file))
            throw new FileNotFoundException($"No existe el contrato \"{name}\" ({file}). Definí CONTRACTS_DIR si moviste la carpeta.");
        return JsonSchema.FromFile(file, new BuildOptions { SchemaRegistry = new SchemaRegistry() });
    }
}
