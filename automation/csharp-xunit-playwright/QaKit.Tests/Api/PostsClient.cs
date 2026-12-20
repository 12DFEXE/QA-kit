using System.Net.Http.Json;
using QaKit.Tests.Config;

namespace QaKit.Tests.Api;

public sealed record Post(int UserId, int Id, string Title, string Body);

public sealed record NewPost(int UserId, string Title, string Body);

/// <summary>Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este.</summary>
public sealed class PostsClient : IDisposable
{
    private readonly HttpClient _http = new() { BaseAddress = new Uri(TestEnv.ApiBaseUrl) };

    public Task<HttpResponseMessage> GetAsync(int id) => _http.GetAsync($"/posts/{id}");

    public Task<HttpResponseMessage> CreateAsync(NewPost post) => _http.PostAsJsonAsync("/posts", post);

    public void Dispose() => _http.Dispose();
}
