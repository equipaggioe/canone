# ADR-0345 · La entrega de correos y SMS está en `sending.py`

- **Estado:** Aceptada el 2026-12-29 por el desarrollador
- **Fecha:** 2026-12-29
- **Alcance:** `services/sending.py` y `tests/test_sending.py` de la plantilla del servidor

## Contexto

El archivo canónico que manda cada correo y SMS se llamaba `services/deliveries.py`. En un producto de
envíos, como Consegne, *delivery* es el centro del dominio: su servicio y su prueba llevan el mismo nombre,
y copiar la plantilla los pisa.

## Decisión

El archivo se llama `services/sending.py`, y su prueba, `tests/test_sending.py`. Lo que hacen no cambia.

## Consecuencias

- Los ocho repositorios que lo tenían lo renombran en el mismo día.
- [ADR-0268](0268-un-codigo-sale-dentro-de-la-peticion-y-uno-que-no-sale-responde-503.md) nombra el archivo
  como se llamaba entonces.

## Descartado

- **Que cada producto de envíos renombre lo suyo:** obliga a cambiar la palabra de su tabla, su API y sus
  pantallas por un archivo que no es del dominio.
