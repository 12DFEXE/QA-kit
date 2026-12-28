namespace QaKit.Tests.Support;

/// <summary>
/// Nombres de Trait usados en todos los tests:
///   [Trait(Layer.Name, Layer.Api)]       → capa definida en la Test Strategy
///   [Trait(Scenario.Name, "US1-S01")]    → ID del escenario (@US1-S01)
/// Filtrar: dotnet test --filter "Layer=api"  ó  --filter "Scenario=US1-S01"
/// </summary>
public static class Layer
{
    public const string Name = "Layer";
    public const string Unit = "unit";
    public const string Api = "api";
    public const string E2E = "e2e";
}

public static class Scenario
{
    public const string Name = "Scenario";
}
