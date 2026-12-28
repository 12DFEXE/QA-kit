# componente/java-spring-mockmvc

Test de componente con JUnit, `@WebMvcTest` y `MockMvc` (Spring Boot 4), para servicios Spring.

```bash
./mvnw test     # deja target/surefire-reports/TEST-*.xml con el @DisplayName (y su ID) como nombre
```

- `src/main/java` es un servicio de ejemplo que replica la validación del alta de posts de la demo-app. Sus dependencias (`PostStore`, `TokenValidator`) entran por constructor.
- `@WebMvcTest(PostsController.class)` levanta solo la capa web, sin servidor HTTP; `@MockitoBean` reemplaza las dependencias, y el test comprueba con `verify(store, never()).add(...)` que no se guardó nada.
- Requiere Java 21+ (el wrapper de Maven descarga Maven solo).

Escenario: `@US1-S06` (ver [component](../README.md)). Estado: funcional.
