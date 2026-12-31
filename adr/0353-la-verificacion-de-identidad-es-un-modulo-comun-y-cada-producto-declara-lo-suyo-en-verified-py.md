# ADR-0353 · La verificación de identidad es un módulo común, y cada producto declara lo suyo en `verified.py`

- **Estado:** Aceptada el 2026-12-30 por el usuario, en los puntos 1 a 6. Se eligió al construirlo *(propuesta)*: los
  puntos 7 a 19
- **Fecha:** 2026-12-30
- **Alcance:** [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Verificación»; [`plataformas/sveltekit.md`](../plataformas/sveltekit.md),
  «Verificación»; [`plataformas/flutter.md`](../plataformas/flutter.md), «Verificación»; `stack.md`; `plantilla/server/`;
  `plantilla/verification/`; `scripts/infra/verification.sh` y `verification-app.sh`; `scripts/verificar.py`

## Contexto

Dos productos comprobaban quién es una persona, cada uno con sus tablas, sus estados y su cola, y otros lo van a
necesitar. El plan está en [verificacion_de_identidad.md](../../equipaggio/docs/planes/verificacion_de_identidad.md) de
Equipaggio, y su fase 1, en [pendientes/32](../pendientes/32-verificacion-de-identidad.md).

El barrido de `services/files.py` no fijaba un alcance, y fallaba al leer una tabla `_file` con RLS. Comprobado con
`test_the_sweep_keeps_the_photos_of_every_tenant` sobre el archivo anterior: `invalid input syntax for type uuid`.

## Decisión

1. El módulo entero del servidor es común: tablas, estados, cola, permisos, rutas y borrado. Es opcional: lo lleva el
   servidor que tiene `routers/verifications.py`.
2. Lo propio de cada producto va en `services/verified.py`: qué documentos y fotos pide en cada país, cuánto vale una
   aprobación, cuánto guarda las fotos y qué hace con la decisión.
3. Las fotos y la decisión quedan en el servidor de cada producto, y se respaldan como los demás archivos.
4. Las fotos de una rechazada o sin terminar llevan el mismo plazo que las de una aprobada.
5. En la web la foto se toma con `getUserMedia`, y en Flutter, con `camera`, las dos con un marco.
6. La plantilla trae la pantalla del operador y una básica para la persona, que cada producto adapta. Cambia lo que el [ADR-0319](0319-la-plantilla-trae-la-api-del-contacto-y-cada-producto-hace-su-formulario-y-su-pantalla.md)
   descartó para el contacto: aquí la cámara y sus errores son lo difícil.
7. La decisión y lo que significa en el producto van en la misma transacción: si `decided` falla, no se decidió nada.
8. Decide quien tiene el permiso `verify`, en su tenant y su división, y nunca sobre sí mismo.
9. Una cuenta tiene a lo sumo una verificación abierta, y la aprobada sigue valiendo mientras otra espera.
10. Enviar y decidir son `PUT`: el cliente los reintenta sin repetir el efecto.
11. Una cuenta manda a lo sumo 60 imágenes por hora: cada una ocupa disco hasta el barrido.
12. `verificar.py` falla si `verified.py` es igual al de la plantilla: el producto no declaró su plazo ni sus documentos.
13. El barrido cruza los tenants con el alcance de la plataforma, dentro de `services/files.py`.
14. En la web son canónicos la cámara, el recorte de la foto y lo que lleva una decisión. Las pantallas, sus textos y el
    cliente de la API son punto de partida: cada producto ya tiene los suyos.
15. Los archivos de la web van en `plantilla/verification/`, y no en `plantilla/sveltekit/`, que «Crear esqueleto» de
    Consola copia entera a toda web nueva.
16. La foto es lo que muestra el recuadro, sin espejo, de hasta 2000 px por lado: la persona manda lo que vio, y el
    documento ocupa casi toda la foto.
17. `scripts/infra/verification.sh` arma un producto mínimo con la plantilla y lo prueba entero en un navegador, y con
    `serve` lo deja corriendo para probarlo a mano. `verification-app.sh` hace lo mismo con la app de Flutter, y arma un
    APK que usa ese servidor.
18. En Flutter son canónicos el servicio de la cámara, el recorte, el repositorio, el controlador del visor y los
    ViewModels. Las pruebas no: importan el paquete por su nombre, que cambia en cada app.
19. `stack.md` suma `image`, que recorta y escribe el JPEG: el motor de Flutter dibuja la foto, y solo escribe PNG.

## Consecuencias

- Un producto adopta el módulo con sus archivos canónicos, su migración, un permiso y `verified.py`.
- `services/files.py` cambia para todos los servidores: cada repositorio lo copia otra vez.
- El módulo pide las cuentas de Canone. Un servidor con cuentas propias pasa antes a ellas.
- Quien decide ve solo lo enviado: un borrador es de su persona.
- Quien decide pide cada foto en `/files/{fileId}`, y la persona la manda a `/photos/{photo}`: con el mismo prefijo, OpenAPI
  toma las dos rutas por una, y `swagger_parser` rechaza el documento.
- Un producto que deja la fila de una cuenta borrada, con `erasing`, borra ahí sus verificaciones.

## Descartado

- **Compartir solo la subida de fotos:** cada producto repite los estados, la cola, los permisos y el borrado.
- **Guardar las fotos en Equipaggio:** una filtración expone las de todos los productos, y la decisión deja de ir en la
  transacción de su efecto.
- **Un plazo único para las fotos:** cada producto las necesita por un tiempo distinto.
