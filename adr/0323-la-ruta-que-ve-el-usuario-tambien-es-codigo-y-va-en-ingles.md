# ADR-0323 · La ruta que ve el usuario también es código y va en inglés

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, que pidió quitar la ambigüedad de la regla
  y escribir qué más es código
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

1. Es código todo lo que lleva el repositorio de una aplicación, salvo la documentación y los textos
   para una persona. `principios.md` nombra los casos de los dos lados.
2. La ruta de una página, de una pantalla o de una PWA va en inglés, aunque el usuario la vea.

## Consecuencias

- banditore cambia `/cliente/` y `/vendedor/` en `release.yml` y en los manifiestos de sus PWA.
- `pnpm-workspace.yaml` es canónico: cada repositorio con una web lo copia otra vez.
- Un repositorio que copió `release.yml` con una pieza de escritorio cambia `archivo` por `file`.
- Ninguna herramienta lo comprueba: distinguir el idioma de un nombre pide un diccionario, y muchos
  nombres son iguales en los dos.

## Descartado

- **La ruta de una PWA en el idioma del usuario.** La misma app tendría unas rutas en inglés, como
  `/panel/` o `/web/account`, y otras en español, y cada producto decidiría caso por caso.
