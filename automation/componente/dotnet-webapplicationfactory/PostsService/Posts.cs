using System.Collections.Concurrent;

namespace PostsService;

public sealed record NewPost(int UserId, string? Title, string? Body);

public sealed record Post(int Id, int UserId, string Title, string Body);

public interface IPostStore
{
    Post Add(NewPost post);
    Post? Get(int id);
}

public interface ITokenValidator
{
    bool IsValid(string token);
}

public static class PostValidation
{
    public static List<string> Errors(NewPost p)
    {
        var errors = new List<string>();
        if (p.UserId < 1) errors.Add("userId debe ser un entero positivo");
        if (string.IsNullOrWhiteSpace(p.Title)) errors.Add("title es obligatorio");
        if (p.Body is null) errors.Add("body debe ser texto");
        return errors;
    }
}

public sealed class MemoryPostStore : IPostStore
{
    private readonly ConcurrentDictionary<int, Post> _posts = new();
    private int _next;

    public Post Add(NewPost p)
    {
        var post = new Post(Interlocked.Increment(ref _next), p.UserId, p.Title!, p.Body!);
        _posts[post.Id] = post;
        return post;
    }

    public Post? Get(int id) => _posts.GetValueOrDefault(id);
}

/// <summary>Acepta el token configurado en PostsService:Token (variable de entorno PostsService__Token).</summary>
public sealed class ConfiguredTokenValidator(IConfiguration config) : ITokenValidator
{
    public bool IsValid(string token)
    {
        var expected = config["PostsService:Token"];
        return !string.IsNullOrEmpty(expected) && token == expected;
    }
}
