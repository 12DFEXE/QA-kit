using System.Net;
using System.Net.Http.Json;
using QaKit.Tests.Api;

namespace QaKit.Tests.Data;

/// <summary>Builder de un post válido con datos únicos. Se pisan solo los campos que importan al test.</summary>
public static class PostBuilder
{
    /// <summary>Sufijo único por llamada: evita choques entre tests en paralelo y corridas repetidas.</summary>
    public static string UniqueSuffix() => $"{DateTimeOffset.UtcNow.ToUnixTimeMilliseconds():x}-{Guid.NewGuid().ToString("N")[..6]}";

    public static NewPost New(int userId = 1, string? title = null, string body = "post de prueba del kit") =>
        new(userId, title ?? $"qa-kit {UniqueSuffix()}", body);
}

/// <summary>
/// Datos de prueba de posts: los crea por API (precondición del test) y borra todo lo creado
/// o registrado al final, pase o falle el test (llamar a CleanupAsync en DisposeAsync).
/// </summary>
public sealed class PostData(PostsClient posts)
{
    private readonly List<int> _created = [];

    /// <summary>Crea un post por API y lo registra para borrarlo al final.</summary>
    public async Task<Post> CreateAsync(NewPost? post = null)
    {
        var response = await posts.CreateAsync(post ?? PostBuilder.New());
        if (response.StatusCode != HttpStatusCode.Created)
            throw new InvalidOperationException($"Precondición: no se pudo crear el post de prueba ({(int)response.StatusCode}).");
        var created = (await response.Content.ReadFromJsonAsync<Post>())!;
        _created.Add(created.Id);
        return created;
    }

    /// <summary>Registra un post que creó el propio test, para borrarlo al final.</summary>
    public void Track(int id) => _created.Add(id);

    public async Task CleanupAsync()
    {
        foreach (var id in _created)
        {
            var response = await posts.DeleteAsync(id);
            if (response.StatusCode is not (HttpStatusCode.NoContent or HttpStatusCode.NotFound))
                Console.Error.WriteLine($"No se pudo borrar el post {id}: {(int)response.StatusCode}");
        }
        _created.Clear();
    }
}
