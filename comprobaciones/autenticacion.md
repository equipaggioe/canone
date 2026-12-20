# Comprobaciones de autenticación

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Qué rechaza `webauthn` al verificar la respuesta de un autenticador de software | Un `type`, un challenge, un `origin` o un `rpIdHash` que no son los esperados, la falta del bit UP o del UV exigido, BS sin BE, un `alg` fuera de la lista, una firma inválida y un `signCount` que no sube | webauthn 3.0.1 | Sin anotar | 2026-11-09 | A mano |
| Qué acepta `webauthn` al verificar la respuesta de un autenticador de software | Un credential ID de 1024 bytes, `crossOrigin`, `topOrigin`, cualquier extensión en el `authData` o en `clientExtensionResults`, la atestación `packed` propia y un BE distinto del guardado | webauthn 3.0.1 | Sin anotar | 2026-11-09 | A mano |
| Qué rechaza y qué acepta PyJWT con `algorithms=["HS256"]` y `exp` y `sid` obligatorios | Rechaza `none`, HS512, una firma inválida, `exp` vencido y la falta de `exp` o de `sid`. Acepta cualquier `typ` y cabeceras con `kid` o `jku` | PyJWT 2.15.1 | Sin anotar | 2026-11-09 | A mano |
| Una app de `flutter build web` o de `flet build web` recibe y manda la cookie de sesión de su mismo origen | Sí: va al endpoint del servidor en su misma pestaña, vuelve con la cookie `HttpOnly` y `SameSite=Strict`, que `document.cookie` no ve, y sus peticiones a `/api` la llevan | Flet 1.1.2 | Chrome | 2026-11-19 | A mano |
| Qué guarda `PasswordHash.recommended()` de pwdlib, y si normaliza | `$argon2id$v=19$m=65536,t=3,p=4$…`, en formato PHC y con una sal distinta en cada hash. No normaliza: «café» en NFD no verifica contra su hash en NFC | pwdlib 0.4.2; argon2-cffi 25.1.0 | Sin anotar | 2026-11-20 | A mano |
| Una cookie `__Host-` `SameSite=Strict` del endpoint que inicia el flujo llega al de retorno | Sí, tras un 302, un `POST` y un 303 en el mismo origen | Sin anotar | Chrome 157 sin interfaz | 2026-11-20 | A mano |
| Qué devuelve `getClientExtensionResults()` con una llave virtual CTAP 2.1 y con un autenticador de plataforma virtual | `{}` en el registro y en el login, y el `authData` no trae extensiones. Sin confirmar si la llave virtual admite `credProtect` | Sin anotar | Chrome 157 sin interfaz | 2026-11-20 | A mano |
| Windows 10 tiene la API de WebAuthn con un autenticador del sistema | Sí: en Windows 10 22H2, `webauthn.dll` da la versión 2 de su API y dice que hay un autenticador del sistema con verificación del usuario. No se creó ni se usó una passkey | Sin anotar | Windows 10 22H2 | 2026-11-24 | A mano |
| pwdlib funciona sin argon2 | No: falla | pwdlib 0.4.2 | Sin anotar | 2026-11-25 | A mano |
