# ADR-0358 · El usuario de una credencial de TURN lleva una parte al azar

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-31 el punto 1. Se eligió al construirlo *(propuesta)*: el
  punto 2
- **Fecha:** 2026-12-31
- **Alcance:** «Llamadas de voz y video» de `fastapi.md`

## Contexto

El usuario de una credencial era solo su vencimiento, en segundos, para no decir de quién es. Dos credenciales
pedidas en el mismo segundo tenían así el mismo usuario, y coturn cuenta sus 10 asignaciones (`user-quota`) por
usuario.

Los dos lados de una llamada piden la suya casi a la vez. Con el mismo usuario, el segundo reinicio de ICE dio el
error 486; con uno distinto por lado, ninguno ([comprobado](../comprobaciones/despliegue.md)).

## Decisión

1. El usuario es `<vencimiento>:<azar>`, distinto en cada credencial. Sigue sin llevar la cuenta.
2. La parte al azar son 128 bits.

## Consecuencias

- Cada credencial tiene sus 10 asignaciones, también las de un mismo cliente.
- `turnserver.conf` no cambia: `use-auth-secret` ya lee el vencimiento hasta los dos puntos.

## Descartado

- **Subir `user-quota`:** los dos lados seguirían compartiéndolo, y una credencial sola abriría más relays.
- **La cuenta después de los dos puntos:** coturn recibe el usuario sin cifrar.
