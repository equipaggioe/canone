# Pillow sin versión corregida

Tema pendiente: **decidido; se cierra cuando salga Pillow 13.1.0**.

## Estado (verificado 2026-12-22)

| Pieza | Estado |
| :--- | :--- |
| Aviso | `GHSA-rr9w-vmjp-9cg9` (CVE-2026-137940), publicado el 2026-12-22: una división o un módulo de `ImageMath` puede provocar una excepción del procesador. Afecta a toda versión hasta la 13.0.0, la última en PyPI, y no hay ninguna corregida |
| Servidor de la plantilla | Usa `Image` e `ImageOps` en `services/files.py`, no `ImageMath` |
| `pip-audit` del job `server` de `plantilla/.github/workflows/ci.yml` y de `infra.yml` | Lo ignora con `--ignore-vuln GHSA-rr9w-vmjp-9cg9`, como pide [python.md](../plataformas/python.md). Sin eso, los dos fallan desde el 2026-12-22 |

## Al cerrarlo

Subir la fila de Pillow de [stack.md](../stack.md#fastapi) a 13.1.0, quitar el `--ignore-vuln` de los
dos workflows y de cada repo que copió el `ci.yml`, y borrar este archivo.
