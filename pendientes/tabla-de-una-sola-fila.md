# Una tabla de una sola fila

Tema pendiente: **visto en percorso, sin decidir**.

## Estado (verificado 2026-12-09)

percorso guarda los máximos que fija su superadministrador (personas por cuenta, búsquedas activas por
cuenta) en `configuration`, una tabla que tiene una sola fila. [postgres.md](../plataformas/postgres.md#clave-primaria)
no tiene una regla para eso, y ninguna de sus claves encaja del todo:

- La primera forma, un `boolean` como clave con `CHECK (id)`, la rechaza `test_primary_key_is_allowed`
  de `tests/test_conventions.py`.
- La que quedó es un `integer` identity `GENERATED ALWAYS`, la de «una lista propia del equipo», con
  `CHECK (id = 1)`. Por la identity, el seeder no puede usar `INSERT ... ON CONFLICT DO NOTHING`: un
  segundo `INSERT` tomaría el 2 y fallaría por el `CHECK`, así que primero busca la fila.

Otros productos van a tener el mismo caso: un ajuste global que cambia el administrador desde su panel
y no entre despliegues, así que no va en `Settings`
([fastapi.md](../plataformas/fastapi.md#configuración)).

## Qué hay que decidir

1. Si una configuración global del producto va en una tabla de una sola fila, en una tabla de clave y
   valor, o en otra forma.
2. Su clave primaria, y si `test_conventions.py` la acepta.
3. Cómo la escribe el seeder sin duplicarla.
