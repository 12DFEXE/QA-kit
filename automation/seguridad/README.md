# seguridad — escaneo de la aplicación desplegada

[zap/](zap/) hace un escaneo **pasivo** con ZAP (no envía ataques) y falla si aparece una alerta igual o mayor al umbral del escenario (`@seguridad @dast`).

Los casos funcionales de seguridad (sin token, token inválido, área privada sin sesión) no están acá: son tests de API o E2E y viven en los proyectos de [funcional/](../funcional/). Qué probar de seguridad lo decide `sdd` (`review`, regla W022).
