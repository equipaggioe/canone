# ADR-0319 · La plantilla trae la API del contacto, y cada producto hace su formulario y su pantalla

- **Estado:** Aceptada el 2026-12-22 por el usuario, en el plan `correo_de_los_productos.md` de
  equipaggio (decisiones 10, 16, 17 y 24 a 30). Los nombres de las rutas y de las tablas, el límite de
  5 solicitudes por hora, los largos de los campos, `waiting`, que la respuesta sin dirección de las
  respuestas sea 409 y que el aviso cuente desde el anterior se eligieron al construirlo
  *(propuesta)*.
- **Fecha:** 2026-12-22
- **Alcance:** [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Contacto»; `plantilla/server/`;
  `scripts/verificar.py`

## Contexto

Cada producto resolvía el contacto por su cuenta: cadenza con un formulario y una pantalla propios,
navetta y la landing de Equipaggio con una dirección de correo. Equipaggio ya recibe correo en
direcciones que registra cada producto
([ADR-0312](0312-el-servidor-recibe-correo-en-direcciones-de-equipaggio-y-lo-toma-en-received-mail-py.md)),
y `PUT /email` acepta `replyTo` e `inReplyTo`.

## Decisión

1. La plantilla trae la API del contacto: el formulario sin sesión, las solicitudes y sus mensajes,
   la respuesta por correo, las direcciones del producto y el aviso a cada superadministrador. Cada
   producto hace el formulario de su landing y la pantalla de su panel contra ella.
2. Es opcional: lo lleva el servidor que lo adopta, el que tiene `routers/contact.py`, y solo a ese
   `verificar.py` le exige sus archivos canónicos y sus textos del catálogo.
3. La solicitud lleva nombre, correo, mensaje y la aceptación del aviso de privacidad.
4. El spam se frena con un campo oculto y un límite por dirección IP, sin captcha ni terceros.
5. La respuesta de la persona se une a su solicitud por `In-Reply-To`, que trae el id de la respuesta
   en el `Message-ID` que puso Equipaggio; sin coincidencia, abre una nueva.
6. Cada superadministrador elige cómo se entera: correo, el de por defecto, SMS o nada, con un aviso
   por hora como máximo, sin datos de la persona.
7. Una solicitud se borra 365 días después de su último mensaje.

## Consecuencias

- Un producto adopta el contacto con los archivos canónicos, su migración y cinco archivos que
  completa; uno que no lo adopta no cambia.
- El formulario y la pantalla se ven como el resto de cada producto, y cada uno los escribe.
- El aviso agrupado cuida el límite de SMS del producto, que comparten los códigos para entrar.

## Descartado

- **La plantilla trae también el formulario o la pantalla:** la plantilla de SvelteKit no trae
  pantallas, y cada producto tendría que adaptarlas a su landing y a su panel.
- **Obligatorio en todo servidor con cuentas:** todos los repositorios quedaban en rojo hasta
  adoptarlo, también los que no tienen landing.
- **Un captcha propio o de terceros:** una dependencia, o un tercero que carga la página y cambia el
  aviso de privacidad; y los captchas son una barrera de accesibilidad.
- **Un aviso por cada mensaje:** una ráfaga de spam que pase el filtro se vuelve una ráfaga de avisos.
