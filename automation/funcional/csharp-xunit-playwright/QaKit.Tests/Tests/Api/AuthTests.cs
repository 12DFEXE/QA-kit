using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using QaKit.Tests.Api;
using QaKit.Tests.Config;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Tests.Api;

/// <summary>US2 · Acceso con usuario y clave</summary>
public sealed class AuthTests(ITestOutputHelper output) : IDisposable
{
    private readonly AuthClient _auth = new(output);

    [Fact(DisplayName = "@US2-S01 ingresar con credenciales válidas devuelve un token")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US2-S01")]
    public async Task LoginWithValidCredentials()
    {
        var (user, password) = TestEnv.Credentials();

        var response = await _auth.LoginAsync(user, password);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var body = await response.Content.ReadFromJsonAsync<LoginResponse>();
        Assert.Matches(@"^\S{16,}$", body?.Token ?? "");
    }

    [Fact(DisplayName = "@US2-S02 ingresar con una clave incorrecta devuelve 401")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US2-S02")]
    public async Task LoginWithWrongPassword()
    {
        var (user, _) = TestEnv.Credentials();

        var response = await _auth.LoginAsync(user, "clave-incorrecta");

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact(DisplayName = "@US2-S06 ingresar sin usuario o sin clave devuelve 400 con el formato de error")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US2-S06")]
    public async Task LoginWithMissingField()
    {
        var (user, _) = TestEnv.Credentials();

        foreach (var (username, password) in new[] { (user, ""), ("", "una-clave") })
        {
            var response = await _auth.LoginAsync(username, password);

            Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
            Contract.AssertValid("error", await response.Content.ReadFromJsonAsync<JsonElement>());
        }
    }

    public void Dispose() => _auth.Dispose();
}
