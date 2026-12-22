# java-restassured-selenium

Plantilla de automatización en Java 21+ con JUnit: capa **API** (REST Assured 7) y capa **E2E** (Selenium WebDriver).

**Requisitos:** JDK 21+ y Chrome. No hace falta instalar Maven: el wrapper (`mvnw`) lo descarga solo. Selenium Manager resuelve el driver de Chrome.

```bash
./mvnw test                     # toda la suite   (Windows: .\mvnw.cmd test)
./mvnw test -Dgroups=api        # solo capa API
./mvnw test -Dgroups=US1-S03    # un escenario por ID
./mvnw test -Dgroups="api & !US1-S02"   # expresiones de tags de JUnit
```

**Estructura:** `src/test/java/qakit/` → `config` (variables de entorno), `api` (clientes REST Assured), `pages` (page objects), `support` (base E2E con WebDriver), `tests/api` y `tests/e2e`.

**Nuevo test:** `@Tag("api")` en la clase, y en el método `@Tag("US<n>-S<nn>")` + `@DisplayName("@US<n>-S<nn> ...")`. En los page objects se usan esperas explícitas (`Waits`), nunca `implicitlyWait` ni `Thread.sleep`.

**Regla del kit:** `QaRuleExtension` (se registra sola) hace fallar el test que no tenga un único ID y una única capa, cuyo `@DisplayName` no empiece con el ID o cuya capa no coincida con el paquete.

**Evidencia al fallar:** E2E guarda captura, HTML y URL en `target/evidence/<Clase.metodo>/`. API imprime el request y la response cuando falla una validación, con las credenciales ocultas.

**Configuración:** `UI_BASE_URL`, `API_BASE_URL` y `HEADLESS=false`. Los secretos van en variables de entorno, nunca en el repo.

**Reportes:** `target/surefire-reports/TEST-*.xml` (XML JUnit). Surefire está configurado para usar el `@DisplayName`, así el ID aparece en el reporte y `sdd verify` lo puede leer.

Estado: funcional. Ejemplos contra una demo pública.
