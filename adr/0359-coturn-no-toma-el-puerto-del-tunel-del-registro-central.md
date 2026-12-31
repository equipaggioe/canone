# ADR-0359 · coturn no toma el puerto del túnel del registro central

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-31 el punto 1. Se eligió al construirlo *(propuesta)*: el
  punto 2
- **Fecha:** 2026-12-31
- **Alcance:** «Coturn» de `despliegue.md`, `install.py --central` y `uninstall.py`

## Contexto

coturn releva por UDP del 49152 al 65535, y el túnel del registro central escucha en el 51820, dentro de ese rango. Con
el túnel arriba no hay problema: coturn toma otro puerto. Al revés sí: si el túnel se reinicia mientras una llamada
ocupa el 51820, WireGuard no levanta ([comprobado](../comprobaciones/despliegue.md)) y la máquina deja de recibir los
registros de las demás.

## Decisión

1. systemd le niega a coturn ese puerto, con `SocketBindDeny=udp:51820` en su servicio. El rango no cambia.
2. La regla la pone `--central`, también sin coturn instalado: así no depende del orden en que se agregan.

## Consecuencias

- Solo coturn tiene negado el 51820: WireGuard y los demás programas lo usan igual.
- El firewall no cambia.

## Descartado

- **Empezar el rango después del 51820:** se aparta del rango del RFC 8656 en toda máquina con coturn, por un túnel que
  solo existe en una.
- **Una opción de coturn:** no tiene ninguna que excluya un puerto de su rango.
