package qakit.posts;

import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.containsString;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

/** US1 · posts, capa component: el controlador corre dentro del test (MockMvc), con store y tokens reemplazados por dobles. */
@WebMvcTest(PostsController.class)
@Tag("component")
@DisplayName("US1 · Posts (componente)")
class CreatePostComponentTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private PostStore store;

    @MockitoBean
    private TokenValidator tokens;

    @Test
    @Tag("US1-S06")
    @DisplayName("@US1-S06 crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda")
    void invalidPostIsRejectedAndNotStored() throws Exception {
        String token = UUID.randomUUID().toString(); // solo vive en este test
        when(tokens.isValid(token)).thenReturn(true);

        mvc.perform(post("/api/posts")
                .header("Authorization", "Bearer " + token)
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"userId\": 0, \"title\": \"   \", \"body\": \"qa-kit\"}"))
            .andExpect(status().isBadRequest())
            .andExpect(jsonPath("$.details", hasItem(containsString("userId"))))
            .andExpect(jsonPath("$.details", hasItem(containsString("title"))));

        verify(store, never()).add(any());
    }
}
