using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using QaKit.Tests.Api;
using QaKit.Tests.Data;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Tests.Api;

/// <summary>US3 · Gestión de posts por API</summary>
public sealed class PostsManagementTests(ITestOutputHelper output) : IAsyncLifetime
{
    /// <summary>Un ID que la API no asignó nunca.</summary>
    private const int MissingId = 999_999_999;

    private PostsClient _posts = null!;
    private PostData _data = null!;

    public async Task InitializeAsync()
    {
        _posts = new PostsClient(output, await ApiSession.TokenAsync());
        _data = new PostData(_posts);
    }

    [Fact(DisplayName = "@US3-S01 consultar un post que no existe devuelve 404 con el formato de error")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US3-S01")]
    public async Task GetMissingPost()
    {
        var response = await _posts.GetAsync(MissingId);

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Contract.AssertValid("error", await response.Content.ReadFromJsonAsync<JsonElement>());
    }

    [Fact(DisplayName = "@US3-S02 listar los posts incluye el creado y cada uno cumple el contrato")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US3-S02")]
    public async Task ListPosts()
    {
        var creado = await _data.CreateAsync();

        var response = await _posts.ListAsync();

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var json = await response.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal(JsonValueKind.Array, json.ValueKind);
        foreach (var post in json.EnumerateArray()) Contract.AssertValid("post", post);
        Assert.Contains(creado, json.Deserialize<List<Post>>(JsonSerializerOptions.Web)!);
    }

    [Fact(DisplayName = "@US3-S03 borrar un post devuelve 204 y después ya no existe")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US3-S03")]
    public async Task DeletePost()
    {
        var creado = await _data.CreateAsync();

        var response = await _posts.DeleteAsync(creado.Id);

        Assert.Equal(HttpStatusCode.NoContent, response.StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await _posts.GetAsync(creado.Id)).StatusCode);
    }

    [Fact(DisplayName = "@US3-S04 borrar un post sin token devuelve 401 y el post sigue existiendo")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US3-S04")]
    public async Task DeletePostWithoutToken()
    {
        var creado = await _data.CreateAsync();
        using var anonymous = new PostsClient(output);

        var response = await anonymous.DeleteAsync(creado.Id);

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
        Contract.AssertValid("error", await response.Content.ReadFromJsonAsync<JsonElement>());
        Assert.Equal(HttpStatusCode.OK, (await _posts.GetAsync(creado.Id)).StatusCode);
    }

    [Fact(DisplayName = "@US3-S05 borrar un post que no existe devuelve 404")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US3-S05")]
    public async Task DeleteMissingPost()
    {
        var response = await _posts.DeleteAsync(MissingId);

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Contract.AssertValid("error", await response.Content.ReadFromJsonAsync<JsonElement>());
    }

    public async Task DisposeAsync()
    {
        await _data.CleanupAsync();
        _posts.Dispose();
    }
}
