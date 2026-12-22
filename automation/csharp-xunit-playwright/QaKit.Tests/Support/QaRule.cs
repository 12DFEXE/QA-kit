using System.Reflection;
using System.Text.RegularExpressions;

namespace QaKit.Tests.Support;

/// <summary>
/// Regla del kit sobre los tests de QaKit.Tests.Tests.*:
///  - exactamente un Trait Scenario con formato US&lt;n&gt;-S&lt;nn&gt;, y el DisplayName empieza con "@" + ese ID
///  - exactamente un Trait Layer (unit, api o e2e) y coincide con la carpeta (Tests/Api, Tests/E2E, Tests/Unit)
/// La verifica Guard/QaRuleTests en cada corrida completa.
/// </summary>
public static partial class QaRule
{
    private const string TestsNamespace = "QaKit.Tests.Tests.";
    private static readonly string[] Layers = [Layer.Unit, Layer.Api, Layer.E2E];

    public static IReadOnlyList<string> Violations(Assembly assembly)
    {
        var errors = new List<string>();
        var tests = assembly.GetTypes()
            .Where(t => t.Namespace?.StartsWith(TestsNamespace, StringComparison.Ordinal) == true)
            .SelectMany(t => t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly)
                .Select(m => (Type: t, Method: m, Fact: m.GetCustomAttribute<FactAttribute>())))
            .Where(x => x.Fact is not null);

        foreach (var (type, method, fact) in tests)
        {
            var where = $"{type.Name}.{method.Name}";
            var traits = Traits(type).Concat(Traits(method)).ToList();
            var ids = traits.Where(t => t.Name == Scenario.Name).Select(t => t.Value).ToList();
            var layers = traits.Where(t => t.Name == Layer.Name).Select(t => t.Value).ToList();

            if (ids.Count != 1 || !IdFormat().IsMatch(ids[0]))
                errors.Add($"{where}: debe tener un único Trait Scenario US<n>-S<nn> (tiene: {string.Join(", ", ids)})");
            else if (fact!.DisplayName is not { } name || !name.StartsWith($"@{ids[0]} ", StringComparison.Ordinal))
                errors.Add($"{where}: el DisplayName debe empezar con \"@{ids[0]} \"");

            if (layers.Count != 1 || !Layers.Contains(layers[0]))
                errors.Add($"{where}: debe tener un único Trait Layer de {string.Join("/", Layers)} (tiene: {string.Join(", ", layers)})");
            else
            {
                var folder = type.Namespace![TestsNamespace.Length..].Split('.')[0].ToLowerInvariant();
                if (Layers.Contains(folder) && folder != layers[0])
                    errors.Add($"{where}: la capa {layers[0]} no coincide con la carpeta Tests/{folder}");
            }
        }
        return errors;
    }

    private static IEnumerable<(string Name, string Value)> Traits(MemberInfo member) =>
        member.GetCustomAttributesData()
            .Where(a => a.AttributeType == typeof(TraitAttribute))
            .Select(a => ((string)a.ConstructorArguments[0].Value!, (string)a.ConstructorArguments[1].Value!));

    [GeneratedRegex(@"^US\d+-S\d{2,}$")]
    private static partial Regex IdFormat();
}
