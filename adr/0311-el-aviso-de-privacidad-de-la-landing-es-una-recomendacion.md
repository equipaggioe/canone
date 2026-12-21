# ADR-0311 · El aviso de privacidad de la landing es una recomendación

- **Estado:** Aceptada. El usuario lo pidió (2026-12-21): que Canone pida el aviso de privacidad, pero no lo exija
- **Fecha:** 2026-12-21
- **Alcance:** [`sveltekit.md`](../plataformas/sveltekit.md), [`despliegue.md`](../plataformas/despliegue.md) y [`scripts/verificar.py`](../scripts/verificar.py)

## Contexto

`sveltekit.md` decía dónde va el aviso de privacidad de la landing, y `verificar.py` comprobaba su lugar y sus idiomas solo si la landing lo tenía: una landing sin aviso cumplía sin que nada lo dijera. La landing de equipaggio, la de la marca, no tiene aviso.

## Decisión

1. **La landing debería llevar un aviso de privacidad:** es una recomendación, escrita con «debería», no un incumplimiento.
2. **`verificar.py` lista aparte, sin contarlas, las recomendaciones que el repositorio no sigue**, después de sus incumplimientos, y sale con 0 si no hay incumplimientos.
3. Si la landing tiene aviso, su lugar, sus idiomas y su ruta siguen siendo reglas.

## Consecuencias

- Las estadísticas de la landing se dicen en el aviso si lo hay.
- Que la ley pida el aviso depende de lo que la landing recaba: lo decide cada producto.

## Descartado

- **Exigirlo en toda landing:** el usuario no lo quiere obligatorio.
- **No decir nada de la landing sin aviso:** la recomendación quedaría solo en el documento, y nadie la vería al verificar.
