# ADR-0343 · El stack de Qt suma pyrage para cifrar un archivo

- **Estado:** Aceptada el 2026-12-28 por el desarrollador
- **Fecha:** 2026-12-28
- **Alcance:** el bloque de Qt de [`stack.md`](../stack.md#qt) y «Almacenamiento» de [`plataformas/qt.md`](../plataformas/qt.md#almacenamiento)

## Contexto

Consola guarda en su disco, en claro, la configuración de cada repositorio con sus credenciales. keyring no
sirve para guardarla: el llavero de Windows rechazó un valor de 2354 caracteres, el largo del mayor que hay.
El stack no tenía con qué cifrar un archivo.

## Decisión

1. El bloque de Qt suma **pyrage 1.4.0**, su última versión estable.
2. Un archivo con secretos que la app guarda en el disco se cifra con pyrage, en el formato `age`, y su clave
   va en keyring.

## Consecuencias

- El archivo lo abre también el programa `age`, sin la app que lo escribió.
- Quien pierde la clave pierde el archivo: cada app decide cómo se respalda.

## Descartado

- **cryptography y PyNaCl:** el formato del archivo lo diseñaría cada app, y solo lo abriría ella.
- **pykeepass:** es GPL-3.0, y obliga a una licencia compatible al publicar un binario que la lleva.
