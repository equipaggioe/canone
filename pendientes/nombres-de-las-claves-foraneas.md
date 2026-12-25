# Cómo se llama una clave foránea que lleva un rol

Tema pendiente: **sin decidir**. Lo abrió posta el 2026-12-24. Al desarrollador no le convence cómo quedó
la regla.

## Estado (verificado 2026-12-24)

«Nombres» de [postgres.md](../plataformas/postgres.md), con el
[ADR-0330](../adr/0330-una-clave-foranea-lleva-su-rol-cuando-la-tabla-no-lo-dice.md), admite tres formas:

| Forma | Cuándo |
| :--- | :--- |
| `<tabla>_id` | Es la única hacia su tabla, y el nombre de la tabla alcanza |
| `<rol>_<tabla>_id` | Es la única hacia su tabla, y el nombre de la tabla no dice qué hace ahí esa fila |
| `<rol>_id` | Hay varias hacia la misma tabla, o apunta a la propia |

Lo que molesta de ella:

- La forma depende de las demás columnas, y no solo de lo que la clave dice. «Quién lo creó» es
  `created_by_account_id` en una tabla y `created_by_id` en otra que además guarda al cliente.
- La forma que no dice la tabla es la de las tablas con más claves, donde más falta hace.
- «Quién lo hizo» es el caso más común, y la regla lo vuelve largo: `return_requested_by_account_id`.
- Ninguna herramienta la comprueba.

De las 671 claves declaradas con `ForeignKey` en una columna de los modelos de los 12 repositorios con
servidor, contada la plantilla, 92 no siguen ninguna de las tres formas:

| Qué hacen | Cuántas | Ejemplos |
| :--- | :--- | :--- |
| Terminan en `_by` | 18 | 14 en posta, como `charge.created_by`, y 4 en concordia, como `report.resolved_by` |
| Terminan en `_id`, con el nombre de la tabla acortado o con el rol sin la tabla | 73 | `push_fid.session_id` en la plantilla, `print_job.batch_id` en posta, `punch.authorized_by_id` en presenze, `coupon.account_id` hacia `vendor_profile` en banditore |
| Otra | 1 | `report.assigned_to` en concordia |

El conteo no ve si a una `<tabla>_id` le falta el rol, porque eso no se puede comprobar con un programa.

## Qué hay que decidir

1. Si la forma depende solo de lo que dice la clave, y no de cuántas hay hacia la misma tabla.
2. Cómo se nombra a quien hizo algo:

   | Opción | A favor | En contra |
   | :--- | :--- | :--- |
   | `created_by` | Corta, se lee sola y hace par con `created_at` | No termina en `_id` ni dice la tabla |
   | `created_by_id` | Termina en `_id`, como toda clave | No dice la tabla |
   | `created_by_account_id` | Dice todo | Larga, y en un repositorio todas apuntan a la misma tabla de cuentas |

3. Si se puede acortar el nombre de la tabla, como `session_id` hacia `account_session`. La plantilla lo
   hace, y hoy no cumple.
4. Si `test_conventions.py` comprueba lo que se decida.

*(Propuesta)*: `<tabla>_id` o `<rol>_id`, a elección de quien escribe el modelo y sin contar las demás, y
`<acción>_by` para la cuenta que hizo algo. La tabla ya la dice la restricción, que PostgreSQL y el modelo
muestran, y la prueba puede exigir que toda clave termine en `_id` o en `_by`.

## Cuándo se retoma

Antes de que otro repositorio renombre sus claves. Posta deja las suyas como están hasta entonces.
