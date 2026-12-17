# ADR-0299 · Lo comprobado del software de terceros se registra en `comprobaciones/` de Canone, con sus versiones y su prueba

- **Estado:** Aceptada. El usuario confirmó el registro y aprobó la propuesta completa (2026-12-16). El punto 7 lo reemplaza el [ADR-0301](0301-las-comprobaciones-de-los-adr-se-pasan-todas-al-registro.md)
- **Fecha:** 2026-12-16
- **Alcance:** [`comprobaciones/`](../comprobaciones/README.md), [`principios.md`](../principios.md), [`documentacion.md`](../documentacion.md), «Qué entra en una página» y «Evidencia» de [`plataformas/README.md`](../plataformas/README.md), [`scripts/verificar.py`](../scripts/verificar.py), [`comprobaciones.yml`](../.github/workflows/comprobaciones.yml) y `~/.claude/CLAUDE.md`

## Contexto

El [ADR-0146](0146-lo-comprobado-se-registra-con-su-resultado-y-no-se-vuelve-a-probar.md) registraba lo comprobado en el «Contexto» de cada ADR:

- Solo entraba lo que llevó a una decisión. Una prueba que salió como se esperaba, o una trampa que no cambia lo que Canone escribe, no tenía dónde ir.
- Quedaba repartido entre los ADR de Canone y los de cada repositorio, y encontrarlo pedía leer ADR, que no rigen.
- Las versiones iban en prosa, y nada avisaba que una comprobación quedaba vieja al subir una versión.

Las trampas de los paquetes estaban además en `~/.claude/CLAUDE.md`, sin versiones. Al volver a comprobarlas, varias habían cambiado: [comprobaciones/flutter.md](../comprobaciones/flutter.md) y [comprobaciones/sveltekit.md](../comprobaciones/sveltekit.md).

## Decisión

Reemplaza el ADR-0146.

1. **Lo comprobado del software de terceros se registra en `comprobaciones/` de Canone**, salga como salga, desde Canone o desde una aplicación. Entra lo que se reproduce en un proyecto vacío con solo ese software. Lo que depende de una aplicación va en su documento 30.
2. **Un archivo por página de `plataformas/`, con una tabla:** qué se comprobó, resultado, versiones, sistema, fecha y prueba.
3. **Lo que el CI puede reproducir lleva una prueba** en `comprobaciones/<plataforma>/`, con las versiones de `stack.md`, que afirma lo que se observó. La corre `comprobaciones.yml`, en cada sistema del que depende el resultado.
4. **`verificar.py --canone` comprueba las versiones de esos proyectos**, y lista aparte, sin contarla, cada fila con una versión distinta de la de `stack.md`.
5. **Antes de probar algo, se busca en `comprobaciones/`** y en las pruebas de CI de Canone ([principios.md](../principios.md#antes-de-comprobar)).
6. **Una trampa que cambia lo que se escribe lleva una convención propia** en su página, que enlaza su fila.
7. **Lo que ya está en el «Contexto» de un ADR se pasa al registro cuando se necesita**, no de una vez.
8. **`~/.claude/CLAUDE.md` deja de guardar trampas.** Reemplaza el punto 2 del [ADR-0040](0040-el-claude-md-global-guarda-solo-lo-que-es-para-claude.md) en lo que toca a las trampas verificadas.

## Consecuencias

- Una comprobación se encuentra en un solo archivo por plataforma, sin leer ADR.
- Al subir una versión en `stack.md`, las pruebas automáticas la repiten y `verificar.py` nombra las filas a mano que hay que repetir.
- El job de Windows de `comprobaciones.yml` alarga el CI. Hoy lo pide solo UnoCSS.
- Mientras no se pasen, las comprobaciones anteriores siguen en el «Contexto» de los ADR, y se buscan también ahí.

## Descartado

- **Seguir en el «Contexto» de los ADR:** deja fuera las pruebas que no llevan a una decisión, y obliga a leer ADR para encontrarlas.
- **Un catálogo de trampas aparte del registro de pruebas:** una trampa es una comprobación más; separarlas pide dos lugares para lo mismo.
- **Las pruebas en `plantilla/`:** `plantilla/` es lo que se copia a los repositorios.
- **Que una fila con otra versión haga fallar `verificar.py`:** una prueba a mano no se repite en el CI, y el fallo frenaría trabajo que no tiene que ver.
- **Pasar todas las comprobaciones de los ADR de una vez:** se pasa la que se necesita.
