using QaKit.Tests.Support;

namespace QaKit.Tests.Guard;

/// <summary>Falla si algún test rompe la regla del kit (un ID y una capa por escenario).</summary>
public sealed class QaRuleTests
{
    [Fact(DisplayName = "Regla del kit: cada test tiene un ID @US<n>-S<nn> y una sola capa")]
    [Trait(Layer.Name, "guard")]
    public void EveryTestHasOneIdAndOneLayer()
    {
        var violations = QaRule.Violations(typeof(QaRuleTests).Assembly);
        Assert.True(violations.Count == 0, "Regla del kit QA:\n - " + string.Join("\n - ", violations));
    }
}
