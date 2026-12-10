# Las estadísticas de uso con Umami

Tema pendiente: **decidido, sin escribir ni instalar** ([ADR-0292](../adr/0292-las-estadisticas-de-uso-son-de-umami-en-las-maquinas-propias-y-anonimas.md)).

## Estado (verificado 2026-12-10)

Ningún producto mide su uso. banditore tiene la propuesta de medir su landing con Umami desde su
ADR-0012 y el plan de su landing, sin construir.

## Qué falta

| Pieza | Qué |
| :--- | :--- |
| `stack.md` | Umami, con la última versión estable de la v3 |
| `fuentes/` | La documentación de Umami de esa versión de la que salgan las convenciones |
| `transversal.md` | Una sección «Estadísticas»: qué manda cada cliente, sin datos personales, y el id de la empresa en la sesión |
| `sveltekit.md` | Cómo carga la landing, la web o el panel el script de Umami bajo la CSP en modo `hash` |
| `flutter.md` | Cómo mandan las apps sus eventos a `/api/send` |
| `despliegue.md` y `plantilla/infra/` | Quién instala Umami y dónde (punto 5 del ADR, en propuesta), con su base, su sitio de Caddy y su respaldo |
| Aviso de privacidad | Lo que dice de las estadísticas cada producto |
