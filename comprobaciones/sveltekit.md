# Comprobaciones de SvelteKit

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `presetIcons` de UnoCSS carga sola una colección instalada, `@iconify-json/lucide`, en un `vite build` | En Linux, sí. En Windows, no: el icono sale vacío y no hay aviso. Con la colección declarada en `collections`, `lucide: () => import('@iconify-json/lucide/icons.json').then((m) => m.default)`, sale en los dos | UnoCSS 66.13.0; Vite 8.3.8; Node 26.13.1; pnpm 12.23.0; @iconify-json/lucide 1.2.166 | Linux y Windows | 2026-12-16 | [iconos.test.mjs](sveltekit/iconos.test.mjs) |
