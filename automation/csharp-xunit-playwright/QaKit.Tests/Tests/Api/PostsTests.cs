using System.Net;
using System.Net.Http.Json;
using QaKit.Tests.Api;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Tests.Api;

/// <summary>US1 · API de posts</summary>
public sealed class PostsTests(ITestOutputHelper output) : IDisposable
{
    private readonly PostsClient _posts = new(output);

    [Fact(DisplayName = "@US1-S01 obtener un post existente devuelve el recurso completo")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S01")]
    public async Task GetExistingPost()
    {
        var response = await _posts.GetAsync(1);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        var post = await response.Content.ReadFromJsonAsync<Post>();
        Assert.NotNull(post);
        Assert.Equal(1, post.Id);
        Assert.True(post.UserId > 0);
        Assert.False(string.IsNullOrWhiteSpace(post.Title));
        Assert.False(string.IsNullOrWhiteSpace(post.Body));
    }

    [Fact(DisplayName = "@US1-S02 crear un post devuelve 201 con los datos enviados")]
    [Trait(Layer.Name, Layer.Api), Trait(Scenario.Name, "US1-S02")]
    public async Task CreatePost()
    {
        var nuevo = new NewPost(1, "qa-kit", "post de prueba");

        var response = await _posts.CreateAsync(nuevo);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var creado = await response.Content.ReadFromJsonAsync<Post>();
        Assert.NotNull(creado);
        Assert.Equal(nuevo.UserId, creado.UserId);
        Assert.Equal(nuevo.Title, creado.Title);
        Assert.Equal(nuevo.Body, creado.Body);
        Assert.True(creado.Id > 0);
    }

    public void Dispose() => _posts.Dispose();
}
