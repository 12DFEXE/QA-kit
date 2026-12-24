using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace PostsService.Tests;

/// <summary>US1 · posts, capa component: el servicio corre dentro del test (TestServer), con sus dependencias reemplazadas.</summary>
public sealed class CreatePostComponentTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact(DisplayName = "@US1-S06 crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda")]
    [Trait("Layer", "component"), Trait("Scenario", "US1-S06")]
    public async Task InvalidPostIsRejectedAndNotStored()
    {
        var token = Guid.NewGuid().ToString("N"); // solo vive en este test
        var store = new SpyPostStore();
        using var client = factory.WithWebHostBuilder(host => host.ConfigureTestServices(services =>
        {
            services.AddSingleton<IPostStore>(store);
            services.AddSingleton<ITokenValidator>(new FakeTokenValidator(token));
        })).CreateClient();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        var response = await client.PostAsJsonAsync("/api/posts", new { userId = 0, title = "   ", body = "qa-kit" });

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        var detail = string.Join(" | ", json.RootElement.GetProperty("details").EnumerateArray().Select(e => e.GetString()));
        Assert.Contains("userId", detail);
        Assert.Contains("title", detail);
        Assert.Empty(store.Added);
    }
}
