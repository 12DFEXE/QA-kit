using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using QaKit.Tests.Api;
using QaKit.Tests.Data;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Tests.Api;

/// <summary>US1 · API de posts</summary>
public sealed class PostsTests(ITestOutputHelper output) : IAsyncLifetime
{
    private PostsClient _posts = null!;
    private PostData _data = null!;

    public async Task InitializeAsync()
    {
        _posts = new PostsClient(output, await ApiSession.TokenAsync());
        _data = new PostData(_posts);
    }

    [Fact(DisplayName = "@US1-S01 obtener un post existente devuelve el recurso completo")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S01")]
    public async Task GetExistingPost()
    {
        var existente = await _data.CreateAsync();

        var response = await _posts.GetAsync(existente.Id);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var json = await response.Content.ReadFromJsonAsync<JsonElement>();
        Contract.AssertValid("post", json);
        Assert.Equal(existente, json.Deserialize<Post>(JsonSerializerOptions.Web));
    }

    [Fact(DisplayName = "@US1-S02 crear un post devuelve 201 con los datos enviados")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S02")]
    public async Task CreatePost()
    {
        var nuevo = PostBuilder.New();

        var response = await _posts.CreateAsync(nuevo);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var json = await response.Content.ReadFromJsonAsync<JsonElement>();
        var creado = json.Deserialize<Post>(JsonSerializerOptions.Web)!;
        _data.Track(creado.Id);
        Contract.AssertValid("post", json);
        Assert.Equal(nuevo, new NewPost(creado.UserId, creado.Title, creado.Body));
    }

    [Fact(DisplayName = "@US1-S05 crear un post sin token devuelve 401")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S05")]
    public async Task CreatePostWithoutToken()
    {
        using var anonymous = new PostsClient(output);

        var response = await anonymous.CreateAsync(PostBuilder.New());

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact(DisplayName = "@US1-S09 crear un post con un token inválido devuelve 401")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S09")]
    public async Task CreatePostWithInvalidToken()
    {
        using var forged = new PostsClient(output, token: "token-invalido-qa-kit");

        var response = await forged.CreateAsync(PostBuilder.New());

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    public async Task DisposeAsync()
    {
        await _data.CleanupAsync();
        _posts.Dispose();
    }
}
