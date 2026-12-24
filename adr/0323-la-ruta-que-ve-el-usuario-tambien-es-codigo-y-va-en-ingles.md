# ADR-0323 · La ruta que ve el usuario también es código y va en inglés

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, que pidió quitar la ambigüedad de la regla
  y eligió su texto
- **Fecha:** 2026-12-24
- **Alcance:** `principios.md` («Idioma»), `plantilla/.github/workflows/release.yml`,
  `plantilla/infra/install.py`, `plantilla/flutter/.gitignore`,
  `plantilla/sveltekit/pnpm-workspace.yaml` y `scripts/infra/caddy.sh`

## Contexto

«Idioma» de [principios.md](../principios.md#idioma) pedía el código en inglés y nombraba ocho casos,
entre ellos los endpoints. No decía si la ruta de una página o de una PWA es código. El
[ADR-0257](0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md) la tomó como
un texto para el usuario y dejó a banditore en `/cliente/` y `/vendedor/`, y el plan de posta propuso
`/operaciones/` y `/clientes/`, con todas sus demás rutas en inglés.

La plantilla también tenía casos que la lista no nombraba: la clave `archivo` de la matriz de
`release.yml` y dos comentarios de configuración en español.

## Decisión

1. La ruta de una página, de una pantalla o de una PWA va en inglés, aunque el usuario la vea.
2. También van en inglés los nombres de los archivos y la configuración, con sus comentarios.

## Consecuencias

- banditore cambia `/cliente/` y `/vendedor/` en `release.yml` y en los manifiestos de sus PWA.
- `pnpm-workspace.yaml` es canónico: cada repositorio con una web lo copia otra vez.
- Un repositorio que copió `release.yml` con una pieza de escritorio cambia `archivo` por `file`.
- Ninguna herramienta lo comprueba: distinguir el idioma de un nombre pide un diccionario, y muchos
  nombres son iguales en los dos.

## Descartado

- **Una lista de cada caso que es código y de cada texto que no lo es.** Convierte una línea en ocho,
  y lo que faltaba aclarar eran las rutas y la configuración.
- **La ruta de una PWA en el idioma del usuario.** La misma app tendría unas rutas en inglés, como
  `/panel/` o `/web/account`, y otras en español, y cada producto decidiría caso por caso.
