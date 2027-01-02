# ADR-0362 · Un tenant lo puede fundar quien lo va a administrar, si el repositorio lo permite

- **Estado:** Aceptada. El usuario confirmó el 2027-01-02 los puntos 1 a 3. Se eligieron al construirlo *(propuesta)*:
  los puntos 4 a 8
- **Fecha:** 2027-01-02
- **Alcance:** «Tenants» de `autenticacion.md`; `methods.py`, `main.py`, `routers/auth.py`, `routers/passkey.py`,
  `schemas/auth.py`, `services/registration.py` y `services/tenants.py` de `plantilla/server/`

## Contexto

Según el [ADR-0320](0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md),
solo el superadministrador creaba un tenant, y su primer administrador entraba con una invitación o con el enlace y la
aprobación de un superadministrador. La regla salió de los cuatro repositorios con tenants de entonces (navetta, posta,
presenze y servizio), donde la plataforma crea cada empresa. Raccolta necesita lo contrario: el dueño de un negocio lo
crea solo desde la web o la app, sin esperar a un operador (su ADR-0039).

## Decisión

1. Fundar un tenant es una opción de cada repositorio, apagada por omisión.
2. El superadministrador sigue creando tenants en todo repositorio, la use o no.
3. Raccolta la usa.
4. `FOUNDER_ROLE` de `methods.py` es el rol de quien funda, o `None`. Es un rol de todo el tenant, no es abierto y
   tiene `approve`.
5. `POST /api/auth/found/code` manda el código a la dirección, y `POST /api/auth/found/cookie` y `/found/token` reciben
   la dirección, el código, el nombre del tenant, el primer autenticador y `data` (`FoundData`). En una transacción
   crean el tenant y la cuenta, aprobada, y abren la sesión; `founded` de `methods.py` guarda `data`. Sin
   `FOUNDER_ROLE`, el servidor no las monta.
6. Quien tiene una cuenta en un tenant funda otro con otra cuenta. La dirección de una cuenta sin tenant no funda
   ninguno: 409.
7. `POST /api/auth/register/options` recibe `tenantName`, para que la passkey de quien funda lleve el nombre del tenant
   que todavía no existe.
8. Contra las altas en masa bastan los límites del código; el superadministrador deshabilita un tenant falso.

## Consecuencias

- Un repositorio que vende por contrato sigue igual: no declara `FOUNDER_ROLE`.
- `api_router` de `main.py`, que cada repositorio completa, recibe `founder_role`.
- Pueden quedar tenants que nadie usa. Si llegan a molestar, se decide si se deshabilitan solos.

## Descartado

- **Solo el superadministrador crea tenants:** obliga a un operador por cada negocio nuevo en un producto de alta
  directa.
- **Un interruptor y un rol por separado:** dos valores que pueden contradecirse, como permitir sin rol.
- **Fundar con el registro abierto, y crear el tenant después:** la cuenta nacería sin tenant, y una cuenta sin tenant
  no comparte dirección con una de un tenant.
- **Un límite propio para fundar:** el código ya limita cada dirección y cada IP.
