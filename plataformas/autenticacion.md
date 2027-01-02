# Autenticación

Cómo se registra una cuenta, cómo entra y cómo mantiene su sesión: lo que hace el servidor y lo que cumplen con él sus clientes. Lo propio de cada cliente va en su página.

## Código de autorización

Estándares: [RFC 6749](../fuentes/rfc/rfc6749.txt), [RFC 7636](../fuentes/rfc/rfc7636.txt), [RFC 8252](../fuentes/rfc/rfc8252.txt) y [RFC 9700](../fuentes/rfc/rfc9700.txt).

Vale si el producto usa la passkey: la página de autorización la pide.

- Una app usa la passkey con la API de su sistema: una de Android, con Credential Manager, y una de Flutter o de Flet en el teléfono, en Windows o en macOS, con el plugin `passkey` de la plantilla, que llama a Credential Manager en Android, a AuthenticationServices en iOS y en macOS y a la API de WebAuthn en Windows. Una app de Linux o de Qt la usa en el navegador del sistema, que le devuelve un código de autorización.
- Una app que corre en el navegador hace el flujo por el servidor, en su misma pestaña: abre un endpoint del servidor que crea el `state` y el `code_verifier` y redirige a la petición de autorización, y la URI de retorno es otro endpoint del servidor, que canjea el código, deja la cookie de sesión de la web y vuelve a la app con un 303.
- En ese flujo, el endpoint que lo inicia guarda el `state` y el `code_verifier` en Valkey, bajo un id que deja en una cookie `__Host-` `Secure`, `HttpOnly` y `SameSite=Strict`, y el endpoint de retorno los toma una sola vez y borra la cookie.
- El código vive en Valkey, con la cuenta.
- Una app de escritorio recibe el retorno solo en `http://127.0.0.1:{puerto}/<ruta>`, y no en `[::1]`: toda máquina de escritorio tiene loopback IPv4.
- El servidor sirve la página de autorización en `GET /api/auth/authorize`, con su estilo y su script en la misma página y el texto traducido con su catálogo. La petición espera en Valkey 10 minutos la passkey, que la página manda a `POST /api/auth/authorize`; el servidor responde la URI de retorno con el código, y la página va a ella.
- Las páginas del servidor toman los colores de `brand/tokens/`: los del tema inicial, en el modo del sistema o en el único del producto. Son `CSS` de `colors.py`, que genera `scripts/tokens.py`.
- Los clientes son la constante `CLIENTS` de `clients.py`, cada `client_id` con sus URI de retorno. La web es el cliente `web`, con una sola URI de retorno: `https://<dominio>/api/auth/web/return`.
- El flujo de la web empieza en `GET /api/auth/web/start?surface=<superficie>`, desde `web` o `panel`, su cookie es `__Host-flow`, y al volver va a `/<superficie>/`. Sin una de esas dos superficies, muestra el error en el navegador y no deja la cookie.
- Un `client_id` o una `redirect_uri` repetidos muestran el error en el navegador y no redirigen: no se sabe a dónde volver.
- El endpoint de autorización autentica al usuario en cada petición, aunque el navegador tenga abierta una sesión de la web ([RFC 8252 §8.6](../fuentes/rfc/rfc8252.txt)).
- La petición de autorización lleva `code_challenge` con `code_challenge_method` `S256`. Sin él, o con `plain`, responde `invalid_request` ([RFC 7636 §4.2](../fuentes/rfc/rfc7636.txt) y [§4.4.1](../fuentes/rfc/rfc7636.txt)).
- El código son 256 bits aleatorios, vence a los 10 minutos, queda ligado al `client_id` y a la URI de retorno, y vale una sola vez. Al canjearlo queda marcado como usado, con el id de la sesión que creó, y presentarlo de nuevo responde `invalid_grant` y borra esa sesión ([RFC 6749 §4.1.2](../fuentes/rfc/rfc6749.txt) y [§10.10](../fuentes/rfc/rfc6749.txt)).
- Los endpoints no usan `scope`: una petición que lo trae responde `invalid_scope`, y el token da el acceso entero de la cuenta ([RFC 6749 §3.3](../fuentes/rfc/rfc6749.txt), [§4.1.2.1](../fuentes/rfc/rfc6749.txt) y [§5.2](../fuentes/rfc/rfc6749.txt)).
- El endpoint de autorización acepta `GET`, y el de token, solo `POST` en `application/x-www-form-urlencoded` ([RFC 6749 §3.1](../fuentes/rfc/rfc6749.txt), [§3.2](../fuentes/rfc/rfc6749.txt) y [§4.1.3](../fuentes/rfc/rfc6749.txt)).
- `response_type` es `code`, y otro valor responde `unsupported_response_type` ([RFC 6749 §3.1.1](../fuentes/rfc/rfc6749.txt) y [§4.1.2.1](../fuentes/rfc/rfc6749.txt)).
- El canje responde un 200 en JSON con `access_token`, `token_type` `Bearer`, `expires_in` con lo que dura el token de acceso y `refresh_token`, y con `Cache-Control: no-store` y `Pragma: no-cache` ([RFC 6749 §5.1](../fuentes/rfc/rfc6749.txt)).
- Una app de escritorio abre el puerto en la interfaz de loopback al empezar la petición y lo cierra al recibir la respuesta ([RFC 8252 §8.3](../fuentes/rfc/rfc8252.txt)).
- La app abre la petición de autorización en el navegador del sistema, y nunca en un web-view ([RFC 8252 §5](../fuentes/rfc/rfc8252.txt), [§6](../fuentes/rfc/rfc8252.txt) y [§8.12](../fuentes/rfc/rfc8252.txt)).
- La página de autorización no carga recursos ni enlaces de otros sitios ([RFC 9700 §4.2.4](../fuentes/rfc/rfc9700.txt)).
- Quien inicia el flujo crea el `code_verifier` con 32 bytes aleatorios en base64url ([RFC 7636 §4.1](../fuentes/rfc/rfc7636.txt) y [§7.1](../fuentes/rfc/rfc7636.txt)).
- La app manda un `state` aleatorio y rechaza la respuesta que no llega a la URI de retorno o con el `state` de su petición ([RFC 8252 §8.9](../fuentes/rfc/rfc8252.txt) y [§8.10](../fuentes/rfc/rfc8252.txt)).
- La app es un cliente público: está registrada en el servidor con su `client_id` y su URI de retorno completa, y no tiene secreto ([RFC 8252 §8.4](../fuentes/rfc/rfc8252.txt) y [§8.5](../fuentes/rfc/rfc8252.txt)).
- El servidor compara la URI de retorno con la registrada como cadena exacta, salvo el puerto de una URI de loopback, que acepta cualquiera ([RFC 8252 §7.3](../fuentes/rfc/rfc8252.txt) y [§8.4](../fuentes/rfc/rfc8252.txt)).
- Una petición de autorización sin `client_id`, o con un `client_id` o una URI de retorno que no son los registrados, muestra el error en el navegador y no redirige ([RFC 6749 §3.1.2.4](../fuentes/rfc/rfc6749.txt) y [§4.1.2.1](../fuentes/rfc/rfc6749.txt)).
- Los dos endpoints toman un parámetro sin valor como ausente e ignoran el que no conocen. Uno repetido, o uno obligatorio que falta, responde `invalid_request`, nunca 422 ([RFC 6749 §3.1](../fuentes/rfc/rfc6749.txt), [§3.2](../fuentes/rfc/rfc6749.txt), [§4.1.2.1](../fuentes/rfc/rfc6749.txt) y [§5.2](../fuentes/rfc/rfc6749.txt)).
- El canje lleva `grant_type=authorization_code`, el `code`, el `client_id` del código y, si la petición de autorización llevó `redirect_uri`, la misma. Responde `invalid_grant` si el `client_id` o la URI de retorno no coinciden ([RFC 6749 §4.1.3](../fuentes/rfc/rfc6749.txt) y [§5.2](../fuentes/rfc/rfc6749.txt)).
- El canje lleva el `code_verifier`, y responde `invalid_grant` si su SHA-256 en base64url no es el `code_challenge` ([RFC 7636 §4.5](../fuentes/rfc/rfc7636.txt) y [§4.6](../fuentes/rfc/rfc7636.txt)).
- Un error del endpoint de token es un 400 en JSON con `error`, uno de los códigos de su lista ([RFC 6749 §5.2](../fuentes/rfc/rfc6749.txt)).
- Una respuesta que redirige después de recibir una credencial usa 303, nunca 307 ([RFC 9700 §4.12](../fuentes/rfc/rfc9700.txt)).
- Ni el servidor ni la web redirigen a una URL que llega en un parámetro y no está registrada ([RFC 9700 §2.1](../fuentes/rfc/rfc9700.txt) y [§4.11.1](../fuentes/rfc/rfc9700.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `clients.py`, `pages.py`, `translations.py`, `schemas/authorization.py`, `routers/authorization.py`, `services/authorization.py`, `services/clients.py` y `tests/test_authorization.py`.

## Código por SMS

Estándar: [NIST SP 800-63B-4](../fuentes/nist/sp800-63b-4.txt).

Las reglas del código para entrar valen si el producto lo usa; las demás, para todo SMS que lleva un código.

- El número viaja y se guarda con `+`, el código de país y solo dígitos.
- El servidor valida el número con `phonenumbers`.
- Si un cliente es una app de Android, su hash va en la penúltima línea del SMS.
- El host de la línea del código es el de la web donde se escribe el código: el `Host` de la petición que pide el código, que tiene que ser `domain`. Otro responde 400.
- El hash de cada app de Android es `sms_hashes` de `Settings`, por la pieza de su `User-Agent`: cambia con la llave que firma la app.
- Un teléfono de revisión es un número ficticio con un código fijo, para quien revisa una app en una tienda y no recibe el SMS: Google Play pide credenciales reutilizables que salten el código de un solo uso. [Google Play](https://support.google.com/googleplay/android-developer/answer/15748846)
- Los teléfonos de revisión son `review_codes` de `Settings`, cada número con su código, y `{}` sin ninguno. A un teléfono de revisión no le sale ningún SMS, y su código vale para entrar, registrarse y recuperar la cuenta, con los mismos límites y fallos que cualquier otro.
- El número de un teléfono de revisión no existe, como los 555-0100 a 555-0199 de Norteamérica, y su código de 6 dígitos se elige al azar. [Firebase](https://firebase.google.com/docs/auth/android/phone-auth)
- La landing sirve `https://<dominio>/.well-known/apple-app-site-association` como archivo estático, desde `static/.well-known/apple-app-site-association`, y una app de iOS declara `<dominio>` entre sus dominios asociados. [Apple](https://developer.apple.com/documentation/security/enabling-autofill-for-domain-bound-sms-codes)
- Cada número recibe un SMS por minuto, hasta 5 por hora y hasta 10 por día. No hay un límite por IP: la gente de un mismo lugar comparte la suya, y el total de SMS del producto lo limita Equipaggio.
- El código para entrar sigue las reglas del de [Recuperación](#recuperación).
- El código para entrar se pide en `POST /api/auth/sms/code` con el teléfono, y abre la sesión por `POST /api/auth/sms/cookie` o `/token` con el teléfono y el código.
- Los 404 de la solicitud del código para entrar cuentan con los de la solicitud del código de recuperación para bloquear la IP.
- El teléfono es el autenticador del código para entrar: sus fallos viven en la tabla `phone`, una fila por cuenta con teléfono, que escribe con el número, en su transacción, quien lo pone: el registro, el administrador o el cambio de teléfono. Una cuenta con número sin su fila responde 500, no 404.
- Con el teléfono deshabilitado, pedir el código para entrar responde 403 de tipo `authenticator-disabled`, y antes de su espera, 429: el SMS sale a un teléfono habilitado y fuera de su espera.
- El teléfono se vuelve a habilitar por `POST /api/account/phone/enable`, que responde 409 si la cuenta no tiene.
- Si el producto usa la passkey, el [superadministrador](#superadministrador) que pide el código para entrar o para volver a autenticarse recibe 403. Un código equivocado cuenta su fallo como en cualquier cuenta, y uno correcto responde 403.
- Cada fallo del código para entrar cuenta entre los fallos consecutivos del teléfono, y un código nuevo no los reinicia ([NIST SP 800-63B-4 §3.1.3.2](../fuentes/nist/sp800-63b-4.txt)).
- Cambiar el teléfono pone en cero sus fallos y lo vuelve a habilitar ([NIST SP 800-63B-4 §3.2.2](../fuentes/nist/sp800-63b-4.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/phone.py`, `routers/sms.py`, `services/sms.py` y `tests/test_sms.py`.

## Contraseñas

Estándares: de ASVS 5.0, los capítulos [V6 *Authentication*](../fuentes/owasp/ASVS_V6_Authentication.md) y [V7 *Session Management*](../fuentes/owasp/ASVS_V7_Session_Management.md).

Vale si el producto usa la contraseña.

- La contraseña la elige el titular.
- El login con contraseña identifica la cuenta con su correo o con su teléfono, uno solo.
- La lista de bloqueo es un archivo del servidor, `blocklist.txt`: las contraseñas de 8 caracteres o más de la lista de las 100.000 más usadas en las filtraciones de Have I Been Pwned, que publicó el NCSC del Reino Unido. `scripts/bloqueo.py` de Canone la deriva de `fuentes/`, y se copia sin editar.
- La contraseña se compara entera contra la lista, sin distinguir mayúsculas: en NFC y con `casefold`.
- Una contraseña tiene a lo sumo 128 caracteres.
- Una contraseña de la lista se rechaza con 422 de tipo `password-blocked`, y una corta o larga, con 422 de tipo `validation`.
- La contraseña se agrega o se cambia por `PUT /api/account/password`, que responde 201 si la cuenta no tenía.
- Cambiar la contraseña pone en cero sus fallos y la vuelve a habilitar: es otro secreto.
- Si el producto usa la passkey, el [superadministrador](#superadministrador) que intenta agregar una contraseña recibe 403.
- Una contraseña se guarda con `PasswordHash.recommended()` de pwdlib: Argon2id con 64 MiB, 3 pasadas y 4 carriles.
- Al medir el largo de una contraseña, cada punto de código cuenta como un carácter.
- La contraseña se normaliza a NFC antes del hash y al verificarla: el mismo texto escrito en otro dispositivo puede llegar en otra forma Unicode.
- El cliente muestra una guía para elegir una contraseña fuerte, que avisa que un carácter fuera de ASCII puede escribirse distinto en otro dispositivo. Al rechazar una de la lista de bloqueo, dice por qué y repite la guía.
- Toda contraseña tiene al menos 8 caracteres ([ASVS 5.0 §6.2.1](../fuentes/owasp/ASVS_V6_Authentication.md)).
- El campo de la contraseña la oculta y ofrece mostrarla entera mientras se escribe ([ASVS 5.0 §6.2.6](../fuentes/owasp/ASVS_V6_Authentication.md)).
- Después de cambiar o restablecer la contraseña, o de recuperar la cuenta, la app ofrece cerrar las demás sesiones ([ASVS 5.0 §7.4.3](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- Una contraseña admite cualquier carácter, sin reglas de composición ([ASVS 5.0 §6.2.5](../fuentes/owasp/ASVS_V6_Authentication.md)).
- El servidor admite contraseñas de al menos 64 caracteres ([ASVS 5.0 §6.2.9](../fuentes/owasp/ASVS_V6_Authentication.md)).
- Crear o cambiar una contraseña la compara contra la lista de bloqueo, que tiene al menos las 3000 contraseñas más comunes de 8 caracteres o más, sacadas de filtraciones ([ASVS 5.0 §6.2.4](../fuentes/owasp/ASVS_V6_Authentication.md) y [§6.2.12](../fuentes/owasp/ASVS_V6_Authentication.md)).
- El servidor verifica la contraseña tal como llega, salvo la normalización a NFC, sin truncarla ni cambiar sus mayúsculas ([ASVS 5.0 §6.2.8](../fuentes/owasp/ASVS_V6_Authentication.md)).
- El campo de la contraseña admite pegar, el autocompletado del navegador y los gestores de contraseñas ([ASVS 5.0 §6.2.7](../fuentes/owasp/ASVS_V6_Authentication.md)).
- No hay cambio periódico de la contraseña, ni pistas, ni preguntas de seguridad ([ASVS 5.0 §6.2.10](../fuentes/owasp/ASVS_V6_Authentication.md) y [§6.4.2](../fuentes/owasp/ASVS_V6_Authentication.md)).

Plantilla: de [plantilla/server/](../plantilla/server/), `blocklist.txt`, `routers/password.py`, `services/passwords.py` y `tests/test_passwords.py`; de Canone, [scripts/bloqueo.py](../scripts/bloqueo.py).

## Cuentas

Estándares: [NIST SP 800-63B-4](../fuentes/nist/sp800-63b-4.txt) y el capítulo [V7 *Session Management*](../fuentes/owasp/ASVS_V7_Session_Management.md) de ASVS 5.0.

- El correo y el teléfono identifican la cuenta: cada uno pertenece a una sola, y el registro responde 409 si la cuenta ya existe. En un producto con tenants, a una sola de cada tenant ([Tenants](#tenants)).
- La cuenta tiene un rol en `role`, uno de `Role` de `enums.py`, que el repositorio completa con los suyos: lleva siempre `superadmin`, que define Canone, y `user`, sin permisos, el de la cuenta que se registra sola o espera su aprobación. Qué puede hacer cada rol está en [Roles y permisos](#roles-y-permisos). Un rol que no está en `Role` responde 422.
- El servidor pasa el correo a minúsculas al recibirlo, y así lo guarda, lo compara y le envía.
- Una cuenta no tiene nombre de usuario.
- Una IP que recibe 10 respuestas 409 del registro en 15 minutos queda bloqueada 30 minutos.
- El registro pide el código en `POST /api/auth/register/code`, que ya responde 409 si la cuenta existe, y las opciones de la passkey en `POST /api/auth/register/options`, con un user handle nuevo.
- El registro lleva el código y el primer autenticador en la misma petición: una passkey o una contraseña, de las que usa el producto. El primer [superadministrador](#superadministrador) lleva el código de instalación en lugar del código. Abre la sesión por `POST /api/auth/register/cookie` o `/token`, como un login. Si el producto usa el código por SMS, una cuenta con teléfono puede registrarse sin autenticador: entra con ese código. Sin autenticador, una cuenta con correo, o una con teléfono en un producto sin el código por SMS, responde 422.
- El registro verifica la passkey antes que el código: una ceremonia que falla no gasta un intento del código.
- El correo se cambia pidiendo el código para el nuevo en `POST /api/account/email/code` y presentándolo en `PUT /api/account/email`, y el teléfono, en `POST /api/account/phone/code` y `PUT /api/account/phone`. Un correo o un teléfono que tiene otra cuenta responde 409.
- Volver a autenticarse es un paso aparte, con la sesión abierta: `POST /api/auth/reauth/options` lista en `allowCredentials` las passkeys de la cuenta, `POST /api/auth/reauth/sms/code` envía el código al teléfono de la cuenta, o responde 409 si no tiene, y `POST /api/auth/reauth/passkey`, `/reauth/password` y `/reauth/sms` verifican una credencial de la cuenta de la sesión. Renuevan la misma fila, escriben su `authenticated_at` y responden como se presenta la sesión: los tokens nuevos de una app, o la cookie nueva de la web.
- Una operación que pide volver a autenticarse lo acepta durante 5 minutos desde `authenticated_at`; después responde 403 de tipo `reauthentication-required`.
- El aviso dice a quién escribir con `contact` de `Settings`, y va en el idioma de la cuenta. El push va en el idioma del dispositivo, con el asunto del correo en `title` y su texto en `body`.
- El push de un aviso abre `/account`, la pantalla de la cuenta en cada cliente, y va por el canal `security` de Android.
- El push de un aviso va a todas las sesiones vigentes, también a la que hizo el cambio y a las que el cambio cierra.
- Registrarse no avisa: la passkey se vincula a una cuenta que acaba de nacer.
- El correo y el teléfono se cambian desde una sesión abierta, con un código enviado al nuevo, y el viejo recibe un aviso.
- El titular ve en la app cada intento fallido y cada autenticador deshabilitado.
- `GET /api/account` responde la cuenta: su correo, su teléfono, su rol, su creación, y cuándo cambió y cuándo se deshabilitó la contraseña o el teléfono.
- `GET /api/account/failures` responde los intentos fallidos de la cuenta en `event_log`, del más nuevo al más viejo: los `authn_login_fail` y los `authn_token_reuse`, cada uno con su hora, la credencial que falló, el id de la passkey si fue una, la IP y el user agent.
- Volver a habilitar un autenticador pone en cero sus fallos. Uno que no está deshabilitado queda como está.
- La contraseña se vuelve a habilitar al cambiarla o al restablecerla.
- El titular borra su cuenta por `DELETE /api/account`. La app le advierte antes qué pierde y le pide confirmar, y si algo suyo sigue en curso, le recomienda esperar: borrarla es decisión suya, y el servidor no la condiciona.
- Si la historia del producto nombra la cuenta, su fila queda vacía en lugar de borrarse: sin correo, sin teléfono, sin autenticadores y con `erased_at`. Nadie la lista, la habilita ni entra con ella. Lo decide `erasing`, que responde si la fila queda y quita los datos del titular que guarda el producto ([ADR-0326](../adr/0326-la-direccion-de-una-cuenta-borrada-queda-retenida-hasta-que-la-liberan.md)).
- El repositorio declara en `HOLD_ADDRESSES` de `methods.py` si retiene el correo y el teléfono de una cuenta borrada. Con `True`, `held_address` guarda su SHA-256, con su tenant y su fecha, y registrarse, darse de alta o cambiar una cuenta a esa dirección responde 409 de tipo `address-held`, que manda a escribir al administrador. Rechazar una cuenta que esperaba su aprobación no retiene nada.
- Quien tiene `approve` en todo su tenant, o un superadministrador, busca la dirección en `GET /api/held-addresses` con `email` o `phone`, que responde cuándo se borró la cuenta, y la libera por `DELETE /api/held-addresses/{id}`, después de volver a autenticarse. La dirección liberada se registra en una cuenta nueva, sin los datos de la anterior, y si esa cuenta también se borra, queda retenida otra vez.
- Lo que el producto tiene que hacer al borrar o deshabilitar una cuenta, y que la base no borra en cascada, lo declara el repositorio en `erasing` y `disabling` de `services/cleanup.py`. `account.erase`, el camino de los dos borrados, llama a `erasing` antes de borrar o vaciar la fila, y `accounts.disable` llama a `disabling` antes de deshabilitarla, los dos en la transacción de la petición y antes del aviso: si fallan, la cuenta queda como estaba y nadie recibe el aviso. La plantilla los trae sin nada que hacer ([ADR-0288](../adr/0288-el-producto-completa-lo-que-pasa-al-borrar-o-deshabilitar-una-cuenta.md)).
- Una cuenta deshabilitada tiene `disabled_at` y conserva su correo y su teléfono. Pierde sus passkeys, su contraseña, su código guardado, los fallos de sus caminos de recuperación, su recuperación pendiente y sus sesiones.
- Pedir o presentar el código por SMS o el de recuperación de una cuenta deshabilitada responde 403 de tipo `account-disabled`. El canje de un código de autorización responde `invalid_grant`, y una sesión suya no vale.
- Una cuenta que se vuelve a habilitar no recupera lo que perdió: el titular entra con el código por SMS, si el producto lo usa, o la recupera.
- Un autenticador deshabilitado cierra solo el login con él: las sesiones abiertas siguen.
- Un login con un autenticador deshabilitado responde 403, de tipo `authenticator-disabled`, sin verificar la credencial.
- Los fallos consecutivos y la hora del siguiente intento viven en la base.
- Cada repositorio elige qué métodos para entrar usa su producto: la passkey, el código por SMS y la contraseña, en cualquier combinación.
- El repositorio declara sus métodos en `METHODS` de `methods.py`. El servidor monta solo las rutas de esos métodos, y el registro acepta solo esos: un método que el producto no usa no tiene rutas que un atacante pueda llamar.
- El repositorio declara en `OPEN_REGISTRATION` de `methods.py` si se registra cualquiera que tenga un correo o un teléfono. Con el registro cerrado, el servidor no monta `POST /api/auth/register/code`, un registro con un código responde 403 antes de verificar la passkey, y solo se registra el primer [superadministrador](#superadministrador), con el código de instalación: las demás cuentas nacen de una [invitación](#invitaciones) o del enlace de un [tenant](#tenants).
- Cada pieza ofrece los métodos del producto que elige su repositorio, entre los que tiene su plataforma según la tabla de esta sección, y su `arquitectura/` dice cuáles: el público de cada pieza no necesita lo mismo, como una app cuyas cuentas no guardan nada que valga robar y un panel de administración.
- El repositorio declara en `USER_METHODS` de `methods.py` los métodos de una cuenta que no es [superadministrador](#superadministrador), entre los de `METHODS`: los que ofrecen las piezas que usa. El superadministrador tiene solo la passkey si el producto la usa, y si no, todos los métodos del producto (`authenticators.of`).
- Una cuenta vincula, registra y recupera solo los autenticadores de su rol, y entra o vuelve a autenticarse solo con los métodos de su rol. Otro método responde 403.
- La pantalla para entrar ofrece primero la passkey, si la pieza la ofrece y el dispositivo la tiene, y luego los demás métodos de la pieza, entre los que elige el usuario.
- Una app con más de un método guarda en el dispositivo el último con que entró, y lo ofrece primero la próxima vez.
- Una cuenta entra con los métodos del producto: una passkey, una contraseña o un código por SMS ([NIST SP 800-63B-4 §2.1.1](../fuentes/nist/sp800-63b-4.txt)).
- Las direcciones de aviso son el correo, el teléfono y el push a cada app y a cada web con sesión abierta ([NIST SP 800-63B-4 §4.6](../fuentes/nist/sp800-63b-4.txt)).
- Desde el quinto fallo consecutivo, el siguiente intento espera 30 segundos, que se duplican con cada fallo hasta una hora, y un intento antes de tiempo responde 429 ([NIST SP 800-63B-4 §3.2.2](../fuentes/nist/sp800-63b-4.txt)).
- Cada autenticador guarda cuándo se vinculó y cuándo cambió, y cada uno de esos eventos va al registro de eventos con su IP y su user agent ([NIST SP 800-63B-4 §4.1](../fuentes/nist/sp800-63b-4.txt)).
- Un inicio de sesión exitoso pone en cero los fallos de los autenticadores que usó ([NIST SP 800-63B-4 §3.2.2](../fuentes/nist/sp800-63b-4.txt)).
- Una cuenta se registra con un correo o con un teléfono, verificado con un código como el de [Recuperación](#recuperación), salvo el primer [superadministrador](#superadministrador). La dirección de una [invitación](#invitaciones) la verifica el enlace que recibió ([NIST SP 800-63B-4 §4.2.1.2](../fuentes/nist/sp800-63b-4.txt)).
- Una cuenta puede tener un correo, un teléfono, varias passkeys y una contraseña ([NIST SP 800-63B-4 §4.1.2.1](../fuentes/nist/sp800-63b-4.txt) y [§4.2.1.2](../fuentes/nist/sp800-63b-4.txt)).
- Agregar, borrar o volver a habilitar una passkey, agregar o cambiar la contraseña, volver a habilitar el teléfono y cambiar el correo o el teléfono piden volver a autenticarse en ese momento ([ASVS 5.0 §7.5.1](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- Borrar la cuenta pide volver a autenticarse en ese momento ([ASVS 5.0 §7.5.3](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- Vincular, volver a habilitar, cambiar o borrar un autenticador, recuperar la cuenta y deshabilitarla o borrarla, avisa a todas las direcciones de aviso. El aviso dice qué hacer, y a quién escribir, si el titular no lo hizo ([NIST SP 800-63B-4 §4.1.2.1](../fuentes/nist/sp800-63b-4.txt), [§4.2.3](../fuentes/nist/sp800-63b-4.txt), [§4.5](../fuentes/nist/sp800-63b-4.txt) y [§4.6](../fuentes/nist/sp800-63b-4.txt)).
- Un autenticador se deshabilita a los 100 fallos consecutivos. Si los fallos involucran dos autenticadores, se deshabilitan los dos ([NIST SP 800-63B-4 §3.2.2](../fuentes/nist/sp800-63b-4.txt)).
- El titular vuelve a habilitarlo, que es vincularlo de nuevo, desde una sesión abierta o, si es la contraseña, restableciéndola ([NIST SP 800-63B-4 §3.2.2](../fuentes/nist/sp800-63b-4.txt)).
- El titular invalida en el acto un autenticador perdido o robado, borrando la passkey o cambiando el teléfono, y la app le explica cómo protegerlos ([NIST SP 800-63B-4 §3.2.1](../fuentes/nist/sp800-63b-4.txt) y [§4.3](../fuentes/nist/sp800-63b-4.txt)).
- Una cuenta que se borra o se deshabilita pierde en el momento sus autenticadores ([NIST SP 800-63B-4 §4.5](../fuentes/nist/sp800-63b-4.txt)).
- Una cuenta que se borra o se deshabilita pierde en el momento sus sesiones ([ASVS 5.0 §7.4.2](../fuentes/owasp/ASVS_V7_Session_Management.md)).

Qué métodos puede ofrecer cada pieza en su plataforma:

| Pieza | Passkey | Contraseña | Código por SMS |
| :--- | :--- | :--- | :--- |
| La web | Sí | Sí | Sí, con WebOTP |
| Una app de Flutter o de Flet, en la web | Sí, en la misma pestaña | Sí | Sí, con WebOTP |
| Una app de Android | Sí | Sí | Sí, se completa solo |
| Una app de Flutter o de Flet, en el teléfono | Sí | Sí | Sí, se completa solo |
| Una app de Flutter o de Flet, en Windows o en macOS | Sí | Sí | Sí |
| Una app de Flutter o de Flet en Linux, o de Qt | Sí, por el navegador del sistema | Sí | Sí |

Plantilla: de [plantilla/server/](../plantilla/server/), `methods.py`, `models/account/throttled.py`, `schemas/account.py`, `routers/account.py`, `services/authenticators.py`, `services/registration.py`, `services/account.py`, `services/cleanup.py`, `services/codes.py`, `services/limits.py`, `services/messages.py`, `services/transport.py`, `services/notices.py`, `tests/test_registration.py`, `tests/test_account.py`, `tests/test_messages.py`, `tests/test_transport.py` y `tests/test_methods.py`; `held_address.py` de `models/account/`, y `held_addresses.py` de `schemas/`, `routers/` y `services/`, con `tests/test_held_addresses.py`; y los de [Push](fastapi.md#push): `push.py`, `models/account/push_fid.py`, `models/account/push_subscription.py`, `schemas/fcm.py`, `schemas/web_push.py`, `routers/fcm.py`, `routers/web_push.py`, `services/push.py`, `services/fcm.py`, `services/web_push.py` y `tests/test_push.py`.

## Divisiones

Estándar: el [*Multi-Tenant Application Security Cheat Sheet*](../fuentes/owasp/Multi_Tenant_Security.md) de OWASP.

Una división es una parte de un tenant con gente propia, que no ve lo de las demás, como una empresa de un grupo o una sucursal que se maneja sola. Un producto cuyos tenants no se dividen deja vacío lo de esta sección.

- La tabla `division` existe en todo servidor con cuentas y lleva `id`, `tenant_id`, `name`, `disabled_at`, `created_at` y `updated_at`. Lo demás de una división va en la tabla del producto de lo que es, con la misma clave primaria ([ADR-0349](../adr/0349-un-tenant-se-divide-y-los-permisos-de-cada-rol-se-guardan-en-la-base.md)).
- Una cuenta es de una división, en `account.division_id`, o de todo su tenant, con ese campo nulo. La clave foránea es compuesta, `(division_id, tenant_id)`: la división es del tenant de la cuenta.
- El repositorio declara en `DIVISION_ROLES` de `methods.py` los roles de una división; los demás son de todo el tenant. Dar un rol de división a una cuenta sin ella, o uno de todo el tenant a una cuenta de una división, responde 409.
- Un rol de división en una cuenta sin división no tiene ningún permiso: nunca pasa a alcanzar todo el tenant.
- El repositorio declara en `DIVISION_PERMISSIONS` de `methods.py` los permisos que valen dentro de una división. Los demás alcanzan a todo el tenant, y un rol de división no los tiene aunque `role_permission` lo diga.
- El enlace de una división es el de su tenant con `divisionId`. `GET /api/auth/join/{tenantId}` responde también el nombre de la división, y `POST /api/auth/join/code` y `POST /api/auth/join` llevan los dos ids. La cuenta queda en la división del enlace. El código vale solo con el enlace que lo pidió, y una división deshabilitada, de otro tenant o que no existe responde 404.
- Una división decide si su enlace está abierto, en `division.open_join`, que nace en falso. Abierto, los [roles abiertos](#tenants) que son de una división entran sin aprobación. Cerrado, pedir uno responde 403 sin gastar el código, y quien se da de alta espera. Cerrarlo no saca a nadie.
- Una cuenta de una división con `approve` o `recover` ve y maneja solo las de su división. Una de otra, o de todo el tenant, responde 404, y pedir otra en `GET /api/accounts` responde 403. Quien es de todo el tenant maneja las de todas, y las filtra con `divisionId`.
- Una petición del producto toma la división de la cuenta que verificó, nunca de lo que manda el cliente, que solo puede reducir lo que ve ([Multi-Tenant, *1. Tenant Identification & Context Management*](../fuentes/owasp/Multi_Tenant_Security.md)). El servicio limita a ella lo que lee, lo que cambia y también lo que crea, y lo de otra división responde 404. Lo que es de todo el tenant, una cuenta de una división lo lee y no lo escribe.
- El límite de la división va en el código del servidor, y el de la base sigue siendo el tenant ([postgres.md](postgres.md#aislamiento-por-tenant)).
- El producto pone las rutas que crean y cambian una división: la deshabilita y la habilita con `disable` y `enable` de `services/divisions.py`, y abre y cierra su enlace con `open_link`. Una cuenta de una división deshabilitada no entra, con 403 de tipo `division-disabled`, y deshabilitarla cierra las sesiones de sus cuentas.

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/division.py`, `services/divisions.py`, `DIVISION_ROLES` y `DIVISION_PERMISSIONS` de `methods.py` y `tests/test_divisions.py`.

## Invitaciones

Estándar: el capítulo [V6 *Authentication*](../fuentes/owasp/ASVS_V6_Authentication.md) de ASVS 5.0.

Una invitación da de alta a una persona concreta: quien invita ya la aprobó, y la cuenta nace cuando ella acepta ([ADR-0351](../adr/0351-una-invitacion-crea-la-cuenta-cuando-la-persona-acepta.md)).

- Invita quien puede aprobar: una cuenta de un tenant con `approve`, a su tenant, o solo a su [división](#divisiones) si es de una, y con un rol que da ([Roles y permisos](#roles-y-permisos)); y un superadministrador, a cualquier tenant o sin tenant. Otro superadministrador se invita sin tenant.
- `PUT /api/invitations/{id}` crea la invitación, con el correo o el teléfono de la persona, su rol y lo que pide el producto en `data`, después de volver a autenticarse, y manda el enlace. Repetida responde 200 con la misma y no manda nada. Un id de otra invitación, o una dirección que ya tiene una cuenta o una invitación en ese tenant, responden 409.
- Mientras nadie acepta no hay cuenta: solo la fila de `invitation`, que se borra al aceptar.
- El mensaje dice quién invita, la división o el tenant, y no nombra a la persona: el número puede estar mal escrito. Cuenta en los límites de los códigos de su dirección, y no se repite solo.
- El enlace es `https://<dominio>` con `INVITATION_PAGE` de `methods.py`, y el token en el fragmento, que no llega al registro de ningún servidor. La base guarda solo su SHA-256.
- El enlace vale 7 días. `POST /api/invitations/{id}/send` manda uno nuevo, por otros 7 días y sin fallos, y el anterior deja de valer. `DELETE /api/invitations/{id}` la anula, y `GET /api/invitations` responde las que nadie aceptó, de la más vieja a la más nueva, y cuáles están bloqueadas. Cada una alcanza las invitaciones que quien llama podría crear.
- Una dirección mal escrita se corrige anulando la invitación y creando otra.
- La página del enlace manda el token a `POST /api/auth/invitation`, que responde quién invita, la dirección y el rol. Un enlace que venció, se anuló, se usó, se reemplazó o está bloqueado, o de un tenant o una división deshabilitados, responde 404.
- La persona acepta por `POST /api/auth/invitation/cookie` en la web o `/token` en una app, con su primer autenticador, como el registro, y queda con la sesión abierta. No escribe un código ni su dirección: el enlace que le llegó la verifica. La cuenta nace aprobada, con el tenant, la división y el rol de la invitación.
- El repositorio declara en `methods.py` los datos que escribe quien invita, `InviteData`, y lo que escribe la persona al aceptar, `AcceptData`. `matches` compara los dos, para que quien recibió el enlace por error no entre, y `accepted` guarda los primeros en la tabla del repositorio, en la transacción que crea la cuenta. Un producto que no compara nada los deja como en la plantilla.
- `inviting`, de `methods.py`, rechaza al invitar los datos que el producto no toma, como un número que ya tiene otra persona: no queda invitación ni sale el mensaje.
- Una respuesta que `matches` no acepta responde 400 de tipo `invitation-mismatch`, y la quinta bloquea la invitación hasta que se manda otra vez.
- El token es de 256 bits.
- El token es aleatorio, y deja de valer al usarse ([ASVS 5.0 §6.4.1](../fuentes/owasp/ASVS_V6_Authentication.md)).

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/invitation.py`, `schemas/invitations.py`, `routers/invitations.py`, `services/invitations.py`, `accept` de `services/registration.py`, `INVITATION_PAGE`, `InviteData`, `inviting`, `AcceptData`, `matches` y `accepted` de `methods.py`, `tests/test_invitations.py` y, en `tests/conftest.py`, `INVITE_DATA` y `ACCEPT_DATA`, con lo que `test_invitations.py` escribe en los campos de las dos.

## Passkeys

Estándares: [*Web Authentication Level 3*](../fuentes/w3c/webauthn-3.html) de W3C y [NIST SP 800-63B-4](../fuentes/nist/sp800-63b-4.txt).

Vale si el producto usa la passkey.

- El servidor verifica las passkeys con `verify_registration_response` y `verify_authentication_response` de `webauthn`, de Duo, con `supported_pub_key_algs` igual a `pubKeyCredParams`. La biblioteca no mira el largo del credential ID, `crossOrigin`, `topOrigin`, las extensiones, la atestación que se acepta, que BE sea el guardado ni el user handle, y compara el `signCount` antes que la firma: el servidor comprueba lo que ella no mira, y le pasa el `signCount` en 0 para compararlo él después de la firma, así una aserción falsa no denuncia una passkey clonada. [webauthn 3.0.1](https://raw.githubusercontent.com/duo-labs/py_webauthn/v3.0.1/webauthn/registration/verify_registration_response.py), [webauthn 3.0.1](https://raw.githubusercontent.com/duo-labs/py_webauthn/v3.0.1/webauthn/authentication/verify_authentication_response.py)
- El servidor no pide extensiones.
- Un repositorio con passkey y una web, `web/` o `panel/`, permite `publickey-credentials-create` y `publickey-credentials-get` en su archivo `permissions` ([repositorio.md](../repositorio.md#archivos-del-raíz)): sin ellas, la `Permissions-Policy` que escribe `install.py` las niega, y el navegador rechaza `create()` y `get()` antes de preguntarle al usuario ([*Web Authentication Level 3*, *Permissions Policy integration*](../fuentes/w3c/webauthn-3.html)).
- El cliente le manda al servidor la respuesta de `create()` o de `get()` entera, con `clientExtensionResults` y `transports`.
- La landing sirve `https://<dominio>/.well-known/assetlinks.json` como archivo estático, desde `static/.well-known/assetlinks.json`.
- El dominio es `domain` de `Settings`: cada máquina tiene el suyo.
- La lista de origins es `https://<dominio>` y los `android:apk-key-hash:…` de `app_origins` de `Settings`, los de las llaves que firman las apps de ese despliegue.
- El login con passkey pide antes sus opciones en `POST /api/auth/passkey/options`, y el servidor busca el challenge por el que trae `clientDataJSON`.
- Las passkeys de la cuenta se ven en `GET /api/account/passkeys`, con cuándo se deshabilitó cada una, se vinculan por `PUT /api/account/passkeys/{id}` después de pedir las opciones en `POST /api/account/passkeys/options`, se borran por `DELETE /api/account/passkeys/{id}` y se vuelven a habilitar por `POST /api/account/passkeys/{id}/enable`.
- El challenge de un registro guarda el user handle para el que se pidió: una cuenta nueva toma ese handle, y vincular una passkey exige el de la cuenta.
- Una app de iOS o de macOS declara `webcredentials:<dominio>` en `com.apple.developer.associated-domains`, y la landing sirve `https://<dominio>/.well-known/apple-app-site-association` con el app ID de cada app de iOS y de macOS en `webcredentials`, como archivo estático desde `static/.well-known/apple-app-site-association`.
- En Windows, la app escribe el `clientDataJSON` que firma la API del sistema, con el origin `https://<dominio>`, como un navegador en ese dominio.
- El RP ID es `<dominio>` ([WebAuthn §5.4.2](../fuentes/w3c/webauthn-3.html)).
- Toda passkey es descubrible, con `residentKey` `required` y `requireResidentKey` `true` ([WebAuthn §5.4.4](../fuentes/w3c/webauthn-3.html)).
- `userVerification` es `preferred` ([WebAuthn §5.4.4](../fuentes/w3c/webauthn-3.html) y [§5.5](../fuentes/w3c/webauthn-3.html)).
- `attestation` es `none` ([WebAuthn §5.4.7](../fuentes/w3c/webauthn-3.html)).
- El registro acepta la atestación `none` y la propia, `packed` sin `x5c`, que el navegador entrega aunque se pida `none`. Otra hace fallar el registro ([WebAuthn §5.4.7](../fuentes/w3c/webauthn-3.html) y [§7.1](../fuentes/w3c/webauthn-3.html)).
- Un `clientExtensionResults` que no está vacío hace fallar el registro o el login ([WebAuthn §7.1](../fuentes/w3c/webauthn-3.html), [§7.2](../fuentes/w3c/webauthn-3.html) y [§9.4](../fuentes/w3c/webauthn-3.html)).
- En el registro, el `authData` acepta solo la extensión `credProtect`, con un valor de 1 a 3: Chrome se la pide a la llave por su cuenta al crear una passkey descubrible, y la llave la devuelve. En el login no acepta ninguna. Otra extensión hace fallar la ceremonia y va al registro de eventos con su nombre ([WebAuthn §7.1](../fuentes/w3c/webauthn-3.html), [§7.2](../fuentes/w3c/webauthn-3.html) y [§9.5](../fuentes/w3c/webauthn-3.html)). [Chromium 157.0.8103.79](https://raw.githubusercontent.com/chromium/chromium/157.0.8103.79/content/browser/webauth/authenticator_common_impl.cc), [CTAP 2.1 §12.1](https://fidoalliance.org/specs/fido-v2.1-ps-20210615/fido-client-to-authenticator-protocol-v2.1-ps-errata-20220621.html)
- `rp.name` es el RP ID; `user.name`, el correo o el teléfono de la cuenta, y `user.displayName` va vacío ([WebAuthn §5.4.1](../fuentes/w3c/webauthn-3.html) y [§5.4.3](../fuentes/w3c/webauthn-3.html)).
- `pubKeyCredParams` lleva EdDSA (-8), ES256 (-7) y RS256 (-257), en ese orden ([WebAuthn §5.4](../fuentes/w3c/webauthn-3.html)).
- El user handle son 64 bytes aleatorios que guarda la cuenta, sin datos personales ([WebAuthn §5.4.3](../fuentes/w3c/webauthn-3.html) y [§14.6.1](../fuentes/w3c/webauthn-3.html)).
- El login deja `allowCredentials` vacío. Al volver a autenticarse, `allowCredentials` lista las passkeys de la cuenta, con sus `transports` ([WebAuthn §5.5](../fuentes/w3c/webauthn-3.html)).
- El challenge son 16 bytes aleatorios que genera el servidor, vive en Valkey 10 minutos y se borra al usarlo ([WebAuthn §13.4.3](../fuentes/w3c/webauthn-3.html)).
- Una ceremonia con `crossOrigin` verdadero o con `topOrigin` se rechaza ([WebAuthn §7.1](../fuentes/w3c/webauthn-3.html) y [§7.2](../fuentes/w3c/webauthn-3.html)).
- Si el `signCount` de la aserción o el guardado no es cero y el nuevo no es mayor, el login falla y el titular recibe un aviso: la passkey puede estar clonada ([WebAuthn §6.1.1](../fuentes/w3c/webauthn-3.html) y [§7.2](../fuentes/w3c/webauthn-3.html)).
- El servidor guarda el `signCount` y el `backupState` nuevos después de las demás comprobaciones del login, y `uvInitialized` queda como se registró ([WebAuthn §7.2](../fuentes/w3c/webauthn-3.html)).
- Un credential ID de más de 1023 bytes, o que ya es de otra passkey, hace fallar el registro ([WebAuthn §7.1](../fuentes/w3c/webauthn-3.html)).
- `excludeCredentials` lista las passkeys de la cuenta: dos passkeys de una cuenta no quedan en el mismo autenticador ([WebAuthn §5.4](../fuentes/w3c/webauthn-3.html) y [§13.4.6](../fuentes/w3c/webauthn-3.html)).
- El servidor compara `origin` exacto contra una lista fija: el del dominio y el de cada app que usa la API de su sistema ([WebAuthn §13.4.8](../fuentes/w3c/webauthn-3.html) y [§13.4.9](../fuentes/w3c/webauthn-3.html)).
- Si el `backupState` de una passkey pasa de 1 a 0, la app le pide al titular revisar sus otros autenticadores y, si no tiene otro, agregar uno ([WebAuthn §6.1.3](../fuentes/w3c/webauthn-3.html)).
- Cada passkey guarda su credential ID, su clave pública, `signCount`, `uvInitialized`, `transports`, `backupEligible`, `backupState`, su nombre, su creación y su último uso ([WebAuthn §6.1.3](../fuentes/w3c/webauthn-3.html) y [§7.1](../fuentes/w3c/webauthn-3.html)).
- El titular ve sus passkeys, con su nombre y su último uso, y borra la que quiera: así revoca la de un dispositivo perdido ([NIST SP 800-63B-4 §3.2.1](../fuentes/nist/sp800-63b-4.txt)).
- Cada passkey dice si puede sincronizarse a otros dispositivos, con `backupEligible`, el flag BE: una de Google, de Apple o de un gestor de contraseñas se copia, y una llave de seguridad no. El titular elige dónde la guarda; el servidor acepta las dos ([NIST SP 800-63B-4, Apéndice B](../fuentes/nist/sp800-63b-4.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/passkey.py`, `routers/passkey.py`, `services/passkeys.py`, `services/attestation.py`, `tests/authenticator.py` y `tests/test_passkeys.py`; [plantilla/packages/passkey/](../plantilla/packages/passkey/), con el plugin `passkey` de Flutter y la extensión `flet_passkey` de Flet.

## Recuperación

Estándar: [NIST SP 800-63B-4](../fuentes/nist/sp800-63b-4.txt).

Vale si el producto usa la passkey o la contraseña.

- La solicitud del código es `POST /api/auth/recovery/code`, con el correo o el teléfono. Responde 404 si la cuenta no existe, y una IP que recibe 10 en 15 minutos, contando los del código para entrar, queda bloqueada 30 minutos.
- Cada correo recibe un código por minuto, y hasta 5 por hora. Los SMS siguen los límites de [Código por SMS](#código-por-sms).
- Un código se invalida al tercer intento fallido.
- El código vive en Valkey, y uno nuevo reemplaza al anterior.
- El código vale una sola vez.
- Un código equivocado o vencido responde 400 de tipo `invalid-code`.
- Con el código, cualquier cuenta restablece o agrega la contraseña, en `POST /api/auth/recovery/password`, o vincula una passkey, con las opciones de `POST /api/auth/recovery/options` y la passkey en `POST /api/auth/recovery/passkey`, de los métodos que usa el producto.
- Las opciones verifican el código sin gastarlo, y llevan el user handle y las passkeys de la cuenta en `excludeCredentials`.
- Verificar el código sin gastarlo pone en cero sus intentos.
- `POST /api/auth/recovery/passkey` verifica la passkey antes que el código.
- El titular tiene un código guardado, que crea `PUT /api/account/recovery-code` después de volver a autenticarse. La respuesta lo trae una sola vez, con 201 si la cuenta no tenía o 200 si reemplaza al anterior. Son 80 bits aleatorios, 16 caracteres en base32, y el servidor guarda su hash Argon2. El código se acepta con cualquier caja, con espacios o con guiones.
- La recuperación se aplica en el momento con el código del teléfono, con el código guardado o en una cuenta sin passkey, y responde 204, o 200 con el código guardado nuevo si usó el anterior. Una cuenta con passkey que llega solo con el código del correo la aplica 24 horas después, y responde 202.
- Una recuperación pendiente vive en la tabla `recovery`, una por cuenta, y una nueva la reemplaza. La tarea `recover` la aplica, cada minuto, con su calendario en `TIMERS`. Si al aplicarla la passkey pendiente ya es de otra cuenta, la recuperación se descarta y va al registro de eventos.
- El titular ve la recuperación pendiente en `GET /api/account/recovery`, que responde 404 si no hay, y la cancela con `DELETE /api/account/recovery`. Un inicio de sesión suyo también la cancela.
- Después de recuperar la cuenta, el titular entra con el autenticador nuevo.
- Al [superadministrador](#superadministrador) lo recupera otro superadministrador. Pedir o presentar el código para él responde 403, salvo en el correo o el teléfono que le puso otro superadministrador o la tarea `reset-passkeys`, hasta que entra.
- Como último recurso, para cualquier cuenta y aunque no quede otro superadministrador, quien opera el servidor corre `python -m app.tasks reset-passkeys <correo o teléfono>`: borra en el momento las passkeys de la cuenta y cierra sus sesiones, avisa a todas sus direcciones, deja el evento y escribe en la terminal un código de recuperación para esa dirección. Con él, el titular vincula una passkey nueva, y la recuperación se aplica en el momento porque la cuenta ya no tiene passkeys. El código no viaja por SMS ni por correo, que pueden estar en el dispositivo robado, y quien tiene la máquina ya controla la base ([NIST SP 800-63B-4 §3.2.1](../fuentes/nist/sp800-63b-4.txt) y [§4.2.1](../fuentes/nist/sp800-63b-4.txt)).
- El correo, el teléfono y el código guardado cuentan sus fallos consecutivos cada uno aparte, con las esperas de [Cuentas](#cuentas). Desde el fallo 100, pedir o presentar el código de uno de ellos responde 403 de tipo `recovery-disabled`, hasta un inicio de sesión exitoso, que pone en cero los fallos de los tres; o hasta cambiar ese correo o ese teléfono, o crear un código guardado nuevo, que pone en cero los de ese camino.
- Los fallos del correo y del teléfono viven en la tabla `recovery_address`, y el código guardado, con los suyos, en `recovery_code`.
- Un superadministrador recupera cualquier otra cuenta cambiando su correo o su teléfono por uno que tiene el titular, que sigue con el código.
- El código vence a los 10 minutos, también el que va al correo ([NIST SP 800-63B-4 §4.2.1.2](../fuentes/nist/sp800-63b-4.txt)).
- Quien no puede entrar, ni recibir el código, ni tiene el código guardado, recupera la cuenta con un superadministrador ([NIST SP 800-63B-4 §4.2.1](../fuentes/nist/sp800-63b-4.txt)).
- El código tiene 6 dígitos ([NIST SP 800-63B-4 §4.2.1.2](../fuentes/nist/sp800-63b-4.txt)).
- Una cuenta se recupera con un código que recibe, a su elección, en el correo o en el teléfono que registró ([NIST SP 800-63B-4 §4.2.1.2](../fuentes/nist/sp800-63b-4.txt) y [§4.2.2.1](../fuentes/nist/sp800-63b-4.txt)).
- El código guardado tiene al menos 64 bits, se guarda como hash, vale una sola vez y se reemplaza al usarlo, y crearlo avisa a todas las direcciones ([NIST SP 800-63B-4 §4.2.1.1](../fuentes/nist/sp800-63b-4.txt)).
- El código enviado y el código guardado son dos métodos distintos: juntos recuperan en el momento una cuenta con passkey ([NIST SP 800-63B-4 §4.2.2.2](../fuentes/nist/sp800-63b-4.txt)).
- Cada fallo de un código cuenta entre los fallos consecutivos de su camino ([NIST SP 800-63B-4 §4.2.1.1](../fuentes/nist/sp800-63b-4.txt) y [§4.2.1.2](../fuentes/nist/sp800-63b-4.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/recovery.py`, `models/account/recovery_address.py`, `models/account/recovery_code.py`, `routers/recovery.py`, `services/recovery.py` y `tests/test_recovery.py`.

## Roles y permisos

Estándar: el [*Authorization Cheat Sheet*](../fuentes/owasp/Authorization.md) de OWASP.

- Los roles y los permisos son `Role` y `Permission` de `enums.py`, que el repositorio completa con los suyos. Una ruta del producto pide un permiso, con `permitted` de `dependencies.py`, y nunca un rol ([Authorization Cheat Sheet, *Prefer Attribute and Relationship Based Access Control over RBAC*](../fuentes/owasp/Authorization.md)).
- Qué permisos tiene cada rol se guarda en `role_permission`, una fila por par, igual para todos los tenants ([ADR-0349](../adr/0349-un-tenant-se-divide-y-los-permisos-de-cada-rol-se-guardan-en-la-base.md)). El superadministrador los tiene todos, sin filas.
- El repositorio declara en `PERMISSIONS` de `methods.py` con qué permisos empieza cada rol. El seeder `role_permissions.py` los escribe una sola vez, con la tabla vacía. Un rol o un permiso que llega en una versión posterior empieza sin asignar.
- Un superadministrador da un permiso a un rol por `PUT /api/roles/{role}/permissions/{permission}` y lo quita por `DELETE`, después de volver a autenticarse. Vale desde la petición siguiente de cada cuenta de ese rol, y queda en `event_log` como `privilege_permissions_changed`.
- `superadmin` y `user` no reciben permisos, un rol de división recibe solo los de `DIVISION_PERMISSIONS` ([Divisiones](#divisiones)), y un [rol abierto](#tenants), nunca `approve` ni `recover`: darles otro responde 409, y una fila de `role_permission` que lo diga no vale.
- Canone define dos permisos: `approve`, aprobar el alta de una cuenta de su tenant, y `recover`, recuperar o cambiar el correo o el teléfono de otra cuenta de su tenant. El superadministrador los tiene en todos los tenants.
- Un rol da solo roles cuyos permisos tiene, y alcanza a una cuenta cuyo rol no tiene un permiso que él no tenga. Con los mismos permisos, da su propio rol.
- Dos roles se comparan por sus permisos, nunca por una jerarquía: si a cada uno le falta un permiso del otro, ninguno da ni alcanza al otro, aunque estén al mismo nivel, y los da quien tiene los de los dos.
- `GET /api/roles` responde los roles que da la cuenta que llama, todos para un superadministrador, cada uno con sus permisos, los que se le pueden dar y si es de una división.
- `GET /api/account` responde los permisos de la cuenta. Un cliente muestra u oculta por ellos, y nunca por el rol.

Plantilla: de [plantilla/server/](../plantilla/server/), `Role` y `Permission` de `enums.py`, `PERMISSIONS` de `methods.py`, `models/account/role_permission.py`, `seeders/role_permissions.py`, `schemas/roles.py`, `routers/roles.py`, `services/roles.py`, `permitted` de `dependencies.py` y `tests/test_roles.py`.

## Sesión

Estándares: de ASVS 5.0, los capítulos [V3 *Web Frontend Security*](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md) y [V7 *Session Management*](../fuentes/owasp/ASVS_V7_Session_Management.md); [RFC 6749](../fuentes/rfc/rfc6749.txt); [RFC 9700](../fuentes/rfc/rfc9700.txt), y [RFC 9110](../fuentes/rfc/rfc9110.txt).

- La web y una app que corre en el navegador presentan su sesión con una cookie, y una app instalada, con un token de acceso que renueva con un token de refresco. En el navegador, ningún token queda al alcance de un script.
- Una app de Flutter publicada como PWA entra por `/api/auth/<método>/cookie`, como la web, y su sesión es la de la web: la cookie es del dominio, con `Path=/`, y salir en una sale en todas ([flutter.md](flutter.md#web)).
- La web y las apps comparten la tabla de sesiones: cambia solo el token que presenta cada una.
- Una sesión no tiene vencimiento total: pedir entrar de nuevo cada mes aleja al usuario de una app de uso diario, y el refresco rotado descubre un token robado cuando el dueño vuelve a refrescar.
- La sesión vence tras 30 días sin uso.
- La cookie de la web dura 30 días de `Max-Age`, que se renuevan con el último uso.
- El último uso se actualiza al refrescar, en una app, y a lo sumo cada 15 minutos, en la web.
- Una tarea periódica borra las sesiones vencidas.
- Lo que el producto tiene que hacer al cerrarse una sesión, como terminar lo que dependía de ella, lo declara el repositorio en `closing` de `services/cleanup.py`. `sessions.drop`, el camino de todo cierre, y la purga de las vencidas lo llaman con el id y la cuenta de cada sesión, en su transacción y antes de borrar las filas. Borrar la cuenta no lo llama: lo cubre `erasing` ([ADR-0297](../adr/0297-el-producto-completa-lo-que-pasa-al-cerrarse-una-sesion.md)).
- En una app instalada, el token de acceso vive solo en memoria, y el de refresco, en el almacenamiento seguro del sistema.
- Una app instalada hace un solo refresco a la vez, y las peticiones que reciben un 401 mientras tanto lo esperan.
- Ante un 401, una app instalada refresca la sesión una sola vez y reintenta una sola vez.
- Una app que entra con contraseña, con código por SMS o con la passkey de su sistema recibe la misma respuesta que el canje del código.
- La fila de una sesión de una app guarda el SHA-256 del secreto vigente y el del anterior. El anterior vale mientras el vigente no se usó: una respuesta perdida cerraría la sesión del dueño y le avisaría de un robo.
- Presentar el anterior reemplaza el vigente, y el anterior no cambia. Si el vigente pasara a ser el anterior, un dueño y un ladrón que refrescan por turnos nunca presentarían un reúso.
- Un token de refresco con la firma inválida o de una sesión que no existe responde `invalid_grant`, sin aviso.
- Un 401 a la cookie de la web no lleva `WWW-Authenticate`: la cookie no es un esquema de autenticación de HTTP.
- La fila de la sesión guarda el SHA-256 del token de la web.
- El token de refresco es el id de su sesión y un secreto aleatorio de 256 bits, firmados con HMAC.
- Iniciar sesión o volver a autenticarse crea o renueva la fila de sesión, con su creación y su último uso.
- La API, bajo `/api`, y las apps que corren en el navegador se sirven en el mismo origen que la web, sin `Access-Control-Allow-Origin`.
- Cada método para entrar tiene dos rutas: `/api/auth/<método>/cookie`, que deja la cookie de la web, y `/api/auth/<método>/token`, que responde los tokens de una app. El endpoint de token es `POST /api/auth/token`, y cerrar sesión, `POST /api/auth/logout`, con la cookie o con el token de acceso.
- La clave del HMAC del token de refresco son 256 bits aleatorios, `refresh_key` de `Settings`.
- `DELETE /api/account/sessions` cierra todas las sesiones de la cuenta menos la que llama, después de volver a autenticarse.
- La fila de la sesión guarda el user agent de la petición que la abrió.
- Las sesiones de la cuenta se ven en `GET /api/account/sessions`, de la más nueva a la más vieja, cada una con su forma, su user agent, su creación, su último uso y si es la que llama.
- `DELETE /api/account/sessions/{id}` cierra una sesión de la cuenta, y la de otra cuenta responde 404. Cerrar ahí la que llama es cerrar sesión.
- El `Origin` del servidor es `https://` seguido del `Host` de la petición: vale igual en cada superficie.
- Cerrar sesión borra la fila ([RFC 9700 §4.14.2](../fuentes/rfc/rfc9700.txt)).
- El token de la web es un valor aleatorio de 256 bits ([ASVS 5.0 §7.2.3](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- La cookie de la web es `__Host-session`, `Secure`, `HttpOnly` y `SameSite=Strict`, con `Path=/`: ningún script la lee, ninguna petición de otro sitio la lleva y ningún subdominio la reemplaza ([ASVS 5.0 §3.3.1](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md), [§3.3.2](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md), [§3.3.3](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md) y [§3.3.4](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md)).
- Una petición con la cookie y un método que no es seguro responde 403 si su `Origin` falta o no es el del servidor ([ASVS 5.0 §3.5.1](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md)).
- El secreto del token de refresco rota en cada uso ([RFC 9700 §2.2.2](../fuentes/rfc/rfc9700.txt) y [§4.14.2](../fuentes/rfc/rfc9700.txt)).
- Cualquier otro secreto de la sesión es un reúso: borra la sesión, y el titular lo ve en la app. Un token robado se descubre cuando el dueño vuelve a refrescar ([RFC 9700 §4.14.2](../fuentes/rfc/rfc9700.txt)).
- Iniciar sesión o volver a autenticarse emite tokens nuevos y deja sin efecto los que el cliente traía ([ASVS 5.0 §7.2.4](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- El titular ve sus sesiones abiertas y, después de volver a autenticarse, cierra la que quiera o todas ([ASVS 5.0 §7.5.2](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- El refresco va al endpoint de token con `grant_type=refresh_token` y el `refresh_token`, y responde como el canje del código, con el `refresh_token` nuevo ([RFC 6749 §5.1](../fuentes/rfc/rfc6749.txt) y [§6](../fuentes/rfc/rfc6749.txt)).
- Una operación que cambia algo no usa `GET`, `HEAD` ni `OPTIONS` ([ASVS 5.0 §3.5.3](../fuentes/owasp/ASVS_V3_Web_Frontend_Security.md)).
- Un 401 a un token en `Authorization` lleva `WWW-Authenticate: Bearer` ([RFC 9110 §11.6.1](../fuentes/rfc/rfc9110.txt) y [§15.5.2](../fuentes/rfc/rfc9110.txt)).
- Ningún token viaja en la URL ([RFC 9700 §4.3.2](../fuentes/rfc/rfc9700.txt)).
- Ni los logs ni `event_log` guardan un token ([RFC 9700 §4.9.3](../fuentes/rfc/rfc9700.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/`, la migración `<revisión>_accounts.py`, `schemas/auth.py`, `services/sessions.py`, `services/passwords.py`, `routers/auth.py`, `client`, `check_origin` y `signed_in` de `dependencies.py`, y `tests/test_sessions.py`.

## Superadministrador

Estándares: [NIST SP 800-63B-4](../fuentes/nist/sp800-63b-4.txt) y el capítulo [V7 *Session Management*](../fuentes/owasp/ASVS_V7_Session_Management.md) de ASVS 5.0.

- El superadministrador es el dueño del producto, que lo administra para todos sus clientes: su cuenta tiene `role` `superadmin`. El administrador de una empresa cliente tiene una cuenta como las demás.
- El registro del primer superadministrador lleva el código de instalación, `setup_code` de `Settings`, en lugar del código enviado, con su correo o su teléfono y su primer autenticador. El correo o el teléfono quedan como los escribe quien tiene el código de instalación.
- El código de instalación es uno por repositorio, el mismo en todas sus instalaciones, y llega al servidor por `credentials.py`, como las demás credenciales.
- El registro acepta el código de instalación mientras la base no tiene un superadministrador. Uno equivocado, o uno que llega con el primero ya registrado, responde 403. Dos registros con el código de instalación se esperan con un candado de PostgreSQL, y el primero en tomarlo queda como superadministrador.
- Un registro lleva el código enviado o el código de instalación: con los dos o con ninguno responde 422.
- Si el producto usa la passkey, `POST /api/auth/register/options` recibe también el código de instalación, y responde 403 a uno que el registro no aceptaría, antes de dar las opciones: el autenticador no crea una passkey que ninguna cuenta va a tener ([ADR-0291](../adr/0291-el-codigo-de-instalacion-se-comprueba-antes-de-crear-la-passkey.md)).
- `GET /api/auth/setup` dice si el registro con el código de instalación sigue abierto: `pending` vale `true` mientras la base no tiene un superadministrador. Responde sin sesión y con `Cache-Control: no-store`.
- El cliente del superadministrador lo pregunta al abrir su pantalla de entrada. Con `pending` en `true` ofrece solo el registro con el código de instalación: pide el correo o el teléfono, el código y el primer autenticador, manda el código también al pedir las opciones de la passkey, y los manda en una sola petición de registro. Con `false` ofrece solo entrar. Un 403 al registrar dice que el código no sirve o que ya hay un superadministrador ([ADR-0261](../adr/0261-el-cliente-del-superadministrador-ofrece-el-registro-con-el-codigo-de-instalacion-solo-mientras-no-hay-superadministrador.md)).
- Si el producto usa la passkey, el registro con el código de instalación lleva una passkey, y con una contraseña o sin autenticador responde 403. Si no la usa, el superadministrador se registra y entra con los métodos del producto.
- Si el producto usa la passkey, el superadministrador que presenta una contraseña correcta recibe 403, y con una passkey sin el flag UV, 403 de tipo `user-verification-required`, sin contar un fallo. Lo mismo al volver a autenticarse.
- Si el producto usa la passkey, el superadministrador que recupera su cuenta con una contraseña recibe 403, y con una passkey sin el flag UV, 403 de tipo `user-verification-required`.
- El superadministrador da de alta a otra persona, también a otro superadministrador, con una [invitación](#invitaciones).
- Si el producto pide datos de la persona, como el nombre, el primer superadministrador los escribe al registrarse.
- El superadministrador cambia el rol de otra cuenta por `PUT /api/accounts/{id}/role`. El rol nuevo rige desde la petición siguiente, el cambio va al registro de eventos como `authz_change`, con el rol anterior y el nuevo, y la cuenta recibe un aviso. El mismo rol no cambia nada.
- El superadministrador ve las cuentas en `GET /api/accounts`, de la más vieja a la más nueva, cada una con su correo, su teléfono, su rol, su creación y cuándo se deshabilitó, y la busca con `email` o `phone` exactos.
- El superadministrador deshabilita otra cuenta por `POST /api/accounts/{id}/disable`, la vuelve a habilitar por `POST /api/accounts/{id}/enable` y la borra por `DELETE /api/accounts/{id}`.
- El superadministrador le pone a otra cuenta un correo por `PUT /api/accounts/{id}/email`, o un teléfono por `PUT /api/accounts/{id}/phone`, sin código: lo verifica el de [Recuperación](#recuperación). Cierra las sesiones de esa cuenta: la dirección anterior puede ser de otra persona.
- El superadministrador cierra las sesiones de otra cuenta por `DELETE /api/accounts/{id}/sessions`, y las de todas menos la que llama, por `DELETE /api/accounts/sessions`.
- Sobre su propia cuenta, las rutas de `/api/accounts/{id}` y `DELETE /api/account` le responden 403 al superadministrador.
- Una cuenta sin `role` `superadmin` ni un permiso de [Tenants](#tenants) recibe 403 en `/api/accounts`.
- `GET /api/stats/access` responde 204 al superadministrador, 403 a otra cuenta y 401 sin sesión: Caddy lo pregunta antes de cada petición al panel de las estadísticas, en `/stats/` ([despliegue.md](despliegue.md#estadísticas)).
- Cada cambio del superadministrador sobre otra cuenta pide volver a autenticarse en ese momento ([ASVS 5.0 §7.5.3](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- El superadministrador cierra las sesiones de una cuenta o las de todas ([ASVS 5.0 §7.4.5](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- Si el producto usa la passkey, el superadministrador entra solo con una passkey que verificó al usuario, con el flag UV en los datos del autenticador, y el que se registra con el código de instalación vincula una al registrarse ([NIST SP 800-63B-4 §2.2.1](../fuentes/nist/sp800-63b-4.txt)).

Plantilla: de [plantilla/server/](../plantilla/server/), `schemas/accounts.py`, `routers/accounts.py`, `services/accounts.py`, `routers/stats.py`, `superadmin` y `reauthenticated_superadmin` de `dependencies.py`, `tests/test_accounts.py`, `services/registration.py` y `tests/test_registration.py`.

## Tenants

Estándar: el [*Multi-Tenant Application Security Cheat Sheet*](../fuentes/owasp/Multi_Tenant_Security.md) de OWASP.

- La tabla `tenant` existe en todo servidor con cuentas, vacía en un producto sin tenants, y lleva `id`, `name`, `disabled_at`, `created_at` y `updated_at`. Lo demás de un tenant va en la tabla del producto de lo que es: su configuración, su cobro o sus archivos ([ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)).
- Una cuenta es de un tenant, en `account.tenant_id`, con clave foránea a `tenant`. Lo tienen nulo el [superadministrador](#superadministrador) y otra cuenta de la plataforma que el producto necesite, y en un producto sin tenants, todas.
- El correo y el teléfono son únicos por tenant, `(tenant_id, email)` y `(tenant_id, phone)`, con `NULLS NOT DISTINCT`: quien trabaja en dos tenants tiene una cuenta en cada uno, y en un producto sin tenants quedan únicos en todo el servidor.
- Una cuenta sin tenant y una de un tenant no comparten correo ni teléfono, y la que lo intentaría responde 409: al entrar nunca hay que elegir entre la plataforma y un tenant.
- La sesión lleva el `tenant_id` de su cuenta.
- Al entrar con contraseña o con el código por SMS, el servidor busca la dirección en todos los tenants. Si la credencial coincide en una cuenta, abre su sesión; si coincide en varias, responde 409 de tipo `tenant-required`, sin sesión, con los tenants en `tenants`, cada uno con su `id` y su `name`, y el cliente repite la petición con `tenantId`. La lista nombra solo los tenants donde coincidió la credencial, y esa respuesta no gasta el código. Una cuenta deshabilitada, o cuyo autenticador está deshabilitado o espera, no cuenta.
- La passkey ya identifica su cuenta: entrar con ella no lleva lista. Cada cuenta tiene sus passkeys, y el `user.name` de sus opciones lleva el nombre del tenant, para elegir entre las de dos cuentas.
- La recuperación es de una cuenta: con una dirección que está en varios tenants, presentar el código sin `tenantId` responde el mismo 409, como al entrar, y el código queda para la petición que lo nombra.
- `account` y `account_session` llevan RLS, como toda tabla con `tenant_id` ([postgres.md](postgres.md#aislamiento-por-tenant)). También `division`, `invitation` y las de los autenticadores, la recuperación y los push (`passkey`, `password`, `phone`, `recovery`, `recovery_address`, `recovery_code`, `push_fid` y `push_subscription`), y `held_address`: cada fila de un autenticador, una recuperación o un push lleva el `tenant_id` de su cuenta o de su sesión, y una clave foránea compuesta, `(account_id, tenant_id)` o `(session_id, tenant_id)`, no lo deja diferir.
- Cada petición empieza sin tenant. Al reconocer la sesión, la transacción toma el tenant de su cuenta, y el superadministrador, `app.scope = 'platform'`. Una cuenta sin tenant ve solo las filas sin tenant.
- Sin un superadministrador verificado, cruzan los tenants solo tres búsquedas: la de una cuenta antes de saber su tenant, por lo que presenta quien entra (su dirección exacta, el ID de su passkey, o el hash de un token, también el de una invitación, o de un código del servidor), la de la división que nombra un enlace, por su id y el de su tenant, y las que comprueban que ninguna otra cuenta tiene una dirección o una passkey, y que la dirección no está retenida. Terminada la búsqueda, la transacción vuelve al alcance que tenía.
- Una petición sin sesión comprueba la credencial en el tenant de la cuenta que encontró; con varias cuentas, el fallo de cada una va en su tenant.
- El superadministrador ve los tenants en `GET /api/tenants`, del más viejo al más nuevo, crea un tenant o cambia su nombre por `PUT /api/tenants/{id}`, lo deshabilita por `POST /api/tenants/{id}/disable` y lo vuelve a habilitar por `POST /api/tenants/{id}/enable`, después de volver a autenticarse.
- Una cuenta de un tenant deshabilitado no entra, con 403 de tipo `tenant-disabled`, y deshabilitar el tenant cierra las sesiones de sus cuentas.
- Una cuenta de un tenant no se da de alta con el registro abierto: nace de una [invitación](#invitaciones), ya aprobada, funda su tenant, o se da de alta con el enlace de su tenant, y la aprueba una cuenta del tenant con `approve`, o un superadministrador, que le da el rol al aprobarla ([ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)). Un rol abierto no espera aprobación.
- El repositorio declara en `OPEN_ROLES` de `methods.py` los roles abiertos, los de quien usa el tenant sin trabajar en él, como el cliente de una tienda. Quien pide uno al darse de alta con el enlace nace aprobado, con ese rol, y entra en el momento; con el de una división, solo si está [abierto](#divisiones). Puede tener permisos, que el producto elige sabiendo que cualquiera con el enlace los recibe, y nunca `approve` ni `recover` ([ADR-0325](../adr/0325-un-tenant-tiene-roles-abiertos-que-entran-sin-aprobacion.md)).
- El alta con un rol abierto es `POST /api/auth/join/cookie` en la web y `POST /api/auth/join/token` en una app: reciben lo mismo que `POST /api/auth/join`, con el rol en `role` y, en `data`, los campos de `OpenJoinData` en lugar de los de `JoinData`, y responden con la sesión, como el registro. Otro rol responde 422 y no gasta el código. Sin roles abiertos, el servidor no las monta.
- Una persona que se da de alta con el enlace verifica su correo o su teléfono con un código, como en [Cuentas](#cuentas), antes de que la aprueben, y escribe sus datos si el producto los pide. `POST /api/auth/join` los recibe en `data`, con los campos de `JoinData` de `methods.py`, y `joined` de `methods.py` los guarda en la tabla del repositorio, en la misma transacción que crea la cuenta y en su tenant: quien aprueba sabe a quién aprueba.
- La cuenta que se da de alta por `POST /api/auth/join` nace con `approved_at` nulo y el rol `user`, y no entra hasta que la aprueban: entrar responde 403 de tipo `approval-pending`. Las demás cuentas nacen aprobadas.
- El enlace lleva a la pieza que da de alta con el id del tenant: `GET /api/auth/join/{tenantId}` responde su nombre y, en `openRoles`, los roles que entran con ese enlace sin aprobación, `POST /api/auth/join/code` manda el código a la dirección, y `POST /api/auth/join` crea la cuenta con el código y su primer autenticador, como el registro, y responde 202 sin sesión. Un tenant que no existe o está deshabilitado responde 404.
- Quien aprueba ve las cuentas que esperan en `GET /api/accounts?pending=true`, aprueba una por `POST /api/accounts/{id}/approve` con su rol, y la rechaza borrándola por `DELETE /api/accounts/{id}`. Aprobar y rechazar avisan al titular, a su dirección verificada, y aprobar otra vez responde 409.
- Una cuenta de un tenant con `approve` cambia el rol de otra cuenta aprobada de su tenant, la deshabilita, la habilita y la borra, por las mismas rutas que el superadministrador: solo de quien alcanza su rol, a un rol que da, y después de volver a autenticarse.
- Una cuenta de un tenant con `approve` o `recover` ve en `GET /api/accounts` solo las de su tenant, y pedir otro responde 403. Una de otro tenant responde 404 en cada ruta, como una que no existe.
- Hacer superadministrador una cuenta de un tenant responde 409: el superadministrador no tiene tenant.
- El enlace es uno por tenant, y uno por cada [división](#divisiones), sirve para cualquiera y no vence: lo que filtra al personal es la aprobación. Lleva solo el tenant y la división.
- Al primer administrador de un tenant que crea un superadministrador lo invita un superadministrador, o se da de alta con el mismo enlace y lo aprueba un superadministrador. El de un tenant fundado es quien lo fundó.
- `FOUNDER_ROLE` de `methods.py` es el rol de quien funda un tenant por su cuenta, o `None`, y entonces solo el superadministrador crea tenants. Es un rol de todo el tenant, no es abierto y tiene `approve`: quien funda el tenant lo administra ([ADR-0362](../adr/0362-un-tenant-lo-puede-fundar-quien-lo-va-a-administrar-si-el-repositorio-lo-permite.md)).
- Fundar un tenant es `POST /api/auth/found/code`, que manda el código a la dirección, y `POST /api/auth/found/cookie` en la web o `POST /api/auth/found/token` en una app, que reciben la dirección, el código, el nombre del tenant en `name`, su primer autenticador, como el registro, y en `data` los campos de `FoundData` de `methods.py`. En una transacción crean el tenant y su cuenta, aprobada y con ese rol, y responden con la sesión; `founded` de `methods.py` guarda `data` en la tabla del repositorio, en ese tenant. Sin `FOUNDER_ROLE`, el servidor no las monta.
- Quien tiene una cuenta en un tenant funda otro con otra cuenta. La dirección de una cuenta sin tenant no funda ninguno, y su código responde 409. La passkey de quien funda lleva en `user.name` el nombre del tenant, que `POST /api/auth/register/options` recibe en `tenantName`.
- Un tenant fundado nace habilitado. Los límites del código frenan las altas en masa, y el superadministrador deshabilita un tenant falso.
- Una cuenta de un tenant con `recover` cambia el correo o el teléfono de otra cuenta de su tenant por `PUT /api/accounts/{id}/email` o `/phone`, que es recuperarla, como el superadministrador: solo de quien alcanza su rol, después de volver a autenticarse, con aviso a la dirección vieja y cerrando las sesiones de la cuenta.
- `reset-passkeys` nombra una dirección de varios tenants con el id de su tenant delante: `python -m app.tasks reset-passkeys <tenant>/<correo o teléfono>`.

Plantilla: de [plantilla/server/](../plantilla/server/), `models/account/tenant.py`, `schemas/tenants.py`, `routers/tenants.py`, `services/tenants.py`, `manager` de `dependencies.py`, `OPEN_ROLES`, `FOUNDER_ROLE`, `JoinData`, `OpenJoinData`, `FoundData`, `joined` y `founded` de `methods.py`, `services/scope.py`, `tests/test_tenants.py` y, en `tests/conftest.py`, `JOIN_DATA`, `OPEN_JOIN_DATA` y `FOUND_DATA`, con lo que las pruebas escriben en los campos de `JoinData`, de `OpenJoinData` y de `FoundData`.

## Token de acceso

Estándar: el capítulo [V7 *Session Management*](../fuentes/owasp/ASVS_V7_Session_Management.md) de ASVS 5.0.

- El token de acceso de una app es opaco y vence en 15 minutos. La fila de su sesión guarda su SHA-256 y su vencimiento.
- Refrescar la sesión reemplaza el token de acceso: el anterior deja de valer.
- El token de acceso no vale como cookie de la web, ni el token de la web como token de acceso.
- El token de acceso es un valor aleatorio de 256 bits ([ASVS 5.0 §7.2.3](../fuentes/owasp/ASVS_V7_Session_Management.md)).
- Cerrar o borrar una sesión deja sin efecto en el momento su token de acceso: el servidor busca la sesión en cada petición ([ASVS 5.0 §7.4.1](../fuentes/owasp/ASVS_V7_Session_Management.md)).

## WebSocket

Estándar: el [*WebSocket Security Cheat Sheet*](../fuentes/owasp/WebSocket_Security.md) de OWASP.

- La web se autentica con la cookie de sesión del handshake, y una app, con `Authorization: Bearer` en el handshake, como en REST.
- Un handshake con la cookie exige un `Origin` igual al de la web, y uno con `Authorization` no lo revisa.
- El WebSocket no cuenta como uso de la sesión.
- La conexión de una app vence con el último token de acceso que presentó, aunque la app refresque antes, y la de la web, a los 30 días del último uso de su sesión.
- La app manda el token nuevo en un mensaje de `type` `access_token`, con `accessToken` en `data`, y el servidor no lo contesta. Un token que no vale o que es de otra sesión cierra con 4401.
- Una sesión que no vale, un token vencido o un handshake sin cookie ni token cierran la conexión con 4401, del rango de códigos de cierre privados. En el handshake, el servidor acepta la conexión para cerrarla: el navegador no le muestra a la web el código de un rechazo, que ve como un cierre 1006, igual que una caída de la red. [RFC 6455 §7.4.2](https://www.rfc-editor.org/rfc/rfc6455.txt), [WHATWG WebSockets](https://raw.githubusercontent.com/whatwg/websockets/7f25d7dc8c2598ebca795ce4af68909d913a3888/index.bs)
- Ante un 4401, una app refresca la sesión una sola vez y reconecta, y la web vuelve al inicio de sesión.
- El servidor no revalida cada cierto tiempo la sesión de una conexión abierta: el cierre llega con el borrado de la sesión, no en la siguiente revisión.
- Al refrescar la sesión, una app manda el token nuevo por la misma conexión ([WebSocket Security, *Session Management*](../fuentes/owasp/WebSocket_Security.md)).
- Cerrar o borrar una sesión cierra en el momento sus conexiones, y una sesión que vence también las cierra ([WebSocket Security, *Session Management*](../fuentes/owasp/WebSocket_Security.md)).

Plantilla: de [plantilla/server/](../plantilla/server/), `handshake` de `dependencies.py`, `schemas/websocket.py`, `routers/websocket.py`, `services/channel.py`, `services/websocket.py` y `tests/test_websocket.py`.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Passkeys | «Un repositorio» | Con passkey y una web, `permissions` permite `publickey-credentials-create` y `publickey-credentials-get` | [scripts/verificar.py](../scripts/verificar.py) |
| Sesión | «La cookie de la web es `__Host-session`», «La cookie de la web dura» | La cookie de la web es `__Host-session`, `Secure`, `HttpOnly` y `SameSite=Strict`, con `Path=/` y 30 días de `Max-Age` | `test_cookie_is_host_secure_httponly_strict` |
| Sesión | «El token de la web», «La fila de la sesión guarda el SHA-256» | El token de la web es un valor aleatorio de 256 bits, y la fila guarda su SHA-256 | `test_web_token_is_random_and_hashed` |
| Sesión | «Un 401 a la cookie» | Un 401 a la cookie de la web no lleva `WWW-Authenticate` | `test_cookie_without_session_is_401_without_challenge` |
| Sesión | «El último uso», «La cookie de la web dura» | La web actualiza el último uso, y renueva el `Max-Age` de la cookie, a lo sumo cada 15 minutos | `test_web_writes_last_use_every_15_minutes` |
| Sesión | «La sesión vence» | La sesión vence tras 30 días sin uso | `test_session_expires_after_30_days_without_use` |
| Sesión | «Una tarea periódica» | La tarea periódica borra las sesiones vencidas | `test_purge_deletes_sessions_unused_for_30_days` y `test_purge_task_deletes_expired_sessions` |
| Sesión | «Una petición» | Una petición con la cookie y un método que no es seguro responde 403 si su `Origin` falta o no es `https://` y el `Host` | `test_unsafe_request_with_cookie_needs_the_origin` |
| Código de autorización | «El canje responde» | Una app que entra con contraseña recibe la respuesta del canje del código, con `Cache-Control: no-store` y `Pragma: no-cache` | `test_app_signs_in_as_the_token_endpoint` |
| Sesión | «El token de refresco», «La clave del HMAC» | El token de refresco es el id de su sesión y un secreto aleatorio de 256 bits, firmados con HMAC con `refresh_key` | `test_refresh_token_is_the_session_and_a_secret` |
| Token de acceso | «El token de acceso de una app», «El token de acceso es un valor» | El token de acceso es un valor aleatorio de 256 bits que vence en 15 minutos, y la fila guarda su SHA-256 | `test_access_token_lasts_15_minutes` |
| Sesión | «Un 401 a un token» | Un 401 a un token en `Authorization` lleva `WWW-Authenticate: Bearer` | `test_access_token_lasts_15_minutes` |
| Token de acceso | «El token de acceso no vale» | El token de acceso no vale como cookie, ni el token de la web como token de acceso | `test_tokens_are_not_interchangeable` |
| Sesión | «El secreto del token», «El último uso», «El refresco va al endpoint» | El refresco rota el secreto, reemplaza el token de acceso, actualiza el último uso y responde como el canje | `test_refresh_rotates_the_secret` |
| Sesión | «La fila de una sesión» | El secreto anterior vale mientras el vigente no se usó, reemplaza el vigente y no cambia | `test_previous_secret_replaces_the_current_one` |
| Sesión | «La fila de una sesión» | Un secreto que no es el vigente ni el anterior borra la sesión | `test_reused_secret_deletes_the_session` |
| Sesión | «Un token de refresco» | Un token de refresco con la firma inválida o de una sesión que no existe responde `invalid_grant`, sin borrar nada | `test_forged_refresh_token_is_invalid_grant_without_notice` |
| Código de autorización | «Los dos endpoints» | El endpoint de token toma un parámetro sin valor como ausente, ignora el que no conoce, responde `invalid_request` a uno repetido o a uno obligatorio que falta y `invalid_scope` a `scope`, y cada error es un 400 en JSON con `error` | `test_token_endpoint_parameters` |
| Código de autorización | «El endpoint de autorización acepta» | El endpoint de token acepta solo `POST` en `application/x-www-form-urlencoded` | `test_token_endpoint_takes_only_a_form_post` |
| Token de acceso | «Cerrar o borrar» | Cerrar sesión borra la fila y deja sin efecto el token de acceso | `test_logout_deletes_the_session` |
| Sesión | «Iniciar sesión o volver a autenticarse emite» | Iniciar sesión deja sin efecto la cookie o el token de acceso que el cliente traía | `test_sign_in_discards_the_tokens_it_brings` |
| Contraseñas | «El login con contraseña» | El login con contraseña identifica la cuenta con su correo o con su teléfono, uno solo | `test_login_takes_the_email_or_the_phone` |
| Cuentas | «El servidor pasa» | El login compara el correo en minúsculas | `test_login_lowers_the_email` |
| Contraseñas | «El servidor verifica» | La contraseña se verifica en NFC, sin truncarla ni cambiar sus mayúsculas | `test_password_is_checked_in_nfc_as_it_comes` |
| Cuentas | «Los fallos consecutivos» | Los fallos consecutivos viven en la base: una contraseña equivocada responde 401 y cuenta uno | `test_wrong_password_is_a_401_and_a_failure` |
| Cuentas | «Desde el quinto» | Desde el quinto fallo consecutivo, el siguiente intento espera 30 segundos, que se duplican con cada fallo hasta una hora, y un intento antes de tiempo responde 429 con `Retry-After` | `test_wait_doubles_from_the_fifth_failure_up_to_an_hour` y `test_attempt_before_the_wait_is_a_429` |
| Cuentas | «Un inicio de sesión» | Un inicio de sesión exitoso pone en cero los fallos de la contraseña | `test_success_resets_the_failures` |
| Cuentas | «Un autenticador se deshabilita», «Un login con un autenticador», «Un autenticador deshabilitado» | La contraseña se deshabilita a los 100 fallos consecutivos, un login con ella responde 403 de tipo `authenticator-disabled` sin verificarla, y las sesiones abiertas siguen | `test_hundredth_failure_disables_the_password` |
| Sesión | «Cada método para entrar» | Una passkey abre la sesión por sus dos rutas, la de la cookie y la de los tokens | `test_passkey_signs_in_the_web_and_the_app` |
| Passkeys | «El challenge son 16», «El RP ID es `<dominio>`», «`userVerification` es `preferred`», «El login deja», «El servidor no pide» | Las opciones del login llevan un challenge de 16 bytes que vive 10 minutos en Valkey, el RP ID igual a `domain`, `userVerification` `preferred`, `allowCredentials` vacío y ninguna extensión | `test_options_ask_a_challenge_of_16_bytes_for_10_minutes` |
| Passkeys | «El challenge son 16» | El challenge se borra al usarlo, y uno que el servidor no generó no vale | `test_challenge_is_used_once` |
| Passkeys | «El servidor compara», «La lista de origins» | El servidor compara `origin` exacto con `https://<dominio>` y `app_origins` | `test_origin_is_the_domain_or_an_app` |
| Passkeys | «El RP ID es `<dominio>`», «El dominio es `domain`» | El RP ID es `domain` | `test_rp_id_is_the_domain` |
| Passkeys | «Una ceremonia» | Una ceremonia con `crossOrigin` verdadero o con `topOrigin` se rechaza | `test_cross_origin_and_top_origin_are_refused` |
| Passkeys | «Un `clientExtensionResults`» | Un `clientExtensionResults` que no está vacío hace fallar el login | `test_client_extension_results_must_be_empty` |
| Passkeys | «En el registro» | En el login, el `authData` no acepta ninguna extensión, y la que llega va al registro de eventos con su nombre | `test_authenticator_extension_fails_and_is_named` |
| Passkeys | «El servidor verifica» | El servidor comprueba que BE sea el guardado | `test_backup_eligibility_must_be_the_stored_one` |
| Passkeys | «El servidor verifica» | El servidor comprueba que el user handle sea el de la cuenta de la passkey | `test_user_handle_must_be_the_account` |
| Cuentas | «Los fallos consecutivos» | Una aserción que falla cuenta un fallo de su passkey, que queda | `test_bad_signature_is_a_failure_that_stays` |
| Passkeys | «Si el `signCount`» | Si el `signCount` de la aserción o el guardado no es cero y el nuevo no es mayor, el login falla | `test_sign_count_that_does_not_grow_fails` |
| Passkeys | «El servidor guarda» | El login guarda el `signCount`, el `backupState` y el último uso después de las demás comprobaciones, y `uvInitialized` queda como se registró | `test_login_stores_sign_count_and_backup_state_after_the_checks` |
| Cuentas | «Desde el quinto», «Un login con un autenticador», «Un inicio de sesión» | Una passkey antes de su espera responde 429, y deshabilitada, 403 de tipo `authenticator-disabled`, y un login exitoso pone en cero sus fallos | `test_passkey_waits_and_disables_like_any_authenticator` |
| Código de autorización | «Una petición», «Un `client_id`», «El servidor sirve» | El servidor sirve la página de autorización solo a un cliente y una URI de retorno registrados, y si no, o si vienen repetidos, muestra el error sin redirigir | `test_unregistered_client_or_return_shows_the_error` y `test_repeated_client_or_return_shows_the_error` |
| Código de autorización | «El servidor compara», «Una app de escritorio recibe» | Una URI de loopback acepta cualquier puerto, y solo en `127.0.0.1` | `test_loopback_return_takes_any_port` y `test_unregistered_client_or_return_shows_the_error` |
| Código de autorización | «`response_type` es `code`», «Los endpoints», «La petición de autorización» | `response_type` distinto de `code` responde `unsupported_response_type`, `scope` responde `invalid_scope`, y sin `code_challenge` `S256` responde `invalid_request`, de vuelta a la URI de retorno con el `state` | `test_authorization_errors_go_back_with_the_state` |
| Código de autorización | «Los dos endpoints» | El endpoint de autorización toma un parámetro sin valor como ausente, ignora el que no conoce y responde `invalid_request` a uno repetido | `test_authorization_parameters` |
| Código de autorización | «La página de autorización» | La página de autorización no carga recursos ni enlaces de otros sitios | `test_page_loads_nothing_from_other_sites` |
| Código de autorización | «Las páginas del servidor» | Las páginas del servidor toman sus colores de `colors.py` | `test_pages_wear_the_colors_of_the_brand` |
| Código de autorización | «El servidor sirve» | La página toma su texto del catálogo del idioma pedido, o del español | `test_page_speaks_the_language_asked_or_the_base` |
| Código de autorización | «El endpoint de autorización autentica» | El endpoint de autorización pide la passkey aunque el navegador tenga una sesión de la web | `test_page_asks_the_passkey_with_a_web_session` |
| Código de autorización | «El código son 256», «El canje responde» | El código son 256 bits aleatorios que viven 10 minutos, vuelve con el `state`, y el canje responde los tokens con `Cache-Control: no-store` y `Pragma: no-cache` | `test_code_goes_back_with_the_state_and_gives_the_tokens` |
| Código de autorización | «El código son 256», «El canje lleva `grant_type=authorization_code`», «El canje lleva el `code_verifier`» | El código queda ligado al `client_id`, a la URI de retorno y al `code_challenge`, y si no coinciden el canje responde `invalid_grant` | `test_code_is_bound_to_client_return_and_verifier` |
| Código de autorización | «El canje lleva `grant_type=authorization_code`», «Los dos endpoints» | El canje sin un parámetro obligatorio, también `redirect_uri` si la petición lo llevó, responde `invalid_request` | `test_exchange_without_a_parameter_is_invalid_request` |
| Código de autorización | «El código son 256» | Un código presentado dos veces responde `invalid_grant` y borra la sesión que creó | `test_code_presented_twice_deletes_its_session` |
| Código de autorización | «En ese flujo» | El flujo de la web guarda el `state` y un `code_verifier` de 32 bytes en Valkey, bajo un id en una cookie `__Host-` `Secure`, `HttpOnly` y `SameSite=Strict`, y pide `S256` | `test_web_flow_keeps_state_and_verifier_behind_a_cookie` |
| Código de autorización | «El flujo de la web» | El flujo de la web empieza solo desde `web` o `panel`, y sin una de ellas muestra el error y no deja la cookie | `test_web_flow_starts_only_from_a_surface` |
| Código de autorización | «En ese flujo», «Una app que corre», «El flujo de la web» | El retorno de la web toma el flujo una sola vez, borra su cookie, deja la cookie de sesión y vuelve con un 303 a `/<superficie>/` | `test_web_flow_returns_with_the_cookie_of_the_session` |
| Código de autorización | «Una app que corre» | El retorno de la web rechaza un `state` que no es el de su flujo | `test_web_return_with_another_state_fails` |
| Recuperación | «El código tiene», «El código vence», «El código vive» | El código para registrarse son 6 dígitos que viven 10 minutos en Valkey, por un correo con texto y HTML, y el correo pasa a minúsculas | `test_email_code_is_6_digits_for_10_minutes` |
| Código por SMS | «Si un cliente», «El host de la línea» | El SMS del código lleva el hash de la app de Android en la penúltima línea, y en la última el `Host` de la petición, que tiene que ser `domain` | `test_sms_code_binds_the_host_and_the_android_hash` |
| Código por SMS | «El servidor valida» | El servidor valida el número con `phonenumbers` | `test_phone_is_validated_with_phonenumbers` |
| Recuperación | «Un código se invalida» | Un código se invalida al tercer intento fallido | `test_code_fails_on_the_third_attempt` |
| Recuperación | «El código vive», «El código vale» | El código vale una sola vez, y uno nuevo reemplaza al anterior | `test_code_is_used_once_and_a_new_one_replaces_it` |
| Recuperación | «Cada correo recibe» | Cada correo recibe un código por minuto y hasta 5 por hora, también el correo nuevo de una cuenta | `test_email_gets_one_code_a_minute_and_five_an_hour` y `test_email_change_codes_follow_the_limits` |
| Código por SMS | «Cada número recibe» | Cada número recibe un SMS por minuto, hasta 5 por hora y hasta 10 por día, sin un límite por IP | `test_number_gets_one_sms_a_minute_five_an_hour_and_ten_a_day` y `test_the_people_of_a_network_do_not_share_the_limit` |
| Cuentas | «El correo y el teléfono identifican», «El registro pide» | El registro responde 409 si la cuenta existe, al pedir el código y al registrarse | `test_existing_account_is_a_409` |
| Cuentas | «Una IP que recibe» | Una IP que recibe 10 respuestas 409 del registro en 15 minutos queda bloqueada 30 minutos | `test_ten_conflicts_block_the_ip_for_30_minutes` |
| Passkeys | «El challenge son 16», «`rp.name` es el RP», «El user handle», «`pubKeyCredParams` lleva EdDSA», «Toda passkey», «`userVerification` es `preferred`», «`attestation` es `none`», «El servidor no pide» | Las opciones del registro llevan un challenge de 16 bytes que vive 10 minutos en Valkey, `rp` con el RP ID como nombre, `user.name` el correo, `user.displayName` vacío, un user handle de 64 bytes, EdDSA, ES256 y RS256 en ese orden, una passkey descubrible, `userVerification` `preferred`, `attestation` `none` y ninguna extensión | `test_creation_options_ask_a_discoverable_passkey` |
| Cuentas | «El registro lleva el código», «Cada autenticador» | El registro lleva el código y la passkey, abre la sesión por sus dos rutas y guarda la passkey con sus campos y su vínculo | `test_registration_links_the_passkey_and_opens_the_session` |
| Passkeys | «El registro acepta» | El registro acepta la atestación `none` y la propia, `packed` sin `x5c`, y rechaza otra aunque la biblioteca la acepte | `test_registration_takes_none_and_self_attestation` |
| Passkeys | «En el registro» | En el registro, el `authData` acepta solo `credProtect`, de 1 a 3, y otra extensión va al registro de eventos con su nombre | `test_registration_takes_only_cred_protect` |
| Passkeys | «Un `clientExtensionResults`», «Una ceremonia», «El servidor compara» | En el registro, un `clientExtensionResults` que no está vacío, `crossOrigin` verdadero u otro `origin` hacen fallar la ceremonia | `test_registration_client_must_be_clean` |
| Passkeys | «Un credential» | Un credential ID de más de 1023 bytes, o que ya es de otra passkey, hace fallar el registro | `test_credential_id_longer_than_1023_bytes_or_taken_fails` |
| Recuperación | «Un código equivocado» | Un código equivocado responde 400 de tipo `invalid-code`, y una passkey que falla no gasta un intento del código | `test_wrong_code_fails_and_a_failed_passkey_keeps_the_code` |
| Superadministrador | «El registro acepta» | El código de instalación registra al superadministrador mientras no hay otro, y uno equivocado responde 403 | `test_setup_code_registers_the_first_superadmin_once` |
| Superadministrador | «`POST /api/auth/register/options`» | Las opciones de la passkey responden 403 a un código de instalación que el registro no aceptaría | `test_setup_code_is_checked_before_the_passkey_options` |
| Superadministrador | «Un registro lleva el código» | El superadministrador se registra con el código de instalación en lugar del código enviado, y un registro con los dos o con ninguno responde 422 | `test_setup_code_replaces_the_code` |
| Superadministrador | «Si el producto usa la passkey, el superadministrador entra» | El superadministrador que se registra con el código de instalación vincula una passkey con el flag UV | `test_superadmin_registers_a_passkey_that_verified_the_user` |
| Superadministrador | «el superadministrador que presenta» | Si el producto usa la passkey, una contraseña equivocada del superadministrador cuenta su fallo como en cualquier cuenta, y la correcta responde 403 | `test_superadmin_does_not_sign_in_with_a_password` |
| Superadministrador | «el superadministrador que presenta» | El superadministrador que entra con una passkey sin el flag UV recibe 403 de tipo `user-verification-required`, sin contar un fallo | `test_superadmin_passkey_needs_the_uv_flag` |
| Passkeys | «Si el `signCount`» | Si el `signCount` no crece, el titular recibe un aviso | `test_sign_count_that_does_not_grow_notifies_the_holder` |
| Passkeys | «El login deja» | Al volver a autenticarse, `allowCredentials` lista las passkeys de la cuenta con sus `transports` | `test_reauth_options_list_the_passkeys_with_transports` |
| Cuentas | «Volver a autenticarse» | Volver a autenticarse renueva la misma fila con tokens nuevos y su `authenticated_at`, y los que el cliente traía dejan de valer | `test_reauth_renews_the_app_session_and_its_tokens` y `test_reauth_renews_the_web_session_in_its_cookie` |
| Cuentas | «Volver a autenticarse» | Una passkey de otra cuenta no vuelve a autenticar la sesión | `test_reauth_with_the_passkey_of_another_account_is_refused` |
| Cuentas | «Una operación», «Agregar, borrar» | Agregar o borrar una passkey y cambiar el correo o el teléfono piden haber vuelto a autenticarse en los últimos 5 minutos, o responden 403 de tipo `reauthentication-required` | `test_changes_need_a_reauth_within_5_minutes` |
| Passkeys | «Las passkeys», «`excludeCredentials` lista» | Vincular una passkey es un `PUT` que responde 201 y, repetido, 200; `excludeCredentials` lista las passkeys de la cuenta; la passkey guarda cuándo se vinculó, su evento lleva la IP, y el correo y el teléfono reciben un aviso con qué hacer y a quién escribir | `test_link_is_idempotent_and_notifies_every_address` |
| Passkeys | «El challenge de un registro» | Vincular una passkey con las opciones de otra cuenta falla | `test_link_refuses_the_options_of_another_account` |
| Passkeys | «El titular ve», «Cada passkey dice» | El titular ve sus passkeys, en páginas, con su nombre, su último uso y si puede sincronizarse, y borra la que quiera, con aviso; la de otra cuenta responde 404 | `test_passkeys_are_listed_and_deleted` |
| Cuentas | «El correo y el teléfono se cambian», «El correo se cambia» | El correo se cambia con un código enviado al nuevo, y el viejo recibe un aviso | `test_email_changes_with_a_code_to_the_new_one` |
| Cuentas | «El correo y el teléfono se cambian», «El correo se cambia» | El teléfono se cambia con un SMS al nuevo, y el viejo recibe un aviso | `test_phone_changes_with_an_sms_to_the_new_one` |
| Cuentas | «El correo se cambia» | Un correo o un teléfono que tiene otra cuenta responde 409 | `test_email_or_phone_of_another_account_is_a_409` |
| Cuentas | «Una cuenta se registra» | Una cuenta se registra con un teléfono, verificado con el código de su SMS | `test_registration_by_phone_verifies_the_phone` |
| Contraseñas | «Crear o cambiar» | La lista de bloqueo tiene al menos las 3000 contraseñas más comunes de 8 caracteres o más, en NFC y con `casefold` | `test_blocklist_holds_the_common_passwords_of_8_or_more` |
| Contraseñas | «La lista de bloqueo» | `blocklist.txt` sale de la lista del NCSC de `fuentes/` | `verificar.py --canone` |
| Contraseñas | «La contraseña se compara», «Una contraseña de la lista», «Crear o cambiar» | Crear o cambiar una contraseña la compara entera contra la lista, sin distinguir mayúsculas, y la rechaza con 422 de tipo `password-blocked` y el evento `authn_password_change_fail` | `test_password_on_the_blocklist_is_refused_with_its_type` |
| Contraseñas | «Una contraseña tiene», «Al medir el largo», «Toda contraseña» | Una contraseña tiene de 8 a 128 caracteres, y cada punto de código cuenta como uno, en NFC | `test_password_has_8_to_128_code_points_in_nfc` |
| Cuentas | «Vincular, volver», «Cada autenticador» | Agregar una contraseña responde 201, avisa a cada dirección y deja `authn_password_change` | `test_password_is_added_and_notifies` |
| Sesión | «`DELETE /api/account/sessions`» | Después de cambiar la contraseña las sesiones siguen abiertas, y `DELETE /api/account/sessions` cierra las demás después de volver a autenticarse | `test_change_keeps_the_sessions_and_the_holder_closes_the_others` |
| Contraseñas | «Cambiar la contraseña» | Cambiar la contraseña pone en cero sus fallos y la vuelve a habilitar | `test_change_resets_the_failures_and_enables` |
| Contraseñas | «Si el producto» | El superadministrador que intenta agregar una contraseña recibe 403 | `test_superadmin_does_not_add_a_password` |
| Cuentas | «Agregar, borrar» | Agregar o cambiar la contraseña pide volver a autenticarse | `test_password_change_needs_a_reauth` |
| Cuentas | «El registro lleva el código» | El registro acepta una contraseña: una de la lista no gasta el código, y con el código de instalación responde 403 | `test_registration_takes_a_password` |
| Cuentas | «El registro lleva el código» | El registro lleva una passkey con su nombre o una contraseña, no las dos | `test_registration_takes_one_authenticator` |
| Cuentas | «El repositorio declara sus métodos», «El repositorio declara en `OPEN_REGISTRATION`», «El repositorio declara en `HOLD_ADDRESSES`» | Un método que el producto no usa no tiene rutas, el código de autorización va con la passkey, la solicitud del código de una cuenta nueva, con el registro abierto, el alta sin aprobación, con un rol abierto, y las direcciones retenidas, si el producto las retiene | `test_a_method_the_product_does_not_use_has_no_routes` |
| Cuentas | «El repositorio declara en `OPEN_REGISTRATION`» | Con el registro cerrado, un registro con un código responde 403, y el primer superadministrador se registra con el código de instalación | `test_closed_registration_takes_only_the_setup_code` |
| Cuentas | «El repositorio declara sus métodos» | El registro acepta solo los autenticadores que usa el producto, y otro responde 422 | `test_registration_takes_only_the_methods_of_the_product` |
| Cuentas | «El repositorio declara en `USER_METHODS`» | Un usuario tiene al menos un método, y cada uno es del producto | `test_a_user_has_only_methods_of_the_product` |
| Cuentas | «Una cuenta vincula», «El repositorio declara en `USER_METHODS`» | Un rol sin la passkey no la vincula, no se registra con ella ni entra con ella: responde 403 | `test_a_role_without_the_passkey_links_none`, `test_a_role_without_the_passkey_does_not_register_with_one` y `test_a_role_without_the_passkey_does_not_sign_in_with_one` |
| Superadministrador | «Si el producto usa la passkey, el registro» | Si el producto no usa la passkey, el superadministrador se registra con el código de instalación y una contraseña, y entra y la cambia | `test_superadmin_without_passkey_uses_the_password` |
| Cuentas | «Volver a autenticarse» | Volver a autenticarse con la contraseña renueva la sesión, y una equivocada responde 401 | `test_reauth_with_the_password_renews_the_session` |
| Sesión | «Una app que entra», «Cada método para entrar» | El código del SMS abre la sesión por sus dos rutas, y una app recibe la respuesta del canje del código | `test_sms_signs_in_the_web_and_the_app` |
| Código por SMS | «Un teléfono de revisión», «Los teléfonos» | Un teléfono de revisión no recibe SMS y entra con su código fijo después de pedirlo, y otro teléfono recibe su SMS como siempre | `test_review_phone_signs_in_with_its_fixed_code_and_gets_no_sms` y `test_another_phone_still_gets_its_sms` |
| Código por SMS | «Los teléfonos», «El número de un teléfono» | Cada número de `review_codes` va en E.164 y su código tiene 6 dígitos | El tipo de `review_codes` en `config.py`, que no deja arrancar el servidor con otro valor |
| Código por SMS | «El código para entrar se pide», «Los 404 de la solicitud» | Pedir el código para entrar con un teléfono sin cuenta responde 404, y una IP que recibe 10 en 15 minutos queda bloqueada 30 minutos | `test_code_to_an_unknown_phone_is_a_404` |
| Código por SMS | «Cada fallo del código», «Si el producto» | Un código para entrar equivocado responde 400 de tipo `invalid-code` y cuenta un fallo del teléfono, que un código nuevo no reinicia y un inicio de sesión sí | `test_wrong_code_is_invalid_code_and_a_failure_of_the_phone` |
| Código por SMS | «Con el teléfono» | El teléfono espera desde el quinto fallo y se deshabilita al centésimo; el SMS sale a un teléfono habilitado y fuera de su espera, y deshabilitado responde 403 también al código correcto | `test_phone_waits_and_disables_like_any_authenticator` |
| Código por SMS | «Si el producto» | Si el producto usa la passkey, el superadministrador que pide el código recibe 403, uno equivocado cuenta su fallo como en cualquier cuenta, y uno correcto responde 403 | `test_superadmin_does_not_sign_in_with_sms` |
| Cuentas | «Volver a autenticarse» | Volver a autenticarse con el código del teléfono renueva la sesión, y una cuenta sin teléfono que lo pide recibe 409 | `test_reauth_with_sms_renews_the_session` |
| Cuentas | «El registro lleva el código» | Una cuenta con teléfono se registra sin autenticador si el producto usa el código por SMS; con correo, o sin el código, responde 422 | `test_registration_by_phone_takes_no_authenticator` |
| Código por SMS | «Cambiar el teléfono» | Cambiar el teléfono pone en cero sus fallos y lo vuelve a habilitar | `test_new_phone_resets_its_failures` |
| Código por SMS | «El teléfono es el autenticador» | Una cuenta con número sin su fila en `phone` es un error, no un teléfono desconocido | `test_a_phone_without_its_row_is_an_error` |
| Recuperación | «Una cuenta se recupera» | El código para recuperar va, a elección, al correo o al teléfono, con el `Host` en la última línea del SMS | `test_recovery_code_goes_to_the_email_or_the_phone` |
| Código por SMS | «Los 404 de la solicitud» | Los 404 de la solicitud del código para recuperar y del código para entrar bloquean juntos la IP al décimo | `test_unknown_address_is_a_404_counted_with_the_sms_code` |
| Recuperación | «Con el código», «El código vale» | Sin passkey, el código del correo restablece la contraseña en el momento, habilitada, con las sesiones abiertas como estaban; avisa a todas las direcciones, y el código vale una sola vez | `test_password_recovery_resets_it_and_keeps_the_sessions` |
| Recuperación | «Un código equivocado», «El correo, el teléfono», «Cada fallo de un código» | Un código equivocado responde 400 de tipo `invalid-code` y cuenta un fallo de su dirección; a los 100 responde 403 de tipo `recovery-disabled`, la otra dirección sigue, y un inicio de sesión las vuelve a habilitar | `test_wrong_code_counts_against_its_address` |
| Recuperación | «La recuperación», «Una recuperación» | Una cuenta con passkey que llega solo con el código del correo responde 202 y la tarea la aplica 24 horas después; el titular la ve, y cada vez avisa a todas las direcciones | `test_passkey_account_waits_24_hours_with_the_email_code` |
| Recuperación | «La recuperación» | El código del teléfono, o el del correo con el código guardado, se aplica en el momento, y el código guardado se gasta y vuelve uno nuevo con 200 | `test_phone_code_or_saved_code_applies_at_once` |
| Recuperación | «El titular ve» | El titular cancela la recuperación pendiente, y un inicio de sesión suyo también | `test_holder_or_a_sign_in_cancels_what_waits` |
| Recuperación | «Las opciones», «`POST /api/auth/recovery/passkey` verifica» | Las opciones de la recuperación piden el código, llevan el user handle y las passkeys de la cuenta, y el código sigue después de una ceremonia que falla | `test_recovery_links_a_passkey` |
| Recuperación | «Pedir o presentar» | El superadministrador que pide o presenta el código para recuperar recibe 403 | `test_superadmin_does_not_recover_with_a_code` |
| Recuperación | «Como último recurso» | `reset-passkeys` borra las passkeys y las sesiones de la cuenta y avisa, y su código vincula una passkey nueva, también de un superadministrador | `test_reset_passkeys_lets_a_superadmin_link_a_new_one` |
| Recuperación | «El titular tiene», «El código guardado» | El código guardado son 80 bits en 16 caracteres de base32, que pide volver a autenticarse, responde 201 o 200, se guarda como hash Argon2id, reemplaza al anterior y avisa a todas las direcciones | `test_saved_code_is_80_bits_shown_once_and_notifies` |
| Recuperación | «El correo, el teléfono» | Un código guardado equivocado cuenta su fallo aparte, a los 100 responde `recovery-disabled`, y el código enviado sigue | `test_saved_code_counts_its_failures_and_keeps_the_sent_one` |
| Contraseñas | «Una contraseña de la lista» | Una contraseña de la lista de bloqueo en la recuperación responde 422, y el código sigue | `test_blocked_password_keeps_the_code` |
| Cuentas | «`GET /api/account`» | `GET /api/account` responde la cuenta, con cuándo cambió y cuándo se deshabilitó la contraseña o el teléfono, y la lista de passkeys, cuándo se deshabilitó cada una | `test_account_shows_its_authenticators_and_which_are_disabled` |
| Cuentas | «`GET /api/account/failures`» | `GET /api/account/failures` responde en páginas los `authn_login_fail` y los `authn_token_reuse` de la cuenta, del más nuevo al más viejo, con su hora, la credencial, la IP y el user agent | `test_failures_list_each_failed_attempt_newest_first` |
| Cuentas | «`GET /api/account/failures`» | Un intento fallido con una passkey lleva su id | `test_failures_name_the_passkey` |
| Cuentas | «Volver a habilitar», «El titular vuelve», «Agregar, borrar», «Vincular, volver» | Volver a habilitar una passkey pide volver a autenticarse, pone en cero sus fallos, escribe su cambio y avisa a todas las direcciones; una que no está deshabilitada queda como está | `test_enabling_a_passkey_binds_it_again` |
| Código por SMS | «El teléfono se vuelve» | Volver a habilitar el teléfono pide volver a autenticarse, pone en cero sus fallos, escribe su cambio y avisa a todas las direcciones; sin teléfono responde 409 | `test_enabling_the_phone_binds_it_again` |
| Sesión | «Las sesiones» | La fila de la sesión guarda el user agent, y las sesiones se ven en páginas, de la más nueva a la más vieja, con su forma, su user agent, su creación, su último uso y si es la que llama | `test_sessions_are_listed_with_their_device` |
| Sesión | «`DELETE /api/account/sessions/{id}`» | Cerrar una sesión pide volver a autenticarse, la de otra cuenta responde 404 y cerrar la que llama es cerrar sesión | `test_holder_closes_one_session` y `test_closing_the_web_session_that_calls_clears_its_cookie` |
| Cuentas | «Borrar la cuenta», «Una cuenta que se borra o se deshabilita pierde en el momento sus autenticadores», «Una cuenta que se borra o se deshabilita pierde en el momento sus sesiones», «Vincular, volver» | Borrar la cuenta pide volver a autenticarse, borra sus autenticadores y sus sesiones, avisa a todas las direcciones y deja `user_deleted` | `test_holder_deletes_the_account` |
| Superadministrador | «Sobre su propia» | `DELETE /api/account` le responde 403 al superadministrador | `test_superadmin_does_not_delete_its_own_account` |
| Cuentas | «Lo que el producto» | Borrar o deshabilitar una cuenta llama una vez a `erasing` o a `disabling` de `services/cleanup.py`, con la cuenta, y su fallo deja la cuenta y no avisa | `test_holder_deleting_the_account_runs_the_cleanup_of_the_product`, `test_disabling_and_deleting_run_the_cleanup_of_the_product` y `test_a_failed_cleanup_changes_nothing_and_tells_nobody` |
| Cuentas | «El repositorio declara en `HOLD_ADDRESSES`», «Quien tiene `approve`» | La dirección de una cuenta borrada queda retenida en su tenant, solo con su hash, hasta que quien aprueba la libera, y otra vez si se vuelve a borrar | `test_a_deleted_address_waits_until_whoever_approves_frees_it` y `test_an_address_freed_registers_again` |
| Cuentas | «Quien tiene `approve`» | Libera solo quien tiene `approve` en ese tenant | `test_only_whoever_approves_in_the_tenant_frees` |
| Cuentas | «El repositorio declara en `HOLD_ADDRESSES`» | Rechazar una cuenta no retiene su dirección, ni borrarla en un producto que no las retiene | `test_a_rejected_or_unheld_address_stays_free` |
| Cuentas | «El repositorio declara en `HOLD_ADDRESSES`» | Una cuenta no cambia a un teléfono retenido | `test_an_account_does_not_change_to_a_held_phone` |
| Cuentas | «Si la historia» | La cuenta que nombra la historia del producto queda vacía, y nadie la lista ni la maneja | `test_an_account_the_history_names_stays_empty` |
| Sesión | «Lo que el producto» | Cerrar una sesión, por cualquier camino, y la purga de las vencidas llaman una vez a `closing` de `services/cleanup.py`, con cada sesión, antes de borrar su fila | `test_every_close_runs_the_cleanup_of_the_product` y `test_purge_runs_the_cleanup_of_the_product` |
| Recuperación | «El correo, el teléfono» | Cambiar el correo o el teléfono pone en cero los fallos de su camino de recuperación y lo vuelve a habilitar | `test_new_address_starts_its_recovery_with_no_failures` |
| Superadministrador | «Una cuenta sin `role`» | Una cuenta sin `role` `superadmin` recibe 403 en `/api/accounts` | `test_only_a_superadmin_manages_the_accounts` |
| Superadministrador | «`GET /api/stats/access`» | `GET /api/stats/access` responde 204 al superadministrador, 403 a otra cuenta y 401 sin sesión | `test_only_a_superadmin_opens_the_statistics` |
| Superadministrador | «Cada cambio del superadministrador» | Cada cambio del superadministrador sobre otra cuenta pide volver a autenticarse | `test_superadmin_changes_ask_a_fresh_authentication` |
| Superadministrador | «Sobre su propia» | Sobre su propia cuenta, las rutas de `/api/accounts/{id}` le responden 403 al superadministrador | `test_superadmin_does_not_act_on_itself` |
| Superadministrador | «El superadministrador ve» | El superadministrador ve las cuentas en páginas, de la más vieja a la más nueva, y las busca con `email` o `phone` exactos | `test_superadmin_finds_the_accounts` |
| Cuentas | «Una cuenta deshabilitada», «Una cuenta que se vuelve», «Una cuenta que se borra o se deshabilita pierde en el momento sus autenticadores», «Una cuenta que se borra o se deshabilita pierde en el momento sus sesiones» | Una cuenta deshabilitada conserva su correo y su teléfono, pierde sus autenticadores, lo que la recupera y sus sesiones, avisa a todas las direcciones y, al volver a habilitarla, no recupera lo que perdió | `test_disabling_takes_the_authenticators_and_the_sessions` |
| Cuentas | «Una cuenta que se borra o se deshabilita pierde en el momento sus sesiones» | Una sesión de una cuenta deshabilitada no vale ni se refresca | `test_disabled_account_opens_no_session` |
| Cuentas | «Pedir o presentar» | El canje de un código de autorización de una cuenta deshabilitada responde `invalid_grant` | `test_code_of_an_account_that_ended_is_invalid_grant` |
| Cuentas | «Pedir o presentar» | Pedir o presentar el código de recuperación de una cuenta deshabilitada responde 403 de tipo `account-disabled` | `test_disabled_account_recovers_nothing` |
| Cuentas | «Pedir o presentar» | Pedir o presentar el código por SMS de una cuenta deshabilitada responde 403 de tipo `account-disabled` | `test_disabled_account_gets_no_code_to_sign_in` |
| Superadministrador | «El superadministrador deshabilita» | El superadministrador borra otra cuenta, con aviso a todas las direcciones | `test_superadmin_deletes_another_account` |
| Superadministrador | «El superadministrador le» | El superadministrador le pone a otra cuenta un correo o un teléfono sin código, el viejo recibe un aviso, las sesiones de la cuenta se cierran, y uno de otra cuenta responde 409 | `test_superadmin_gives_an_address_the_holder_has` |
| Superadministrador | «El superadministrador da de alta» | Un superadministrador invita a otro, que entra con una passkey con el flag UV | `test_a_superadmin_invites_another` |
| Superadministrador | «El superadministrador cambia» | El superadministrador cambia el rol de otra cuenta: rige desde la petición siguiente, avisa a todas las direcciones y deja `authz_change` con los dos roles; el mismo rol no cambia nada | `test_superadmin_changes_the_role_of_another_account` |
| Superadministrador | «el superadministrador que recupera» | Un superadministrador recupera a otro: el código vale solo en la dirección que le puso, hasta que entra; con una contraseña responde 403, y con una passkey sin el flag UV, 403 de tipo `user-verification-required` | `test_superadmin_recovers_another_superadmin` |
| Superadministrador | «El superadministrador cierra las sesiones de otra» | El superadministrador cierra las sesiones de otra cuenta, o las de todas menos la que llama | `test_superadmin_closes_the_sessions_of_an_account_or_of_all` |
| WebSocket | «La web se autentica» | La web se conecta al WebSocket con la cookie, y una app, con `Authorization: Bearer` | `test_the_web_and_an_app_connect` |
| WebSocket | «Una sesión que no vale» | Una sesión que no vale, un token vencido o un handshake sin cookie ni token aceptan la conexión y la cierran con 4401 | `test_no_session_is_4401` |
| WebSocket | «Un handshake» | Un handshake con la cookie exige un `Origin` igual al de la web, y uno con `Authorization` no lo revisa | `test_cookie_needs_the_origin` |
| WebSocket | «Cerrar o borrar» | Cerrar o borrar una sesión cierra en el momento sus conexiones | `test_ended_session_closes_its_connections` y `test_session_that_ends_during_the_handshake_is_4401` |
| WebSocket | «La conexión de una app», «La app manda» | La conexión de una app vence con el último token de acceso que presentó, en un mensaje `access_token` que el servidor no contesta, aunque la app refresque antes | `test_app_connection_ends_with_its_token` |
| WebSocket | «La app manda» | Un token que no vale o que es de otra sesión cierra con 4401 | `test_token_of_another_session_is_4401` |
| WebSocket | «La conexión de una app» | La conexión de la web vence a los 30 días del último uso de su sesión, y el WebSocket no cuenta como uso | `test_web_connection_ends_30_days_after_the_last_use` |
| Cuentas | «El push de un aviso va a todas» | El aviso llega por push a cada sesión vigente, también a la que hizo el cambio y a las que el cambio cierra | `test_notice_reaches_every_device`, `test_disabled_account_hears_it_on_the_devices_it_loses` y `test_push_goes_to_the_live_sessions_of_the_account` |
| Cuentas | «El aviso dice a quién», «El push de un aviso abre» | El push de un aviso lleva el asunto y el texto del correo, abre `/account` y va por el canal `security` | `test_notice_reaches_every_device` y `test_content_of_a_notice_is_its_email` |
| Cuentas | «El aviso dice a quién» | El push va en el idioma del dispositivo | `test_push_goes_in_the_language_of_the_device` |
| Tenants | «El correo y el teléfono», «Una cuenta sin tenant y una de un tenant» | El correo y el teléfono se repiten solo en otro tenant, y las cuentas sin tenant no comparten ninguno | `test_an_address_repeats_only_in_another_tenant` |
| Tenants | «Una cuenta sin tenant y una de un tenant» | Una cuenta sin tenant y una de un tenant no comparten correo ni teléfono | `test_an_account_without_a_tenant_shares_no_address_with_one_of_a_tenant` |
| Tenants | «El superadministrador ve», «Una cuenta de un tenant deshabilitado» | El superadministrador crea, renombra, deshabilita y habilita un tenant; deshabilitarlo cierra las sesiones de sus cuentas, que no entran | `test_superadmin_creates_renames_disables_and_enables_a_tenant` |
| Tenants | «El superadministrador ve» | Solo el superadministrador maneja los tenants | `test_only_a_superadmin_manages_the_tenants` |
| Tenants | «La sesión lleva el `tenant_id`» | La sesión lleva el tenant de su cuenta | `test_a_session_keeps_the_tenant_of_its_account` |
| Tenants | «Al entrar con contraseña» | Una contraseña que coincide en varios tenants responde 409 con esos tenants y sin sesión, y con `tenantId` entra | `test_a_password_of_several_tenants_asks_for_the_tenant` |
| Tenants | «Al entrar con contraseña», «Una petición» | La contraseña de una de las cuentas la elige, y una de ninguna cuenta un fallo en cada una | `test_the_password_settles_the_tenant_it_matches` |
| Tenants | «Al entrar con contraseña» | El código por SMS de un teléfono de varios tenants responde 409 y queda, y con `tenantId` entra y se gasta | `test_the_code_of_a_phone_of_several_tenants_asks_for_the_tenant` |
| Tenants | «La recuperación» | La recuperación de una dirección de varios tenants responde 409, y con `tenantId` recupera esa cuenta | `test_the_recovery_of_an_address_of_several_tenants_asks_for_the_tenant` |
| Tenants | «`reset-passkeys` nombra» | `reset-passkeys` pide el tenant de una dirección de varios | `test_reset_passkeys_of_several_tenants_needs_the_tenant` |
| Tenants | «La passkey ya» | El `user.name` de la passkey lleva el nombre del tenant | `test_the_passkey_names_the_tenant_of_its_account` |
| Tenants | «Fundar un tenant», «Un tenant fundado» | Un código funda el tenant y su cuenta, aprobada, con el rol de quien funda y la sesión en ese tenant; un código equivocado no crea nada, y `founded` recibe `data` | `test_whoever_founds_a_tenant_signs_in_with_it` |
| Tenants | «Quien tiene una cuenta en un tenant funda» | Quien tiene una cuenta en un tenant funda otro con otra cuenta, y la dirección de una cuenta sin tenant responde 409 | `test_whoever_has_an_account_in_a_tenant_founds_another` |
| Tenants | «Sin `FOUNDER_ROLE`» | Sin el rol de quien funda, fundar un tenant no tiene rutas | `test_a_method_the_product_does_not_use_has_no_routes` |
| Tenants | «`FOUNDER_ROLE` de `methods.py` es» | El rol de quien funda es de todo el tenant, no es abierto y tiene `approve` | `test_whoever_founds_a_tenant_manages_it` |
| Tenants | «La cuenta que se da» | Quien se da de alta con el enlace espera sin sesión, entrar responde `approval-pending`, y quien aprueba le da el rol | `test_one_who_joins_by_the_link_waits_for_the_approval` |
| Tenants | «El repositorio», «El alta con un rol» | Quien pide un rol abierto entra con un solo código, aprobado y con ese rol, y otro rol responde 422 sin gastar el código | `test_an_open_role_joins_without_an_approval` |
| Tenants | «El enlace lleva a la pieza» | El enlace de un tenant deshabilitado, o de ninguno, responde 404 | `test_a_disabled_tenant_takes_no_one` |
| Tenants | «Una cuenta de un tenant con `approve` cambia» | Quien tiene `approve` cambia el rol, deshabilita, habilita y borra las cuentas que alcanza | `test_whoever_approves_manages_the_accounts_it_reaches` |
| Tenants | «Quien aprueba» | Aprobar y rechazar avisan al titular, con el nombre del tenant | `test_approving_and_rejecting_tell_the_holder` |
| Tenants | «Una persona que se da» | `POST /api/auth/join` pide `data` y `joined` la recibe con la cuenta, en su tenant | `test_the_product_keeps_what_one_who_joins_writes` |
| Tenants | «Cada petición» | Un tenant lee y escribe solo sus filas, una cuenta sin tenant solo las sin tenant, y sin alcance la consulta falla | `test_a_tenant_reads_and_writes_only_its_rows` |
| Tenants | «Sin un superadministrador» | Cruzar los tenants dura solo la búsqueda | `test_crossing_the_tenants_lasts_only_the_search` |
| Tenants | «`account` y `account_session`» | Un autenticador y un push llevan el tenant de su cuenta o de su sesión, y no otro | `test_a_row_of_an_account_carries_its_tenant` |
| Tenants | «`account` y `account_session`», «Una cuenta de un tenant con `approve` o `recover`» | La política limita al tenant aunque la ruta olvide filtrarlo | `test_the_policy_holds_without_the_filter_of_the_code` |
| Tenants | «Una cuenta de un tenant con `recover`», «Una cuenta de un tenant con `approve` o `recover`» | Quien recupera cambia la dirección solo en su tenant, y una de otro responde 404 | `test_whoever_recovers_gives_an_address_only_in_its_tenant` |
| Tenants | «Una cuenta de un tenant con `approve` o `recover`» | Una cuenta de un tenant ve solo las cuentas de su tenant | `test_the_account_of_a_tenant_lists_only_its_tenant` |
| Tenants | «Hacer superadministrador» | Una cuenta de un tenant no es superadministrador | `test_the_superadmin_is_no_role_of_a_tenant` |
| Tenants | «Una cuenta de un tenant no se da» | El superadministrador aprueba en cualquier tenant | `test_the_superadmin_approves_in_any_tenant` |
| Roles y permisos | «Un rol da solo roles» | Un rol da y alcanza solo roles cuyos permisos tiene, y nadie da el superadministrador | `test_a_role_gives_and_reaches_only_roles_whose_permissions_it_has`, `test_whoever_approves_gives_no_role_it_does_not_give` |
| Roles y permisos | «Un rol da solo roles» | Quien tiene `approve` da solo un rol cuyos permisos tiene | `test_whoever_approves_gives_only_a_role_it_gives` |
| Roles y permisos | «Canone define» | Una cuenta sin `approve` ni `recover` no maneja cuentas | `test_an_account_without_permissions_manages_no_account` |
| Roles y permisos | «Dos roles se comparan» | Si a cada rol le falta un permiso del otro, ninguno da ni alcanza al otro, y los da quien tiene los de los dos | `test_two_roles_with_different_permissions_do_not_give_each_other` |
| Roles y permisos | «El repositorio declara en `PERMISSIONS`» | El seeder escribe los permisos iniciales una sola vez, y otro despliegue deja lo que se cambió | `test_the_first_permissions_are_written_only_once` |
| Roles y permisos | «El repositorio declara en `PERMISSIONS`», «`superadmin` y `user`» | Un rol empieza solo con permisos que se le pueden dar | `test_a_role_starts_only_with_what_it_may_be_given` |
| Roles y permisos | «Un superadministrador da», «`GET /api/account`» | Un permiso dado o quitado vale desde la petición siguiente, y cada cambio deja su evento | `test_a_superadmin_changes_the_permissions_of_a_role` |
| Roles y permisos | «Un superadministrador da», «`GET /api/roles`» | Solo un superadministrador cambia los permisos; quien aprueba ve los roles que da | `test_only_a_superadmin_changes_the_permissions` |
| Roles y permisos | «`superadmin` y `user`» | El superadministrador y `user` no reciben permisos, y un rol abierto no recibe `approve` ni `recover`, ni con una fila que lo diga | `test_a_role_takes_only_the_permissions_it_may_have` |
| Roles y permisos | «`GET /api/roles`» | Los roles se paginan | `test_the_roles_are_paged` |
| Roles y permisos | «Los roles y los permisos» | Una ruta que pide un permiso responde 403 a quien no lo tiene | `test_a_route_asks_for_a_permission` |
| Divisiones | «Una cuenta es de una división» | La división de una cuenta es de su tenant, y una cuenta sin tenant no tiene división | `test_a_division_is_of_the_tenant_of_its_accounts` |
| Divisiones | «Una división decide» | Con el enlace de una división cerrado, un rol abierto responde 403 y no gasta el código; abierto, entra aprobado | `test_a_division_opens_its_link_to_the_open_roles` |
| Invitaciones | «Mientras nadie», «La persona acepta» | No hay cuenta hasta que la persona acepta, y entonces nace aprobada y con sesión; el enlace vale una vez | `test_whoever_accepts_gets_an_approved_account_and_a_session` |
| Invitaciones | «El mensaje dice», «El enlace es» | El mensaje dice quién invita y no a quién, y la base guarda solo el hash del token | `test_the_message_names_who_invites_and_no_person` |
| Invitaciones | «`PUT /api/invitations/{id}`» | Repetida es la misma y no manda nada, y otra con su id o su dirección responde 409 | `test_an_invitation_repeated_is_the_same` y `test_whoever_has_an_account_is_not_invited` |
| Invitaciones | «Una respuesta que», «El enlace vale 7 días» | La quinta respuesta equivocada bloquea el enlace, y mandarla otra vez da uno nuevo y mata el anterior | `test_the_fifth_wrong_answer_blocks_the_link` |
| Invitaciones | «El enlace vale 7 días», «La página del enlace» | Un enlace vencido, anulado, o de un tenant o una división deshabilitados responde 404 | `test_a_link_that_ended_opens_nothing` |
| Invitaciones | «Invita quien» | Quien es de una división invita solo a ella, y ve y anula solo las suyas | `test_whoever_is_of_a_division_invites_only_to_it` |
| Invitaciones | «Invita quien», «`PUT /api/invitations/{id}`» | Invita solo quien tiene `approve` y volvió a autenticarse, a su tenant y con un rol que da | `test_only_whoever_approves_invites` |
| Invitaciones | «El repositorio declara» | `accepted` recibe lo que escribió quien invitó, con la cuenta en su tenant | `test_the_product_keeps_what_whoever_invited_wrote` |
| Invitaciones | «`inviting`, de `methods.py`» | Lo que el producto rechaza no deja invitación ni manda el mensaje | `test_the_product_refuses_what_whoever_invites_wrote` |
| Divisiones | «El enlace de una división» | La cuenta queda en la división del enlace, su código no vale con otro, y la ve quien aprueba en ella | `test_the_link_of_a_division_leaves_the_account_in_it` |
| Divisiones | «El enlace de una división» | El enlace de una división deshabilitada, de otro tenant o que no existe responde 404 | `test_a_link_takes_no_division_of_another_tenant_nor_a_disabled_one` |
| Divisiones | «Una cuenta de una división con `approve`» | Quien es de una división ve y maneja solo a la gente de ella | `test_whoever_is_of_a_division_manages_only_its_people` |
| Divisiones | «Una cuenta de una división con `approve`» | Quien es de todo el tenant maneja a la gente de todas las divisiones, y la filtra por una | `test_whoever_is_of_the_whole_tenant_manages_its_divisions` |
| Divisiones | «El repositorio declara en `DIVISION_ROLES`» | Un rol de división va solo con una cuenta de una división, y uno de todo el tenant, solo con una sin ella | `test_a_role_goes_only_with_its_own_kind_of_account`, `test_a_role_fits_by_its_division` y `test_an_open_role_joins_only_by_a_link_of_its_kind` |
| Divisiones | «Un rol de división en una cuenta», «El repositorio declara en `DIVISION_PERMISSIONS`» | Un rol de división no tiene permisos sin una división, ni uno que alcance todo el tenant | `test_the_role_of_a_division_never_reaches_the_whole_tenant` |
| Divisiones | «El producto pone las rutas» | Deshabilitar una división cierra las sesiones de sus cuentas, que no entran, y una sesión suya no vale ni se refresca | `test_disabling_a_division_closes_its_sessions` y `test_a_session_of_a_disabled_division_is_worth_nothing` |
| Cuentas | «Quien tiene `approve`» | Quien es de una división no libera una dirección retenida | `test_whoever_is_of_a_division_frees_no_held_address` |
