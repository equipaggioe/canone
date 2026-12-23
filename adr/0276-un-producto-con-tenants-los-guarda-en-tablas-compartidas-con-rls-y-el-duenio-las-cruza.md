# ADR-0276 · Un producto con tenants los guarda en tablas compartidas con RLS, y el dueño las cruza

- **Estado:** Aceptada en parte. El desarrollador pidió el enfoque que recomienda la literatura. El
  2026-12-23 confirmó, en el pendiente `cuentas-de-un-producto-con-tenants.md`, mantener RLS en
  toda tabla con `tenant_id`, con las compartidas nombradas en una prueba, y que la plantilla fije
  el tenant de cada transacción y traiga las pruebas (puntos 1, 2 y 5). El punto 4 lo amplía el
  [ADR-0320](0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md):
  el alcance de plataforma sirve también para buscar una cuenta antes de saber su tenant, y una
  cuenta sin tenant ve solo las filas sin tenant. Los puntos 3 y 6 siguen en propuesta
- **Fecha:** 2026-12-08
- **Alcance:** «Aislamiento por tenant» de `postgres.md`, y los repositorios con tenants: navetta,
  presenze, servizio y posta

## Contexto

Canone no decía cómo se separan los tenants, y cada repositorio eligió el suyo:

| Repositorio | Cómo separa |
| :--- | :--- |
| navetta y presenze | Una columna `tenant_id` que cada servicio filtra con `WHERE`. Olvidar el filtro expone filas ajenas sin que nada lo detecte, como admite el ADR-0004 de navetta |
| servizio y posta | La misma columna y RLS con `FORCE`. Como `FORCE` ata también al dueño, las migraciones, los seeders, la purga y el barrido tenían que fijar el alcance de plataforma, y el código canónico, que no lo fija, fallaba; posta terminó con funciones de política que dejan pasar al dueño (su revisión `0011`) |

El *Multi-Tenant Application Security Cheat Sheet* de OWASP compara la base por tenant, el esquema
por tenant y las tablas compartidas. Para estas pide una política sobre cada tabla del tenant, un
rol de peticiones que no salte la RLS, el tenant fijado por transacción, el fallo cerrado sin
tenant y pruebas negativas; y dice que un filtro en el código es defensa adicional, no el límite.
Reserva la conexión privilegiada para las migraciones y los trabajos administrativos
autorizados. La guía de Azure para PostgreSQL recomienda las tablas compartidas para muchos
tenants pequeños, y no dejar que el rol de la app sea dueño de las tablas que consulta.

## Decisión

1. Los tenants comparten tablas, con `tenant_id`. Una base o un esquema por tenant va con un ADR
   del repositorio.
2. Cada tabla con datos de un tenant lleva RLS y una política sobre `current_setting('app.tenant_id')`
   sin `missing_ok`, que el servidor fija con `set_config(…, true)` en cada transacción.
3. Las tablas llevan `ENABLE ROW LEVEL SECURITY` sin `FORCE`. El dueño, que migra, siembra y
   purga, es la conexión privilegiada y cruza los tenants; el rol de la app nunca es dueño,
   superusuario ni `BYPASSRLS`, y el servidor no arranca si lo es.
4. El rol de la app cruza los tenants solo con `app.scope = 'platform'`, para el administrador de
   la plataforma y para una tarea que corre con ese rol, como `sweep`.
5. Las pruebas corren con el rol de la app: la cobertura de RLS sale del esquema, el rol se
   comprueba, y un tenant no lee ni escribe las filas de otro.
6. Una clave de Valkey con datos de un tenant lleva su `tenant_id`.

## Consecuencias

- navetta y presenze suman RLS a cada tabla con `tenant_id`, el `set_config` por transacción y las
  pruebas; sus filtros en el código se quedan como defensa adicional.
- servizio y posta quitan `FORCE` con una revisión nueva, y dejan de fijar el alcance de plataforma
  en las migraciones; posta quita además la excepción del dueño de su revisión `0011`.
- Un repositorio sin tenants no cambia.

## Descartado

- **Solo el filtro en el código.** OWASP no lo da por límite, y un olvido no falla.
- **Una base o un esquema por tenant por defecto.** Una migración y un respaldo por tenant, sin un
  tenant que lo exija.
- **`FORCE` y `BYPASSRLS` en el dueño.** Da lo mismo que no forzar, y suma un atributo que
  `install.py` tendría que dar y vigilar.
- **`FORCE` y una excepción para el dueño en la política.** Lo hace posta con su revisión `0011`:
  reimplementa en cada repositorio lo que PostgreSQL ya hace sin `FORCE`.
