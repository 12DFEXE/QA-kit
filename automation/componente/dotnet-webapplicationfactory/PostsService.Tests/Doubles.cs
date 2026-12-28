using PostsService;

namespace PostsService.Tests;

/// <summary>Store en memoria que además registra lo que se guardó.</summary>
public sealed class SpyPostStore : IPostStore
{
    private readonly MemoryPostStore _real = new();
    public List<NewPost> Added { get; } = [];

    public Post Add(NewPost post)
    {
        Added.Add(post);
        return _real.Add(post);
    }

    public Post? Get(int id) => _real.Get(id);
}

/// <summary>Acepta un único token, generado por el test: el servicio de autenticación real no participa.</summary>
public sealed class FakeTokenValidator(string valid) : ITokenValidator
{
    public bool IsValid(string token) => token == valid;
}
