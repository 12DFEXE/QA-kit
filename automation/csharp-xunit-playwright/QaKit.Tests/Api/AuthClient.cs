using System.Net.Http.Json;
using QaKit.Tests.Config;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Api;

public sealed record LoginRequest(string Username, string Password);

public sealed record LoginResponse(string Token);

/// <summary>Cliente de /api/auth (con log de request y response, credenciales ocultas).</summary>
public sealed class AuthClient(ITestOutputHelper output) : IDisposable
{
    private readonly HttpClient _http = new(new HttpLoggingHandler(output)) { BaseAddress = new Uri(TestEnv.ApiBaseUrl) };

    public Task<HttpResponseMessage> LoginAsync(string username, string password) =>
        _http.PostAsJsonAsync("/api/auth/login", new LoginRequest(username, password));

    public void Dispose() => _http.Dispose();
}

/// <summary>Token del usuario de prueba: se pide UNA vez por corrida y se reutiliza en todos los tests.</summary>
public static class ApiSession
{
    private static readonly Lazy<Task<string>> Token = new(RequestTokenAsync);

    public static Task<string> TokenAsync() => Token.Value;

    private static async Task<string> RequestTokenAsync()
    {
        var (user, password) = TestEnv.Credentials();
        using var http = new HttpClient { BaseAddress = new Uri(TestEnv.ApiBaseUrl) };
        var response = await http.PostAsJsonAsync("/api/auth/login", new LoginRequest(user, password));
        if (!response.IsSuccessStatusCode)
            throw new InvalidOperationException($"No se pudo obtener un token: {(int)response.StatusCode}");
        var body = await response.Content.ReadFromJsonAsync<LoginResponse>();
        return body?.Token ?? throw new InvalidOperationException("La respuesta de login no trae token.");
    }
}
