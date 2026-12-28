package qakit.support;

import static org.junit.jupiter.api.Assertions.fail;

import com.networknt.schema.InputFormat;
import com.networknt.schema.Schema;
import com.networknt.schema.SchemaRegistry;
import com.networknt.schema.SpecificationVersion;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Valida respuestas contra los contratos compartidos (automation/funcional/contracts/&lt;nombre&gt;.schema.json, o CONTRACTS_DIR).
 * Uso: {@code Contract.assertValid("post", response.asString());} → si no cumple, el test falla listando cada violación.
 */
public final class Contract {

    private static final Path DIR = System.getenv("CONTRACTS_DIR") != null && !System.getenv("CONTRACTS_DIR").isBlank()
            ? Path.of(System.getenv("CONTRACTS_DIR"))
            : Path.of(System.getProperty("user.dir"), "..", "contracts").normalize();

    private static final SchemaRegistry REGISTRY = SchemaRegistry.withDefaultDialect(SpecificationVersion.DRAFT_7);
    private static final Map<String, Schema> CACHE = new ConcurrentHashMap<>();

    private Contract() {}

    /** Falla el test con la lista completa de violaciones si el JSON no cumple el contrato. */
    public static void assertValid(String name, String json) {
        List<String> errors = errors(name, json);
        if (!errors.isEmpty()) {
            fail("La respuesta no cumple el contrato \"" + name + "\":\n - " + String.join("\n - ", errors));
        }
    }

    /** Violaciones del contrato (lista vacía = cumple). */
    public static List<String> errors(String name, String json) {
        return CACHE.computeIfAbsent(name, Contract::load).validate(json, InputFormat.JSON).stream()
                .map(e -> (e.getInstanceLocation().toString().isEmpty() ? "/" : e.getInstanceLocation().toString()) + ": " + e.getMessage())
                .toList();
    }

    private static Schema load(String name) {
        Path file = DIR.resolve(name + ".schema.json");
        if (!Files.exists(file)) {
            throw new IllegalStateException("No existe el contrato \"" + name + "\" (" + file + "). Definí CONTRACTS_DIR si moviste la carpeta.");
        }
        try {
            return REGISTRY.getSchema(Files.readString(file));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
