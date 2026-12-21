# ADR-0314 · El firewall del proveedor abre los mismos puertos que el de la máquina

- **Estado:** Reemplazada por [ADR-0315](0315-el-firewall-del-proveedor-deja-entrar-todo-y-filtra-solo-el-de-la-maquina.md)
- **Fecha:** 2026-12-21
- **Alcance:** [`despliegue.md`](../plataformas/despliegue.md)

## Contexto

«Firewall» de `despliegue.md` decía solo qué abre el nftables de la máquina. La máquina de equipaggio tiene además el firewall del proveedor, fuera de ella. `install.py --mail` abrió el 25 en nftables, pero el firewall del proveedor no lo dejaba pasar: del 2026-12-01 al 2026-12-21 a las 10:30 UTC, Postfix no registró ninguna conexión de afuera, y desde que el usuario abrió el 25 en el firewall del proveedor llegan.

## Decisión

1. Si el proveedor filtra con un firewall propio, ese firewall abre los mismos puertos que «Firewall» abre a internet, y ningún otro.

## Consecuencias

- Hay dos barreras: si el firewall de la máquina falla o queda mal, el del proveedor sigue cortando lo demás ([NIST SP 800-41 §5.1](../fuentes/nist/sp800-41r1.txt), *Create defense-in-depth*).
- `install.py` abre solo el de la máquina. Un puerto nuevo, como el de `--mail`, `--turn` o `--central`, se abre también a mano en el del proveedor: si falta, no llega, y desde la máquina no se ve por qué ([NIST SP 800-41 §3.3](../fuentes/nist/sp800-41r1.txt)).
- El firewall de la máquina no da por hecho lo que corta el del proveedor: sigue descartando todo lo que su sección no deja entrar.

## Descartado

- **Que el firewall del proveedor deje entrar todo y filtre solo el de la máquina:** un solo lugar que configurar, pero sin otra barrera si el de la máquina falla.
