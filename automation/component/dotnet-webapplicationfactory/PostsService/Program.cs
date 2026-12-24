using PostsService;

var builder = WebApplication.CreateBuilder(args);
// Las dependencias entran por inyección: un test de componente las reemplaza por dobles.
builder.Services.AddSingleton<IPostStore, MemoryPostStore>();
builder.Services.AddSingleton<ITokenValidator, ConfiguredTokenValidator>();

var app = builder.Build();

app.MapPost("/api/posts", (HttpRequest request, NewPost post, IPostStore store, ITokenValidator tokens) =>
{
    var header = request.Headers.Authorization.ToString();
    var token = header.StartsWith("Bearer ", StringComparison.OrdinalIgnoreCase) ? header[7..].Trim() : "";
    if (!tokens.IsValid(token)) return Results.Json(new { error = "falta un token válido" }, statusCode: 401);

    var details = PostValidation.Errors(post);
    if (details.Count > 0) return Results.BadRequest(new { error = "datos inválidos", details });

    var created = store.Add(post);
    return Results.Created($"/api/posts/{created.Id}", created);
});

app.MapGet("/api/posts/{id:int}", (int id, IPostStore store) =>
    store.Get(id) is { } post ? Results.Ok(post) : Results.NotFound(new { error = "no existe" }));

app.Run();

/// <summary>Visible para WebApplicationFactory&lt;Program&gt; en los tests.</summary>
public partial class Program;
