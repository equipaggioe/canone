# ADR-0264 · El aviso de privacidad y la baja de la cuenta van en la landing, si el producto los tiene

- **Estado:** Aceptada el 2026-12-03 por el desarrollador: la convención dice dónde van y cómo se
  guardan el aviso de privacidad y la baja de la cuenta sin la app, no obliga a tenerlos, y una
  herramienta comprueba que, si están, están bien puestos. Los puntos marcados *(propuesta)* se
  eligieron al construirlo, sin preguntar.
- **Fecha:** 2026-12-03
- **Alcance:** «Proyecto» y «Cumplimiento» de
  [`plataformas/sveltekit.md`](../plataformas/sveltekit.md); `scripts/verificar.py`

## Contexto

Google Play pide la URL del aviso de privacidad de una app, y la de una página donde se pide la baja
de la cuenta sin instalarla. La App Store pide la URL del aviso, y la baja dentro de la app. Ninguna
de las dos dice dónde va cada página.

banditore ya los tenía: el texto del aviso en `landing/src/lib/content/legal/es/Privacy.svelte`,
servido por `landing/src/routes/privacy/+page.svelte`, y la baja en
`landing/src/routes/delete-account/+page.svelte`, que entra con el código por SMS y borra la cuenta
con `DELETE /api/account`.

*Project structure* de SvelteKit pone en `src/routes/` lo que define las URL y en `src/lib/` el
código que se importa. Que tener las páginas dependa de una tienda no es una decisión de Canone:
Canone dice cómo se hace algo si se hace.

## Decisión

1. En la landing, el aviso de privacidad de cada idioma de `project.inlang` va en
   `src/lib/content/legal/<idioma>/Privacy.svelte` y se sirve en `/privacy`.
2. La baja de la cuenta sin la app se sirve en `/delete-account` de la landing y borra la cuenta
   con `DELETE /api/account`, la ruta de «Cuentas» de `autenticacion.md`.
3. Ningún repositorio está obligado a tener las dos páginas.
4. *(propuesta)* `verificar.py` comprueba, en una superficie SvelteKit, que el aviso y la baja estén
   solo en la landing, que cada `Privacy.svelte` esté en `src/lib/content/legal/<idioma>/`, que cada
   idioma de `project.inlang` tenga el suyo y ninguno sobre, que haya `/privacy` si hay aviso y aviso
   si hay `/privacy`, y que la baja llame a `DELETE /api/account`.

## Consecuencias

- Un repositorio que agrega la página de un idioma nuevo a `project.inlang` falla en `verificar.py`
  hasta que tiene su aviso en ese idioma.
- Una baja en otra ruta, como `/borrar-cuenta`, no la detecta ninguna herramienta.
- La misma URL de `/privacy` sirve para Google Play y para la App Store.

## Descartado

- **La regla en «Distribución» de `transversal.md`, atada a Google Play:** convertía en requisito
  lo que pide una tienda, y Canone no lista requisitos universales.
- *(propuesta)* **Una plantilla de la baja:** la página depende de los métodos para entrar que elige
  cada producto, la passkey, el código por SMS o la contraseña, y de los componentes de su landing.
  Lo que es igual en todos, `DELETE /api/account` y volver a autenticarse, ya está en la plantilla
  de `server/`.
- **Exigir las dos rutas en `verificar.py`:** obligaría a tenerlas.
