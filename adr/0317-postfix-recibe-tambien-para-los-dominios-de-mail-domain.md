# ADR-0317 · Postfix recibe también para los dominios de `--mail-domain`

- **Estado:** Aceptada el 2026-12-22 por el usuario, en el plan `correo_de_los_productos.md` de
  equipaggio: Postfix recibe directo la raíz del dominio, sin Cloudflare Email Routing, y un
  dominio nuevo llega a Postfix cuando se vuelve a correr `install.py --mail` con él. El nombre
  `--mail-domain` y el punto 3 se eligieron al construirlo *(propuesta)*.
- **Fecha:** 2026-12-22
- **Alcance:** [`plataformas/despliegue.md`](../plataformas/despliegue.md), «Correo»;
  `install.py` y `main.cf` de `plantilla/infra/`

## Contexto

Los productos reciben correo en direcciones de Equipaggio
([ADR-0312](0312-el-servidor-recibe-correo-en-direcciones-de-equipaggio-y-lo-toma-en-received-mail-py.md)),
como `<algo>@equipaggio.net`. El punto 3 del
[ADR-0255](0255-la-maquina-de-equipaggio-entrega-el-correo-con-postfix-y-le-pasa-a-la-app-lo-que-recibe.md)
dejaba que Postfix recibiera solo para `<host>`, `mail.equipaggio.net`, así que el correo de la
raíz tenía que llegar por otro lado. Más adelante, cada producto podrá recibir en un dominio propio.

## Decisión

1. Postfix recibe en el 25 el correo para `<host>` y para cada dominio que recibe
   `install.py --mail <host> --mail-domain <dominio>`, y se lo pasa a la app como hasta ahora, con
   `X-Original-To`. El resto del punto 3 del ADR-0255 sigue igual.
2. Un dominio nuevo llega a Postfix cuando se vuelve a correr `install.py` con él. Postfix no lee
   los dominios de la base.
3. `relay_domains` lleva el host y los dominios, y `relay_transport = notice` los lleva a todos al
   programa de la app, en lugar de un `transport_maps` con una entrada por dominio *(propuesta)*.
   `--mail-domain` sin `--mail` falla.

## Consecuencias

- La raíz recibe con un registro MX que apunta a `<host>`, sin otro servicio de por medio.
- La app recibe correo de dominios que no son `<host>`: es ella la que decide qué dirección acepta.
- Quien despliega le pasa los dominios a `install.py` en cada corrida, y uno que deja de pasar deja
  de recibirse.

## Descartado

- **Que Postfix lea los dominios de la base:** le pide acceso a la base y otro paquete, para algo que
  cambia pocas veces y que también pide un paso a mano en el DNS.
- **Recibir la raíz con Cloudflare Email Routing y reenviarla a `<host>`:** un servicio más en el
  camino, y la dirección original queda en otra cabecera.
- **Un `transport_maps` con una entrada por dominio:** repite en otro parámetro la lista de
  `relay_domains`.
