using System.Net.Http.Headers;
using System.Net.Http.Json;
using QaKit.Tests.Config;
using QaKit.Tests.Support;
using Xunit.Abstractions;

namespace QaKit.Tests.Api;

public sealed record Post(int UserId, int Id, string Title, string Body);

public sealed record NewPost(int UserId, string Title, string Body);

/// <summary>
/// Cliente del recurso /api/posts. Los tests hablan con la API solo a través de clientes como este.
/// Con token envía Authorization: Bearer; sin token sirve para probar los 401.
/// </summary>
public sealed class PostsClient : IDisposable
{
    private readonly HttpClient _http;

    public PostsClient(ITestOutputHelper output, string? token = null)
    {
        _http = new HttpClient(new HttpLoggingHandler(output)) { BaseAddress = new Uri(TestEnv.ApiBaseUrl) };
        if (token is not null) _http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);
    }

    public Task<HttpResponseMessage> ListAsync() => _http.GetAsync("/api/posts");

    public Task<HttpResponseMessage> GetAsync(int id) => _http.GetAsync($"/api/posts/{id}");

    public Task<HttpResponseMessage> CreateAsync(NewPost post) => _http.PostAsJsonAsync("/api/posts", post);

    public Task<HttpResponseMessage> DeleteAsync(int id) => _http.DeleteAsync($"/api/posts/{id}");

    public void Dispose() => _http.Dispose();
}
