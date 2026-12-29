# Contra qué versión de Canone se comprueba un repositorio

Tema pendiente: **sin decidir**. Lo abrió percorso el 2026-12-29: su CI falló por cambios de la
plantilla, no del repositorio, y dejó dos versiones sin release.

## Estado (verificado 2026-12-29)

El job `canone` de [ci.yml](../plantilla/.github/workflows/ci.yml) baja `main` de Canone, sin `ref`,
y corre `verificar.py`. `release.yml` corre `ci.yml` entero antes de armar el paquete. Un cambio de la
plantilla hace fallar, desde ese momento, el CI y los releases de cada repositorio que la usa, aunque
ese repositorio no haya cambiado.

- percorso: 60 incumplimientos, todos por la plantilla de las cuentas, que cambió entre el 2026-12-21 y
  el 2026-12-27. El paquete de `v0.1.10` se armó a mano en la distro `Testing`, y `v0.1.11` no tiene
  release. Seguir la plantilla pidió una migración y un cambio en el worker: no alcanza con
  `copiar.py`.
- De los 9 repositorios con el job, 5 tienen incumplimientos en su copia local, medidos sin
  `--variables`: raccolta 68, presenze 7, equipaggio 6, posta 6 y servizio 4. No se revisó cuáles
  vienen de un cambio de Canone.
- Un release urgente, como el arreglo de una falla, espera a que el repositorio siga la plantilla.

## Qué hay que decidir

1. Contra qué versión de Canone comprueba el CI:

   | Opción | A favor | En contra |
   | :--- | :--- | :--- |
   | `main`, como hoy | Nadie se queda atrás sin enterarse | Un cambio en Canone detiene los releases de todos |
   | Un commit de Canone fijado en cada repositorio | El CI cambia solo cuando cambia el repositorio, y adoptar la plantilla es un cambio propio, con sus pruebas | Hay que subirlo, y sin un aviso se queda atrás |
   | `main` en `ci.yml`, sin que `release.yml` dependa de ese job | Es el cambio más chico | Un release sale sin comprobarse, también lo que sí es del repositorio |

2. Si se fija un commit, quién avisa que quedó atrás. La corrida semanal de `ci.yml` puede comparar
   contra `main` y decir cuántos incumplimientos nuevos hay.
3. Quién sube el commit, y si Consola lo hace junto con `copiar.py`.

## Propuesta, sin confirmar

Fijar el commit, con el `ref` del `actions/checkout` del job, y que la corrida semanal compare contra
`main`. Es lo mismo que [stack.md](../stack.md) hace con las versiones: se suben a propósito. Cambia
«CI» de [repositorio.md](../repositorio.md#ci) y la plantilla de `ci.yml`.
