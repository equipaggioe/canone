# ADR-0282 · Una cuenta vincula y usa solo los métodos de su rol

- **Estado:** Aceptada el 2026-12-09 por el desarrollador. Los puntos 2 a 4 son *(propuesta)*
- **Fecha:** 2026-12-09
- **Alcance:** «Cuentas» de `autenticacion.md`, y la plantilla de `server/`

## Contexto

Cada pieza ofrece los métodos que elige su repositorio, pero el servidor dejaba a cualquier cuenta
vincular y usar todos los métodos del producto. En banditore, las apps entran solo con el código
por SMS y solo el panel de los superadministradores usa la passkey. Aun así, una cuenta de las apps
podía vincular una passkey por `PUT /api/account/passkeys/{id}`, y entrar con ella, aunque ninguna
app lo ofrece.

Declarar los métodos por pieza no sirve, porque el servidor no sabe con certeza qué pieza llama. El
rol, en cambio, lo sabe por la cuenta. La plantilla ya restringía al superadministrador: donde el
producto usa la passkey, el código por SMS y la contraseña le respondían 403.

## Decisión

1. Una cuenta vincula, registra y recupera solo los autenticadores de su rol, y entra o vuelve a
   autenticarse solo con los métodos de su rol. Otro método responde 403.
2. *(propuesta)* El repositorio declara en `USER_METHODS` de `methods.py` los métodos de una cuenta
   que no es superadministrador, entre los de `METHODS`. En la plantilla vale `METHODS`.
3. *(propuesta)* `authenticators.of(role)` da los métodos de un rol: el superadministrador tiene solo
   la passkey si el producto la usa, y si no, todos los del producto. `authenticators.refuse`
   responde el 403 en cada punto que antes comparaba el rol con `Role.SUPERADMIN`.
4. *(propuesta)* Las pruebas canónicas que usan un usuario con passkey le dan todos los métodos del
   producto con un fixture `every_method`, como la plantilla. Cada prueba de un rol sin la passkey
   se la vuelve a quitar.

## Consecuencias

- Las reglas del superadministrador que ya respondían 403 al código por SMS y a la contraseña son
  ahora un caso de esta.
- En un repositorio que restringe `USER_METHODS`, las pruebas canónicas de la passkey corren con un
  usuario que la tiene. La configuración propia del repositorio la prueban
  `test_a_user_has_only_methods_of_the_product` y las tres pruebas de un rol sin la passkey.

## Descartado

- Dejar que cualquier cuenta vincule cualquier método del producto, y corregir solo la
  documentación: una pieza dejaría de controlar lo que ofrece.
- Una restricción solo en el repositorio que la necesita: su copia de la plantilla se separaría de
  canone.
