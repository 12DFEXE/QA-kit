using System.Text.RegularExpressions;

namespace QaKit.Tests.Support;

/// <summary>Carpeta de evidencia de fallos: &lt;raíz del stack&gt;/reports/evidence/&lt;test&gt;/ (o EVIDENCE_DIR).</summary>
public static partial class Evidence
{
    public static string Root { get; } = ResolveRoot();

    public static string DirFor(string testName)
    {
        var dir = Path.Combine(Root, Unsafe().Replace(testName, "_"));
        Directory.CreateDirectory(dir);
        return dir;
    }

    private static string ResolveRoot()
    {
        if (Environment.GetEnvironmentVariable("EVIDENCE_DIR") is { Length: > 0 } custom) return custom;
        // bin/Debug/net10.0 → subir hasta la carpeta del .csproj y usar ../reports/evidence
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && dir.GetFiles("*.csproj").Length == 0) dir = dir.Parent;
        var stackRoot = dir?.Parent?.FullName ?? AppContext.BaseDirectory;
        return Path.Combine(stackRoot, "reports", "evidence");
    }

    [GeneratedRegex(@"[^\w\-]+")]
    private static partial Regex Unsafe();
}
