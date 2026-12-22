using System.Text.RegularExpressions;
using QaKit.Tests.Config;

namespace QaKit.Tests.Support;

/// <summary>Carpeta de evidencia de fallos: &lt;raíz del stack&gt;/reports/evidence/&lt;test&gt;/ (o EVIDENCE_DIR).</summary>
public static partial class Evidence
{
    public static string Root { get; } =
        Environment.GetEnvironmentVariable("EVIDENCE_DIR") is { Length: > 0 } custom
            ? custom
            : Path.Combine(TestEnv.StackRoot, "reports", "evidence");

    public static string DirFor(string testName)
    {
        var dir = Path.Combine(Root, Unsafe().Replace(testName, "_"));
        Directory.CreateDirectory(dir);
        return dir;
    }

    [GeneratedRegex(@"[^\w\-]+")]
    private static partial Regex Unsafe();
}
