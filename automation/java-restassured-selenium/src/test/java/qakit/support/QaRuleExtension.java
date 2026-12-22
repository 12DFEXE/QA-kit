package qakit.support;

import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import org.junit.jupiter.api.extension.BeforeEachCallback;
import org.junit.jupiter.api.extension.ExtensionContext;

/**
 * Regla del kit, verificada antes de cada test de qakit.tests.* (se registra sola vía
 * META-INF/services + junit-platform.properties):
 *  - exactamente un @Tag con el ID US&lt;n&gt;-S&lt;nn&gt;, y el @DisplayName empieza con "@" + ese ID
 *  - exactamente un @Tag de capa (unit, api o e2e) y coincide con el paquete (tests.api, tests.e2e, tests.unit)
 */
public final class QaRuleExtension implements BeforeEachCallback {

    private static final Pattern ID = Pattern.compile("^US\\d+-S\\d{2,}$");
    private static final Set<String> LAYERS = Set.of("unit", "api", "e2e");
    private static final String TESTS_PACKAGE = "qakit.tests.";

    @Override
    public void beforeEach(ExtensionContext context) {
        String pkg = context.getRequiredTestClass().getPackageName();
        if (!pkg.startsWith(TESTS_PACKAGE)) {
            return;
        }
        List<String> errors = violations(context.getTags(), context.getDisplayName(), pkg.substring(TESTS_PACKAGE.length()));
        if (!errors.isEmpty()) {
            throw new IllegalStateException("Regla del kit QA:\n - " + String.join("\n - ", errors));
        }
    }

    static List<String> violations(Set<String> tags, String displayName, String folder) {
        List<String> errors = new java.util.ArrayList<>();
        List<String> ids = tags.stream().filter(t -> t.toUpperCase().startsWith("US")).sorted().toList();
        List<String> layers = tags.stream().filter(LAYERS::contains).sorted().toList();
        if (ids.size() != 1 || !ID.matcher(ids.getFirst()).matches()) {
            errors.add("debe tener un único @Tag con el ID US<n>-S<nn> (tiene: " + String.join(", ", ids) + ")");
        } else if (!displayName.startsWith("@" + ids.getFirst() + " ")) {
            errors.add("el @DisplayName debe empezar con \"@" + ids.getFirst() + " \"");
        }
        if (layers.size() != 1) {
            errors.add("debe tener un único @Tag de capa unit/api/e2e (tiene: " + String.join(", ", layers) + ")");
        } else if (LAYERS.contains(folder.split("\\.")[0]) && !folder.split("\\.")[0].equals(layers.getFirst())) {
            errors.add("la capa " + layers.getFirst() + " no coincide con el paquete tests." + folder);
        }
        return errors;
    }
}
