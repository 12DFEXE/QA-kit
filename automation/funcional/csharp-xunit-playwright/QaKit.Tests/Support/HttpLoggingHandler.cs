using System.Text.RegularExpressions;
using Xunit.Abstractions;

namespace QaKit.Tests.Support;

/// <summary>
/// Escribe cada request y response en la salida del test (visible en el resultado y en el .trx).
/// Oculta credenciales: headers Authorization/Cookie y campos JSON como password o token.
/// </summary>
public sealed partial class HttpLoggingHandler(ITestOutputHelper output) : DelegatingHandler(new HttpClientHandler())
{
    private const int MaxBody = 2000;
    private static readonly string[] Sensitive = ["Authorization", "Cookie", "Set-Cookie", "X-Api-Key"];

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        var reqBody = request.Content is null ? "" : await request.Content.ReadAsStringAsync(ct);
        output.WriteLine($"→ {request.Method} {request.RequestUri}{Headers(request.Headers)}{Body(reqBody)}");

        var response = await base.SendAsync(request, ct);

        var resBody = await response.Content.ReadAsStringAsync(ct);
        output.WriteLine($"← {(int)response.StatusCode} {response.ReasonPhrase}{Headers(response.Headers)}{Body(resBody)}");
        return response;
    }

    private static string Headers(System.Net.Http.Headers.HttpHeaders headers) =>
        string.Concat(headers.Select(h => $"\n   {h.Key}: {(Sensitive.Contains(h.Key, StringComparer.OrdinalIgnoreCase) ? "***" : string.Join(",", h.Value))}"));

    private static string Body(string body)
    {
        if (body.Length == 0) return "";
        body = SecretField().Replace(body, "\"$1\":\"***\"");
        return "\n   " + (body.Length > MaxBody ? body[..MaxBody] + "…(truncado)" : body);
    }

    [GeneratedRegex("\"(password|token|access_token|refresh_token|secret)\"\\s*:\\s*\"[^\"]*\"", RegexOptions.IgnoreCase)]
    private static partial Regex SecretField();
}
