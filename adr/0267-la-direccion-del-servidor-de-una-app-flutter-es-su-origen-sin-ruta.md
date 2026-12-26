# ADR-0267 · La dirección del servidor de una app Flutter es su origen, sin ruta

- **Estado:** Aceptada el 2026-12-04 por el desarrollador.
- **Fecha:** 2026-12-04
- **Alcance:** «OpenAPI y clientes» y «Cumplimiento» de
  [`plataformas/flutter.md`](../plataformas/flutter.md)

## Contexto

banditore compilaba sus apps con `--dart-define=API_BASE_URL=https://<dominio>/api`. El OpenAPI
del servidor publica las rutas con `/api`, porque `main.py` monta la API con ese prefijo, y el
cliente de swagger_parser las agrega a la dirección sin resolverlas, como fija el *Paths Object*
de OpenAPI 3.1. Cada petición de las apps iba a `/api/api/...`. Comprobado contra el servidor de
banditore el 2026-12-04: `POST /api/api/auth/register/code` responde 404, y
`POST /api/auth/register/code` con el cuerpo vacío responde 422. La app mostraba el 404 como «No
encontramos lo que buscas» al pedir el código de una cuenta nueva.

Ninguna página decía qué lleva `API_BASE_URL`.

## Decisión

1. `API_BASE_URL` es el origen del servidor, sin ruta: `https://<dominio>`.
2. La app no arranca sin la dirección, ni con una que lleva ruta, consulta o fragmento, o no es
   `http` ni `https`.

## Consecuencias

- Con el OpenAPI sin `servers`, su URL es `/`: el origen es la URL base que entiende OpenAPI, y el
  `baseUrl` del cliente generado.
- Una dirección con `/api` se ve al abrir la app, y no como un 404 en una pantalla.
- De dónde sale la dirección al compilar sigue en
  [04-origen-del-servidor-en-un-instalable.md](../pendientes/04-origen-del-servidor-en-un-instalable.md).

## Descartado

- **La base con `/api` y el OpenAPI con `servers: [{url: "/api"}]` y las rutas sin prefijo:**
  cambia la plantilla del servidor, el cliente de la web, que no lleva base porque las rutas ya
  empiezan por `/api` ([sveltekit.md](../plataformas/sveltekit.md)), y todos los repositorios.
- **Quitar `/api` de la base en el cliente:** corrige en la app un valor equivocado en vez de
  rechazarlo.
