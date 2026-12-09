# ADR-0281 · Cada pieza ofrece los métodos para entrar que elige su repositorio

- **Estado:** Aceptada el 2026-12-08 por el desarrollador. Los puntos 2 a 4 son *(propuesta)*
- **Fecha:** 2026-12-08
- **Alcance:** `autenticacion.md`

## Contexto

`autenticacion.md` pedía que cada pieza ofreciera todos los métodos del producto que tiene su
plataforma. banditore declara la passkey y el código por SMS en `METHODS`: sus apps entran solo con
el código por SMS, porque sus cuentas no guardan nada que valga robar, y su panel solo con la
passkey del superadministrador. La regla obligaba a ofrecer en cada pieza un método que su público
no necesita.

## Decisión

1. Cada pieza ofrece los métodos del producto que elige su repositorio, entre los que tiene su
   plataforma según la tabla de «Cuentas».
2. *(propuesta)* La `arquitectura/` del repositorio dice qué métodos ofrece cada pieza.
3. *(propuesta)* La pantalla para entrar ofrece primero la passkey si la pieza la ofrece y el dispositivo la
   tiene.
4. *(propuesta)* Solo una app con más de un método guarda el último con que entró.

## Consecuencias

- `METHODS` sigue siendo del producto: el servidor monta las rutas de todos sus métodos, y una
  pieza que no ofrece uno no lo cierra en el servidor.
- Una pieza que deja fuera un método no necesita un ADR que se aparte de la convención.

## Descartado

- Declarar los métodos por pieza en el servidor, para que rechace un método que la pieza no
  ofrece: el servidor no sabe con certeza qué pieza llama, y el `User-Agent` lo escribe el cliente.
