# Las comprobaciones que guardan los ADR

Tema pendiente: pasar a [comprobaciones/](../comprobaciones/README.md) lo que el «Contexto» de los ADR de Canone dice que se comprobó del software de terceros ([ADR-0301](../adr/0301-las-comprobaciones-de-los-adr-se-pasan-todas-al-registro.md)). Mientras no se cierre, antes de probar algo se busca también en los ADR ([principios.md](../principios.md#antes-de-comprobar)).

## Estado (verificado 2026-12-16)

Ninguna pasada todavía. Una búsqueda en el «Contexto» de cada ADR («comprobado», «se comprobó», «se probó», «probado en», «reproduce» o una tabla con «Resultado») encuentra 91 ADR. La búsqueda no distingue: hay que leer cada uno.

0013, 0014, 0050, 0073, 0074, 0080, 0097, 0098, 0099, 0100, 0110, 0126, 0133, 0143, 0144, 0145, 0147, 0148, 0150, 0153, 0155, 0157, 0158, 0159, 0161, 0163, 0165, 0166, 0167, 0168, 0169, 0170, 0171, 0172, 0173, 0174, 0175, 0178, 0179, 0182, 0184, 0185, 0187, 0188, 0189, 0190, 0193, 0194, 0195, 0196, 0197, 0198, 0199, 0200, 0201, 0202, 0203, 0204, 0207, 0208, 0209, 0210, 0211, 0213, 0214, 0215, 0216, 0221, 0222, 0224, 0226, 0227, 0233, 0237, 0238, 0239, 0243, 0244, 0245, 0246, 0247, 0248, 0252, 0254, 0255, 0256, 0262, 0267, 0273, 0291 y 0293.

## Qué falta

Por cada ADR de la lista:

1. Separar lo comprobado del software de terceros de lo que no lo es: lo del propio Canone, como lo que hace `verificar.py` o la plantilla, se queda en el ADR.
2. Pasar cada comprobación como una fila de `comprobaciones/<plataforma>.md`, con sus versiones, su sistema y la fecha del ADR. Si el CI puede repetirla, con su prueba.
3. En el ADR, reemplazar la comprobación por el enlace a su fila.
4. Borrar el ADR de la lista.

Al vaciarse la lista, se borra el último párrafo de «Antes de comprobar» de `principios.md` y este archivo.
