# FastAPI

Un servidor en FastAPI. Se suma a [python.md](python.md).

## Proyecto

```text
server/
  .gitignore
  pyproject.toml
  uv.lock
  openapi.json
  sample.json
  alembic.ini
  alembic/
    env.py
    README
    script.py.mako
    versions/
      <revisión>_event_log.py
      <revisión>_accounts.py
      <revisión>_<cambio>.py
  src/app/
    __init__.py
    main.py
    clients.py
    methods.py
    push.py
    openapi.py
    config.py
    database.py
    store.py
    dependencies.py
    errors.py
    ijson.py
    tracing.py
    enums.py
    tasks.py
    pages.py
    colors.py
    translations.py
    blocklist.txt
    seeders/
      __init__.py
      <datos>.py
    mock_data/
      __init__.py
      <datos>.py
    models/
      __init__.py
      base.py
      ruff.toml
      account/
        __init__.py
        account.py
        account_session.py
        passkey.py
        password.py
        phone.py
        push_fid.py
        push_subscription.py
        recovery.py
        recovery_address.py
        recovery_code.py
        throttled.py
      event/
        __init__.py
        event_log.py
      <dominio>/
        __init__.py
        <modelo>.py
    schemas/
      __init__.py
      base.py
      page.py
      account.py
      accounts.py
      auth.py
      authorization.py
      fcm.py
      health.py
      web_push.py
      websocket.py
      <recurso>.py
    routers/
      __init__.py
      account.py
      accounts.py
      auth.py
      authorization.py
      fcm.py
      health.py
      passkey.py
      password.py
      problems.py
      recovery.py
      sms.py
      stats.py
      web_push.py
      websocket.py
      <recurso>.py
    services/
      __init__.py
      account.py
      accounts.py
      attestation.py
      authenticators.py
      authorization.py
      channel.py
      cleanup.py
      clients.py
      codes.py
      events.py
      fcm.py
      files.py
      health.py
      limits.py
      messages.py
      notices.py
      passkeys.py
      passwords.py
      push.py
      recovery.py
      registration.py
      sessions.py
      sms.py
      transport.py
      web_push.py
      websocket.py
      <recurso>.py
    locale/
      <idioma>/
        LC_MESSAGES/
          messages.po
  tests/
    __init__.py
    conftest.py
    authenticator.py
    test_account.py
    test_accounts.py
    test_authorization.py
    test_conventions.py
    test_events.py
    test_files.py
    test_health.py
    test_messages.py
    test_methods.py
    test_passkeys.py
    test_passwords.py
    test_push.py
    test_recovery.py
    test_registration.py
    test_sessions.py
    test_sms.py
    test_tasks.py
    test_transport.py
    test_websocket.py
    test_<recurso>.py
```

Plantilla: [plantilla/server/](../plantilla/server/) y el job `server` de [plantilla/.github/workflows/ci.yml](../plantilla/.github/workflows/ci.yml). Se copian sin editar `alembic.ini`, `alembic/README`, `alembic/env.py`, `alembic/script.py.mako`, cada `__init__.py`, `database.py`, `openapi.py`, `store.py`, `tracing.py`, `models/base.py`, `models/ruff.toml`, `routers/problems.py`, `schemas/base.py`, `schemas/page.py`, `services/files.py`, `tests/test_conventions.py`, `tests/test_events.py`, `tests/test_files.py` y `tests/test_tasks.py`. Un servidor con cuentas, que es el que tiene `models/account/`, copia sin editar también los archivos que nombra la plantilla de cada sección de [autenticacion.md](autenticacion.md), salvo `clients.py`, `dependencies.py`, `methods.py`, `push.py`, `services/cleanup.py`, `services/transport.py`, `tests/test_transport.py` y la migración. Los demás se copian y se completan.

## Estilo

- Cada columna y cada relación de un modelo se declaran en una sola línea, y el código de `models/` no tiene el límite de 99 caracteres de [python.md](python.md#estilo): el modelo se lee de arriba abajo, una declaración por renglón.

## Paquetes

- Cada modelo va en su propio archivo, dentro de la carpeta de su dominio.
- Un recurso lleva el mismo nombre de archivo en `routers/`, `services/` y `schemas/`.

## Configuración

- La configuración es una instancia de `Settings`, que hereda de `BaseSettings` de pydantic-settings.
- `Settings` lleva solo lo que cambia entre despliegues. Lo que no cambia es una constante del módulo que lo usa: se versiona y se prueba con el código.
- Todo campo de `Settings` es obligatorio y sin valor por defecto.
- `Settings(_secrets_dir=os.environ["CREDENTIALS_DIRECTORY"])` lee solo los archivos de esa carpeta, sin variables de entorno: cada valor sale de un solo lugar. Cada archivo se llama como su campo con el prefijo `app_`, el que pone systemd al cargar la carpeta ([despliegue.md](despliegue.md#configuración)), y `env_prefix="app_"` lo quita. Una carpeta que no existe solo da un aviso, y cada campo falla igual por faltar. [pydantic-settings 2.16.3](https://raw.githubusercontent.com/pydantic/pydantic-settings/v2.16.3/pydantic_settings/sources/providers/secrets.py)
- En desarrollo, `uv run --env-file .env` apunta `CREDENTIALS_DIRECTORY` a `credentials/`, que git ignora.
- `server/sample.json` lleva un valor inventado de cada campo de `Settings`, salvo `database_url`, `domain` y `valkey_url`, que pone el programa: con él corre el [servidor de ejemplo](pruebas.md#servidor-de-ejemplo). Git lo versiona: ninguno de sus valores es de un despliegue. Sus `review_codes` nombran los teléfonos de las cuentas de `mock_data/` con las que se entra.

## Base de datos

Estándares: [*Session Basics*](../fuentes/sqlalchemy/session_basics.rst) y la [extensión asyncio](../fuentes/sqlalchemy/asyncio.rst) de SQLAlchemy.

- La sesión es una `AsyncSession` con asyncpg.
- Una relación bidireccional declara `back_populates` en los dos lados.
- Un enum hereda de `StrEnum`. La `Base` guarda solo esos como `text` con `CHECK`; un `str, Enum` se vuelve un enum nativo de Postgres que guarda el nombre y no el valor.
- Un array de un `StrEnum` lleva `create_constraint=False` en su `Enum`, y la tabla declara su `CHECK` con `<@`: SQLAlchemy no genera ese `CHECK`, y con `create_constraint=True` falla al compilar. [SQLAlchemy 2.1.9](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_1_9/lib/sqlalchemy/dialects/postgresql/base.py)
- Una columna `created_at` es `CreatedAt`, y una `updated_at` es `UpdatedAt`, de la `Base`. Las dos toman `now()`; `updated_at` lo toma en cada `UPDATE` que emite SQLAlchemy.
- Una columna espacial se declara con `geo_point()` o `geo_line()`, que crean un `Geography` por columna y piden `spatial_index`: lleva el índice GiST si alguna consulta la busca por su geometría. GeoAlchemy2 copia el `nullable` entre la columna y su tipo, y un `Geography` compartido en un `Annotated` mezcla el de todas las columnas que lo usan. [GeoAlchemy2 0.21.0](https://raw.githubusercontent.com/geoalchemy/geoalchemy2/0.21.0/geoalchemy2/admin/__init__.py)
- `GeoPoint` y `GeoLine` son alias de `WKBElement`, solo para `Mapped[...]`.
- Un dato del producto sobre una fila de un modelo que se copia sin editar va en un modelo del producto cuya clave primaria es la de esa fila, con clave foránea y `ON DELETE CASCADE`.
- El engine lleva `pool_pre_ping=True`: una conexión del pool que PostgreSQL cerró al reiniciarse hace fallar la petición que la toma. [SQLAlchemy 2.1.9](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_1_9/doc/build/core/pooling.rst)
- Una relación de uno a muchos deja el borrado al `ON DELETE` de la clave foránea del hijo. Si es `CASCADE`, lleva las cascadas `save-update`, `merge`, `delete` y `delete-orphan`, con `passive_deletes=True`; si es `RESTRICT`, lleva `passive_deletes="all"`. Sin eso, el ORM carga los hijos para ponerles `NULL`: un `CASCADE` falla por el `NOT NULL`, y un `RESTRICT` cambia en silencio una fila que no le pertenece al padre ([Session Basics, *Deleting*](../fuentes/sqlalchemy/session_basics.rst)).
- Toda relación lleva `lazy="raise"`: lo que se lee de ella se carga antes con una opción de carga, como `selectinload` ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- El engine y `SessionFactory`, su `async_sessionmaker`, se crean una sola vez, en `database.py` ([Session Basics, *Using a sessionmaker*](../fuentes/sqlalchemy/session_basics.rst)).
- La sesión la abre quien empieza la operación, como la dependencia de una petición o una tarea, y la recibe como argumento cada función que lee o cambia datos. La excepción es el evento que se escribe en su propia transacción, de [Registro de eventos](#registro-de-eventos) ([Session Basics, *Session Frequently Asked Questions*](../fuentes/sqlalchemy/session_basics.rst)).
- Una petición usa una sola sesión y una sola transacción, abiertas con `SessionFactory.begin()`, además de las de sus eventos que se escriben aparte: hacen commit si la ruta termina, rollback si lanza, y se cierran al terminar ([Session Basics, *Framing out a begin / commit / rollback block*](../fuentes/sqlalchemy/session_basics.rst) y [*Session Frequently Asked Questions*](../fuentes/sqlalchemy/session_basics.rst)).
- Una `AsyncSession` se usa en una sola tarea a la vez: cada tarea concurrente abre la suya ([asyncio, *Using AsyncSession with Concurrent Tasks*](../fuentes/sqlalchemy/asyncio.rst)).
- No se usa `async_scoped_session` ([asyncio, *Using asyncio scoped session*](../fuentes/sqlalchemy/asyncio.rst)).
- `SessionFactory` lleva `expire_on_commit=False`, y un atributo se vuelve a leer con `refresh()`, no con `expire()` ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- Un objeto nuevo recibe sus colecciones vacías al crearse ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- Una relación nombra cada cascada que usa, nunca `all` ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- Una columna diferida se lee después de cargarla con su opción de carga ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- Una colección que no se lee entera es `write_only`, nunca `dynamic` ([asyncio, *Preventing Implicit IO when Using AsyncSession*](../fuentes/sqlalchemy/asyncio.rst)).
- Un hijo que pertenece a su padre, en una colección cargada, se borra quitándolo de ella, con la cascada `delete-orphan`, y no con `session.delete()` ([Session Basics, *Deleting*](../fuentes/sqlalchemy/session_basics.rst)).
- Un `AsyncEngine` no se comparte entre bucles de eventos: el que pasa a otro bucle se cierra antes con `dispose()` ([asyncio, *Using multiple asyncio event loops*](../fuentes/sqlalchemy/asyncio.rst)).

## Migraciones

Estándar: la [autogeneración](../fuentes/alembic/autogenerate.rst) de Alembic.

- `alembic/` sale de la plantilla `async` de Alembic: las migraciones corren con asyncpg, como la app.
- Las migraciones corren con `python -m app.tasks migrate`, que aplica las de Alembic y después los seeders, en una sola transacción: un seeder que falla deshace las migraciones, y `deploy.py` vuelve a la versión anterior.
- Todo cambio de un modelo lleva su migración.
- Los permisos de una tabla los da la migración que la crea: quedan versionados y el CI los prueba.
- En un servidor que guarda geografía, `env.py` le pasa a Alembic los `alembic_helpers` de GeoAlchemy2. Sin ellos, la autogeneración crea el índice espacial dos veces y propone borrar `spatial_ref_sys`. [GeoAlchemy2 0.21.0](https://raw.githubusercontent.com/geoalchemy/geoalchemy2/0.21.0/doc/alembic.rst)
- `env.py` compara los `server_default`, con `compare_server_default=True` ([Autogenerate, *What does Autogenerate Detect*](../fuentes/alembic/autogenerate.rst)).
- `env.py` le pasa a Alembic como `target_metadata` la `MetaData` de la `Base`, con todos los modelos importados ([Autogenerate, *Auto Generating Migrations*](../fuentes/alembic/autogenerate.rst)).
- Cada migración autogenerada se revisa y se corrige a mano antes de commitearla ([Autogenerate, *Auto Generating Migrations*](../fuentes/alembic/autogenerate.rst)).
- La `MetaData` de la `Base` lleva una `naming_convention`, y toda restricción tiene nombre ([Autogenerate, *What does Autogenerate Detect*](../fuentes/alembic/autogenerate.rst)).
- Un cambio de nombre de una tabla o de una columna se escribe a mano como un cambio de nombre: la autogeneración lo propone como borrar y crear ([Autogenerate, *What does Autogenerate Detect*](../fuentes/alembic/autogenerate.rst)).
- Un cambio en los valores de un `StrEnum` se escribe a mano en la migración, en su `CHECK`: la autogeneración no lo ve ([Autogenerate, *What does Autogenerate Detect*](../fuentes/alembic/autogenerate.rst)).

## Seeders

- `seeders/` lleva los datos que tiene que haber en todo entorno, producción incluida: catálogos, roles, listas. `mock_data/` lleva los datos de ejemplo, solo para una máquina en desarrollo.
- Cada módulo trae funciones `async def seed_<nombre>(session: AsyncSession) -> None`. Corren en el orden de los nombres del módulo y de la función.
- Un seeder es idempotente: escribe lo que falta y nunca duplica una fila, porque corre en cada despliegue, después de las migraciones.
- Un seeder que escribe los valores iniciales de algo que después se cambia desde la app los escribe solo con la tabla vacía: un despliegue no deshace lo que alguien cambió.
- Los datos no van en una migración: juntar el historial en una inicial los borraría.
- `mock_data/` corre con `python -m app.tasks mock`, que `database.py seed --mock` lanza solo en una máquina en desarrollo ([despliegue.md](despliegue.md#postgresql)).
- Los datos de ejemplo cruzan los tenants con el rol del servidor: `mock` de `database.py` fija `app.scope = 'platform'` en su transacción, y un módulo de `mock_data/` no lo fija ([postgres.md](postgres.md#aislamiento-por-tenant)).

## Valkey

- El servidor habla con Valkey con el cliente asíncrono de valkey-py, uno para toda la app, en `store.py`. Su URL es `valkey_url`: en el servidor, el socket de su instancia, que escribe `install.py` ([despliegue.md](despliegue.md#valkey)).

## Esquemas

Contrato: [transversal.md](transversal.md#openapi-y-clientes).

- `alias_generator=to_camel` y `serialize_by_alias=True` en el esquema base.
- `validate_by_name=True` en el esquema base: el código y las filas usan los nombres de Python, en snake_case. Sin él, `from_attributes` busca en una fila el alias, `createdAt`, y no encuentra `created_at`.
- `extra="forbid"` en el esquema base: el OpenAPI declara `additionalProperties: false` en cada esquema, también en los de respuesta, y con eso el cliente generado falla ante un campo que no conoce. Los esquemas del problem+json, `Problem`, `ValidationProblem` y `FieldError`, llevan `extra="ignore"`: el cliente ignora un miembro que no conoce ([transversal.md](transversal.md#errores)).
- `json_schema_serialization_defaults_required=True` en el esquema base, y `False` en `Problem` y `FieldError`: el OpenAPI de una respuesta declara requerido un campo con valor por defecto, y el de un problem+json, no.
- `validate_by_name=False` en los esquemas de entrada: el cliente escribe solo en camelCase, y un campo en snake_case responde 422 en vez de aceptarse con dos nombres.
- Los parámetros de query se declaran en un esquema de entrada. Un parámetro desconocido responde 422 en vez de ignorarse.

## Inyección de dependencias

- Las dependencias y los parámetros de una ruta se declaran con `Annotated`.
- La dependencia de la `AsyncSession` lleva `scope="function"`. El commit corre antes de enviar la respuesta: si falla, el cliente recibe el error y no un 200.

## Routers

- Los routers se incluyen en un `APIRouter(prefix="/api")` de `main.py`.
- Un `DELETE` borra la fila de verdad. Una columna `deleted_at` se escribe con un `PATCH`, como cualquier otro campo, y nunca reemplaza al borrado: un `DELETE` que solo marca la fila obliga a filtrar cada consulta y cada índice único.

## Tareas

- El trabajo que sigue a la respuesta va en `BackgroundTasks`.
- Una tarea periódica es una función en `services/`.
- La tarea trabaja sobre lo que encuentra en la base, no sobre lo que pasó desde la vuelta anterior: una vuelta perdida la recupera la siguiente.
- La dispara un timer de systemd con `python -m app.tasks <tarea>`: systemd no arranca una vuelta si la anterior sigue corriendo.
- La purga y el barrido corren cada día, en sus unidades de [despliegue.md](despliegue.md#procesos). Cualquier otra tarea declara su calendario en `TIMERS` de `tasks.py`, como `{"alert": "minutely"}`, el `OnCalendar=` de su timer: el calendario queda en el código, junto a la tarea, y la versión que lo trae lo aplica al desplegarse ([despliegue.md](despliegue.md#versiones)).
- Una tarea que maneja un navegador declara su calendario en `BROWSER_TIMERS` de `tasks.py`, con la forma de `TIMERS`, y no en `TIMERS`: corre en la unidad de [despliegue.md](despliegue.md#procesos) que deja correr a Chromium.
- Esa tarea maneja con Playwright el Chromium de Debian, `executable_path="/usr/bin/chromium-headless-shell"`, que instala `packages.py --browser`: se actualiza con la máquina, y el que baja Playwright solo cambia con su versión.
- Una tarea que corre a mano quien opera el servidor, con un argumento, va en `COMMANDS` de `tasks.py`, como `{"reset-passkeys": reset_passkeys}`: `python -m app.tasks <tarea> <argumento>`, sin timer ni unidad. Lo que escribe para quien la corre va a la salida estándar, y no al log.
- Lo que corre más seguido que cada minuto es un *worker*: declara en `WORKERS` de `tasks.py` los segundos entre sus vueltas, como `{"mailer": 1}`, y `python -m app.tasks <tarea>` lo corre sin fin, en su unidad de [despliegue.md](despliegue.md#procesos). Su vuelta es una función en `services/`, como una tarea periódica. Un timer arrancaría un proceso de Python en cada vuelta.
- Una vuelta de un worker que falla va al log, y el worker sigue con la siguiente.
- Un worker que recibe `SIGTERM` termina la vuelta que corre y sale, sin empezar otra.
- Un worker corre en una sola copia, la de su unidad, y no lleva candado.
- Un worker que toma filas de una cola las toma con `FOR UPDATE SKIP LOCKED`.

## Archivos

Estándares: de OWASP, el [*File Upload Cheat Sheet*](../fuentes/owasp/File_Upload.md) y el [*HTTP Security Response Headers Cheat Sheet*](../fuentes/owasp/HTTP_Headers.md).

Contrato: [transversal.md](transversal.md#archivos).

- El servidor recibe un archivo como `UploadFile`.
- Cada archivo es una fila de una tabla hija de su recurso, `<recurso>_file`.
- La fila de un archivo guarda su tipo, su tamaño y su nombre original.
- Un barrido borra los archivos, y las carpetas de tamaños, con más de una hora en disco y sin fila en ninguna tabla `_file`. El margen deja terminar la subida que todavía no confirmó su fila.
- Antes de volver a codificar una imagen se aplica su orientación EXIF: sin eso queda girada.
- Una imagen que se muestra en más de un tamaño, como una tarjeta en una lista y la misma imagen en grande, se guarda una vez por tamaño, en WebP, en la carpeta del ID de su fila: `<id>/<tamaño>.webp`, con el lado mayor de una constante del recurso y sin el original. Una pantalla con muchas tarjetas baja la pequeña de cada una, no la original. `files.sizes` las codifica de una sola decodificación, y `files.store_sizes` las escribe.
- Una subida que pasa el tamaño máximo de su recurso responde 413: `files.read` la lee hasta ese tamaño.
- El nombre original tiene a lo sumo 255 caracteres y nunca forma una ruta en disco ([File Upload, *Filename Safety*](../fuentes/owasp/File_Upload.md)).
- Un usuario descarga a lo sumo 300 archivos por minuto: una pantalla llena de imágenes pide unas 50 ([File Upload, *Upload and Download Limits*](../fuentes/owasp/File_Upload.md)).
- Toda imagen se vuelve a codificar con Pillow antes de guardarse, sin sus metadatos ([File Upload, *File Content Validation*](../fuentes/owasp/File_Upload.md)).
- Cada recurso acepta solo los tipos de archivo que necesita, de una lista, y ninguno acepta ZIP ([File Upload, *List Allowed Extensions*](../fuentes/owasp/File_Upload.md) y [*File Content Validation*](../fuentes/owasp/File_Upload.md)).
- El servidor comprueba el tipo de un archivo por su contenido: el `Content-Type` y la extensión que manda el cliente no lo deciden ([File Upload, *Content-Type Validation*](../fuentes/owasp/File_Upload.md) y [*File Signature Validation*](../fuentes/owasp/File_Upload.md)).
- Pillow decodifica una imagen solo en los formatos de la lista del recurso y con su límite de píxeles, `Image.MAX_IMAGE_PIXELS` ([File Upload, *File Content Validation*](../fuentes/owasp/File_Upload.md) y [*Upload and Download Limits*](../fuentes/owasp/File_Upload.md)).
- Cada recurso fija en una constante el tamaño máximo de un archivo ([File Upload, *Upload and Download Limits*](../fuentes/owasp/File_Upload.md)).
- La tabla `<recurso>_file` tiene clave `uuid`, y el archivo en disco se llama con el `uuid` de su fila ([File Upload, *Filename Safety*](../fuentes/owasp/File_Upload.md)).
- Subir un archivo exige una sesión y el permiso de su recurso, y bajarlo, el permiso de su recurso ([File Upload, *User Permissions*](../fuentes/owasp/File_Upload.md)).
- Un archivo se responde con `Content-Disposition: attachment`, y con `application/octet-stream` si su tipo es desconocido o binario ([HTTP Security Response Headers Cheat Sheet, *Secure File Download Headers*](../fuentes/owasp/HTTP_Headers.md)).

## Contacto

Opcional: lo lleva el servidor con cuentas que lo adopta, el que tiene `routers/contact.py` ([ADR-0319](../adr/0319-la-plantilla-trae-la-api-del-contacto-y-cada-producto-hace-su-formulario-y-su-pantalla.md)).

- La plantilla trae la API; cada producto hace el formulario de su landing y la pantalla de su panel contra ella.
- `POST /api/contact-requests` recibe el formulario sin sesión: `name` (1 a 200), `email`, `message` (1 a 5000), `privacyAccepted`, que tiene que ser `true`, y `website`, el campo que el formulario oculta. Responde 204 y abre una solicitud, con el idioma de `Accept-Language`.
- Un `website` con algo responde el mismo 204 y no guarda nada: un bot no sabe que lo detectaron. No hay captcha ni recursos de terceros.
- Cada dirección IP manda a lo sumo 5 solicitudes por hora, con el límite de [Límite de tasa](#límite-de-tasa).
- El superadministrador ve las solicitudes en `GET /api/contact-requests`, paginadas, primero la del mensaje más nuevo, cada una con `waiting` en `true` si la persona escribió la última; y una con sus mensajes en `GET /api/contact-requests/{id}`, del más viejo al más nuevo.
- Contesta con `POST /api/contact-requests/{id}/replies`, que responde 201 con el mensaje. La respuesta sale por correo dentro de la petición, con `services/sending.py`, desde la dirección de las respuestas como `replyTo`; si la persona escribió por correo, en el hilo de su último mensaje, con su `Message-ID` como `inReplyTo`. Sin una dirección de las respuestas, 409.
- El id de una respuesta es el de su correo en Equipaggio, que lo escribe en su `Message-ID`, `<id>@<dominio>`.
- El producto recibe correo en las direcciones que el superadministrador agrega con `PUT /api/contact-addresses/{dirección}`, que la registra en Equipaggio sin vencimiento, y quita con `DELETE`, que la suelta. Una dirección que Equipaggio no da (409 o 422) responde lo mismo. Una sola lleva `reply` en `true`: marcar otra desmarca la anterior. `GET /api/contact-addresses` las lista.
- `received` de `services/received_mail.py` le pasa a `contact.received` el correo que llega a una de esas direcciones: si su `In-Reply-To` o sus `References` traen el id de una respuesta, se suma a esa solicitud; si no, abre una con el nombre y la dirección del `From`. Guarda el texto plano, o el HTML si no lo tiene, hasta 20000 caracteres.
- Cada superadministrador elige en `PUT /api/contact-notice` cómo se entera de los mensajes nuevos: `email`, el de por defecto, `sms`, si su cuenta tiene teléfono, o `none`. Un canal sin su dirección en la cuenta responde 422.
- La tarea `contact`, cada hora, le manda a cada superadministrador un aviso con cuántos mensajes llegaron desde el anterior y el enlace al panel, sin el nombre ni el mensaje de nadie: a lo sumo uno por hora, y el SMS no gasta el límite de los códigos con cada mensaje. Un aviso que no sale espera a la hora siguiente.
- La misma tarea borra cada solicitud, con sus mensajes, 365 días después de su último mensaje, como `event_log`.
- Los textos del correo y del aviso están en el catálogo de cada idioma, con el comentario `#. fastapi.md, «Contacto»`: solo un servidor con el contacto los traduce.

Plantilla: de [plantilla/server/](../plantilla/server/), se copian sin editar `models/contact/`, `routers/contact.py`, `schemas/contact.py`, `services/contact.py` y `tests/test_contact.py`. El servidor que lo adopta completa `main.py`, con `contact.router`; `tasks.py`, con la tarea `contact` en `TASKS` y `"contact": "hourly"` en `TIMERS`; `received_mail.py`, que le pasa el correo a `contact.received`; `email` de `transport.py`, con `reply_to` e `in_reply_to`; su catálogo, con los textos del contacto; y su migración, como la de la plantilla, `8701682cc865_contact.py`.

## Correo y SMS

Estándares: el [*Webhook Security Cheat Sheet*](../fuentes/owasp/Webhook_Security.md) de OWASP y [RFC 9110](../fuentes/rfc/rfc9110.txt).

- El correo sale por la API de correo de Equipaggio, `PUT /email/{id}`, y el SMS, por su pasarela, `PUT /sms/{id}`.
- Cómo sale un correo o un SMS lo declara el repositorio en `email` y `sms` de `services/transport.py`, que reciben el id del mensaje. El de la plantilla los pone en la API de Equipaggio: su URL es la constante `API`, la misma en todo despliegue, y la clave del cliente, `equipaggio_key` de `Settings`. Un `email` o un `sms` que no entregó el mensaje lanza `httpx.HTTPError`, que es lo que `deliveries.py` convierte en 503; las pruebas canónicas lo simulan reemplazando esas dos funciones, no el cliente de HTTP de la plantilla.
- Un correo no lleva vencimiento: lo entrega el Postfix de Equipaggio, que decide cuánto lo reintenta ([despliegue.md](despliegue.md#correo)), y un código que llega tarde lo rechaza el servidor que lo valida. Un SMS lleva el suyo, `expiresAt`, y no sale después de él.
- Un correo o un SMS sale dentro de la petición, antes de responder, con `services/sending.py`: un código y un aviso de [autenticacion.md](autenticacion.md). Si Equipaggio no lo acepta o no responde, la petición responde 503 de tipo `message-not-sent`, se deshace con el cambio que el aviso contaba, y el log guarda por qué ([principios.md](../principios.md#sin-fallbacks)).
- El servidor guarda en Valkey, por un día, el estado de cada mensaje por su id: `queued` al entregarlo a Equipaggio, `review` para el teléfono de revisión, que no recibe SMS, y después lo que diga el webhook: `sent`, `delivered`, `failed`, `expired` o `bounced`. Un `sent` que llega después del final no lo cambia.
- La petición que manda un código responde 202 con el mensaje, `id`, `status` y `error`, y `Location` en `/api/messages/{id}`, que cualquiera lee con el id y responde 404 cuando el estado ya no está ([RFC 9110 §15.3.3](../fuentes/rfc/rfc9110.txt)). El cliente lo lee mientras espera el código, y dice que el SMS no llegó si termina en `failed`, `expired` o `bounced`.
- El webhook de Equipaggio llega a `POST /api/webhooks/equipaggio`, firmado con Ed25519 (`v1a`), con la llave pública `whpk_…` de `equipaggio_webhook_key` de `Settings`. Un mensaje que el servidor ya no tiene va al log con un aviso.
- Cada correo lleva una parte en texto y otra en HTML.
- Un correo rebotado llega por el webhook de Equipaggio. El servidor marca la dirección como inválida, y la app le dice al usuario que su correo no llega.
- El servidor recibe correo en direcciones de Equipaggio: las registra con `register_address`, con su vencimiento o sin él, y las suelta con `release_address`, de `services/transport.py`, por `PUT` y `DELETE` de `/email-addresses/{dirección}` de la API de Equipaggio. Una dirección de otro producto responde 409 ([ADR-0312](../adr/0312-el-servidor-recibe-correo-en-direcciones-de-equipaggio-y-lo-toma-en-received-mail-py.md)).
- Un correo que llega a una dirección del servidor llega como el webhook `email.received` de Equipaggio, con `id`, `to`, `from`, `subject` y `receivedAt`. El webhook baja el mensaje completo con `received_email` de `transport.py` (`GET /email-received/{id}`, que Equipaggio guarda 48 h) y se lo pasa a `received` de `services/received_mail.py`, que declara el repositorio. Si bajarlo o `received` fallan, el webhook no responde 2xx, no se guarda su `webhook-id` y Equipaggio lo reintenta.
- El repositorio filtra por remitente en `received`: cualquiera puede escribir a una dirección.
- La clave pública de una firma asimétrica sale de `Settings`, nunca de la petición.
- Un webhook con un `webhook-timestamp` a más de 5 minutos de la hora del servidor se rechaza ([Webhook Security, *Replay Attack Protection*](../fuentes/owasp/Webhook_Security.md)).
- El servidor verifica las firmas de `webhook-signature` con el esquema de [Standard Webhooks 1.0.2](https://github.com/standard-webhooks/standard-webhooks/blob/v1.0.2/spec/standard-webhooks.md#signature-scheme), el del webhook de Equipaggio: sobre `webhook-id`, `webhook-timestamp` y el cuerpo tal como llegó, sin volver a serializarlo ([Webhook Security, *Signature Verification*](../fuentes/owasp/Webhook_Security.md)).
- El servidor acepta el webhook si una de sus firmas vale, y solo de los esquemas que espera; si ninguna vale, responde 401 sin decir por qué ([Webhook Security, *Signature Verification*](../fuentes/owasp/Webhook_Security.md)).
- Una firma simétrica se compara en tiempo constante ([Webhook Security, *Signature Verification*](../fuentes/owasp/Webhook_Security.md)).
- El servidor guarda el `webhook-id` de cada webhook procesado, en Valkey por 4 días, más que los reintentos de Equipaggio, y a uno repetido le responde 204 sin repetir su efecto ([Webhook Security, *Idempotency and Duplicate Events*](../fuentes/owasp/Webhook_Security.md)).

## Envíos al exterior

- Un correo o un SMS sigue [Correo y SMS](#correo-y-sms).
- Un push de una petición se encola con `messages.later` en su sesión, y `get_session` lo envía después del commit, también el de un `KeptError`: una petición que se deshace no envía nada, y un envío que falla va al log con su traceback. El push le llega a otra persona: su fallo no es de quien hizo la petición.
- El servidor llama a otro servicio, como Nominatim o la API de correo, con un solo `httpx.AsyncClient` para toda la app, salvo FCM, que va por su biblioteca, y Web Push, que va por aiohttp.

## Errores

Contrato: [transversal.md](transversal.md#errores).

- Un error con tipo propio se lanza con `AppError`; uno que su código de estado ya explica, con `HTTPException`, y sale como `about:blank`.
- Un error que tiene que dejar escrito un cambio, como el fallo de una contraseña o el borrado de una sesión por reúso, se lanza envuelto en `KeptError`: la dependencia de la sesión hace commit y después deja salir el error que envuelve. Es la excepción al rollback de [Base de datos](#base-de-datos).

## Fechas

Contrato: [transversal.md](transversal.md#fechas).

- Los campos de fecha y hora de los esquemas son `Timestamp`, del esquema base: entra solo como cadena RFC 3339 y queda en UTC. `AwareDatetime` acepta también un número como epoch y una hora sin segundos, y conserva el desfase que recibe; un `datetime`, además, una hora sin zona.
- Los campos de fecha sin hora de los esquemas son `Day`, del esquema base: entra solo como cadena `AAAA-MM-DD`. `date` acepta también un número como epoch y una fecha con hora en cero.

## Idiomas

Contrato: [transversal.md](transversal.md#idiomas).

- El servidor traduce con Babel.
- Las pruebas leen los catálogos compilados: el job `server` de CI los compila con `pybabel compile` antes de pytest.
- El catálogo de cada idioma traduce todos los textos de los archivos de las cuentas que se copian sin editar: sin su traducción, un texto sale en inglés, sin error.
- El `.mo` no se versiona: `release.yml` lo compila del `.po` con `pybabel compile -d src/app/locale` y viaja en el artefacto.
- El servidor guarda el idioma de `Accept-Language` con el FID de cada instalación de la app y con cada suscripción web, y en el usuario el último elegido, para el correo.

## Límite de tasa

Estándar: [RFC 6585](../fuentes/rfc/rfc6585.txt).

- Los contadores viven en Valkey, compartidos por todos los procesos.
- Cada límite es una ventana deslizante, en `services/limits.py`: un sorted set por clave guarda la hora de cada intento, y un script de Lua cuenta el intento en todos los límites de la petición solo si ninguno está lleno.
- Todo 429 lleva `Retry-After`: el cliente sabe cuándo reintentar ([RFC 6585 §4](../fuentes/rfc/rfc6585.txt)).
- Una petición que pasa su límite responde 429 ([RFC 6585 §4](../fuentes/rfc/rfc6585.txt)).
- El `detail` de un 429 dice qué límite se pasó ([RFC 6585 §4](../fuentes/rfc/rfc6585.txt)).

## Llamadas de voz y video

Estándar: [RFC 8656](../fuentes/rfc/rfc8656.txt).

Contrato: [transversal.md](transversal.md#llamadas-de-voz-y-video).

- Una credencial de TURN dura 1 hora. coturn la revisa solo al abrir el relay, así que vencer no corta una llamada en curso. [coturn 4.6.1](https://raw.githubusercontent.com/coturn/coturn/4.6.1/src/server/ns_turn_server.c)
- La llamada que suena vive en Valkey, con su oferta y un TTL de 60 segundos. Una llamada sin respuesta en ese plazo queda perdida.
- El usuario de una credencial de TURN es `<vencimiento>:<azar>`, con 128 bits al azar distintos en cada una: coturn cuenta sus asignaciones por usuario, y los dos lados de una llamada no las comparten. [Comprobado](../comprobaciones/despliegue.md)
- El usuario no lleva la cuenta: coturn lo recibe sin cifrar ([RFC 8656 §21.1.6](../fuentes/rfc/rfc8656.txt)).

## Mapas

Contrato: [transversal.md](transversal.md#mapas).

- Las respuestas de Nominatim se guardan en Valkey.

## Montos

Contrato: [transversal.md](transversal.md#montos).

- Un monto es `Decimal` en los esquemas y entra solo como cadena. Pydantic acepta también un número JSON, lo declara así en el OpenAPI de las peticiones y lo recorta si excede un `double`.
- Un monto se serializa sin exponente. Pydantic lo escribe con `str`, que puede dar `1E-7`.

## OpenAPI y clientes

Estándar: la [especificación OpenAPI 3.1](../fuentes/openapi/openapi-3.1.2.md).

Contrato: [transversal.md](transversal.md#openapi-y-clientes).

- Cada router lleva un solo tag.
- El OpenAPI se exporta a `server/openapi.json`, versionado, y una prueba falla si no coincide con la app. Un cambio de contrato se ve en el diff.
- En producción no se sirven el OpenAPI ni su documentación.
- El `operationId` es el tag seguido del nombre de la función, en camelCase: el tag lo hace único en toda la API ([OpenAPI, *Operation Object*](../fuentes/openapi/openapi-3.1.2.md)).
- Cada operación declara sus errores como `application/problem+json` con el esquema del problema, y el 422 con el del problema `validation` ([OpenAPI, *Responses Object*](../fuentes/openapi/openapi-3.1.2.md)).
- Un `GET`, un `HEAD` o un `DELETE` no lleva cuerpo ([OpenAPI, *Operation Object*](../fuentes/openapi/openapi-3.1.2.md)).

## Paginación

Contrato: [transversal.md](transversal.md#paginación).

- La petición es `PageParams`, o `SkipParams` si acepta `skip`. La respuesta es `Page[T]`, o `CountedPage[T]` si devuelve `totalSize`.
- El token guarda la columna y el `id` del último elemento, y los filtros, en JSON codificado en base64url, sin cifrar y sin clave ([transversal.md](transversal.md#paginación)).

## Pagos

Estándar: el [*Secure Integration of Third-Party Payment Gateways Cheat Sheet*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md) de OWASP.

Contrato: [transversal.md](transversal.md#pagos).

- Con Stripe, el servidor llama a su API con los métodos `_async` de `stripe`, que van por httpx, y verifica cada notificación con `construct_event`: los métodos sin el sufijo bloquean el bucle de eventos. [stripe 17.1.0](https://raw.githubusercontent.com/stripe/stripe-python/v17.1.0/README.md)
- El servidor valida cada producto, precio y descuento del pedido y calcula el total con sus propios datos antes de crear la orden en la pasarela ([Payment Gateways, *1. Sending Order data*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- Solo una notificación de servidor a servidor confirma un pago: los parámetros de la redirección del usuario no ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- El servidor verifica la autenticidad de cada notificación de la pasarela, con su firma ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- Un pedido se cumple solo después de consultar el estado del pago en la API de la pasarela, y si el monto, la moneda y el id de la orden son los esperados ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- El ID de cada evento procesado se guarda con una restricción única: un evento se procesa una sola vez, aunque llegue repetido o dos entregas lleguen a la vez ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- Una notificación que llega tarde o fuera de orden se verifica y se concilia con el estado actual del pago, aunque el pago haya vencido ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).
- Cada inicio de pago, redirección y notificación va al registro de eventos con su hora y su IP, el id de la notificación, el resultado de su validación y la orden, sin cabeceras ni cuerpos crudos, credenciales ni datos de pago ([Payment Gateways, *2. Redirect to webhook*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md) y [*Logging and Monitoring*](../fuentes/owasp/Third_Party_Payment_Gateway_Integration.md)).

## Permisos

Estándares: el [*Authorization Cheat Sheet*](../fuentes/owasp/Authorization.md) de OWASP y [RFC 9110](../fuentes/rfc/rfc9110.txt).

- Cada ruta declara quién la llama con una dependencia: `public`, o la de su permiso, marcada con `@access` de `dependencies.py`. Qué permisos tiene cada rol, en un servidor con cuentas, está en [autenticacion.md](autenticacion.md#roles-y-permisos).
- Una sola consulta, filtrada por el usuario, decide entre el 404 y el 403 de un recurso, y no confirma que exista uno ajeno.
- Un recurso que no pertenece al usuario responde 404, como si no existiera; uno que el usuario ve pero sobre el que no puede hacer esa acción responde 403 ([RFC 9110 §15.5.4](../fuentes/rfc/rfc9110.txt) y [§15.5.5](../fuentes/rfc/rfc9110.txt)).
- Un `PUT` que crea con el uuid del cliente el id de un recurso de otro usuario choca con su clave primaria y responde 404, sin tocar ese recurso: `rows.of_another` distingue ese choque del de una restricción única, que responde 409. Ese 404 y el 201 de un id libre sí distinguen que el id ajeno existe; se acepta, porque un uuid v4 tiene 122 bits al azar y nadie lo adivina.
- Un permiso combina el rol y la relación: el rol de la cuenta da las acciones que puede hacer, y su relación con el recurso, como ser su dueño o miembro de su organización, los recursos sobre los que las hace ([Authorization Cheat Sheet, *Prefer Attribute and Relationship Based Access Control over RBAC*](../fuentes/owasp/Authorization.md)).
- El servidor comprueba el permiso en cada petición, sobre el objeto concreto que pide, con una configuración global: el router de `/api` lleva `deny_by_default`, que responde 404 a una ruta que no declara quién la llama. Lo que oculta un cliente no cuenta como control ([Authorization Cheat Sheet, *Validate the Permissions on Every Request*](../fuentes/owasp/Authorization.md) y [*Verify that Authorization Checks are Performed in the Right Location*](../fuentes/owasp/Authorization.md)).
- Ninguna ruta queda abierta por omisión, ni por la configuración por defecto de una biblioteca: el acceso que da cada una está escrito en ella ([Authorization Cheat Sheet, *Deny by Default*](../fuentes/owasp/Authorization.md)).
- Una cuenta tiene solo los permisos que necesita ([Authorization Cheat Sheet, *Enforce Least Privileges*](../fuentes/owasp/Authorization.md)).
- Un permiso que falla lanza una excepción que responde el manejador de errores de la app, sin datos internos ([Authorization Cheat Sheet, *Exit Safely when Authorization Checks Fail*](../fuentes/owasp/Authorization.md)).
- Cada permiso tiene una prueba de que quien no lo tiene recibe 403 o 404 ([Authorization Cheat Sheet, *Enforce Least Privileges*](../fuentes/owasp/Authorization.md) y [*Create Unit and Integration Test Cases for Authorization Logic*](../fuentes/owasp/Authorization.md)).

## Push

Estándar: [RFC 8030](../fuentes/rfc/rfc8030.txt).

Contrato: [transversal.md](transversal.md#push).

- El repositorio declara en `PUSH` de `push.py` por dónde envía: FCM, Web Push, los dos o ninguno. El servidor monta solo las rutas de lo que declara, y envía solo por ahí.
- La credencial de FCM es `firebase_credentials` de `Settings`, el JSON de la cuenta de servicio en una línea, y `{}` en un despliegue sin FCM. La clave privada de VAPID es `vapid_key`: 32 bytes aleatorios en base64url.
- La clave pública de VAPID sale de la privada.
- El `sub` del JWT de VAPID es `contact` de `Settings`, que es un correo.
- El servidor envía a FCM con `messaging.send_each_async` del Admin SDK, con el FID en `fid`, de a 500 mensajes.
- El token de Google se renueva solo antes de enviar y en un hilo: la credencial es una `service_account.Credentials` de google-auth, con el alcance `firebase.messaging`, que no se renueva durante el envío. `send_each_async` renueva con una llamada síncrona, que detiene el bucle de eventos hasta que Google responde, un token vencido y, dos veces por mensaje, el que recibe 401. FCM responde 401 también cuando falta la clave de APNs o no vale. [firebase-admin 7.8.0](https://raw.githubusercontent.com/firebase/firebase-admin-python/v7.8.0/firebase_admin/_http_client.py) y [FCM](https://firebase.google.com/docs/reference/fcm/rest/v1/ErrorCode)
- Los push de un aviso salen a la vez, y cada uno espera a lo sumo 5 segundos: un endpoint que no responde no retiene la petición.
- El log de un push que falla lleva el id de la sesión y el estado o el tipo del error, sin traceback: su mensaje puede traer el endpoint, y con él se le puede enviar.
- El `tag` de un aviso va en `tag` de `AndroidNotification` y en el encabezado `apns-collapse-id` de APNs, que reemplazan en el dispositivo la notificación con el mismo. [FCM](https://firebase.google.com/docs/reference/fcm/rest/v1/projects.messages#androidnotification) y [APNs](https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns)
- Un FID al que FCM responde `UNREGISTERED` se borra: FCM ya no le entrega nada. [FCM](https://firebase.google.com/docs/cloud-messaging/manage-tokens)
- El servidor cifra el Web Push con `WebPusher.encode` de pywebpush, lo firma con `Vapid02` de py-vapid y lo envía con una sola `aiohttp.ClientSession` para toda la app.
- El endpoint de una suscripción web lo elige el cliente, y el servidor le hace un `POST`. Por eso la `ClientSession` abre cada conexión con un `socket_factory` que rechaza la dirección que `ipaddress` no marca como global, y el servidor no sigue una redirección, no lee el cuerpo de la respuesta ni guarda sus cookies: un endpoint no lleva al servidor a su propia red, a la máquina ni a los metadatos del proveedor, ni le llena la memoria. `webpush_async` sigue la redirección y lee el cuerpo entero, descomprimido. [pywebpush 2.5.0](https://raw.githubusercontent.com/web-push-libs/pywebpush/4a2b66dae1408a19eb2c3f724ef0792f5258e72b/pywebpush/__init__.py)
- Una suscripción web se rechaza con 422 si `p256dh` no es un punto de P-256 o `auth` no mide 16 bytes.
- Una suscripción web que responde 410 se borra: el servicio de push de Firefox responde 410 a una suscripción que ya no vale. [autopush](https://raw.githubusercontent.com/mozilla-services/autopush-rs/60841760e34878715780bdc57309a31d1d33fd95/docs/src/errors.md)
- El TTL de un aviso que no caduca es de 28 días ([RFC 8030 §5.2](../fuentes/rfc/rfc8030.txt)).
- Una suscripción web se rechaza con 422 si su endpoint no es una URL `https` ([RFC 8030 §8](../fuentes/rfc/rfc8030.txt)).
- Una suscripción web que responde 404 se borra: venció ([RFC 8030 §7.3](../fuentes/rfc/rfc8030.txt)).

## Registro de eventos

Estándares: el [*Logging Cheat Sheet*](../fuentes/owasp/Logging.md) y el [*Application Logging Vocabulary Cheat Sheet*](../fuentes/owasp/Logging_Vocabulary.md) de OWASP.

- Los eventos van en una sola tabla, `event_log`, y un cambio de fila también es un evento, con los campos cambiados en `details`: lo que pasó alrededor de una hora se lee en una consulta.
- `actor_label` guarda el identificador tal como llegó: así queda el intento sobre una cuenta que no existe.
- Un valor de una fila entra en `details` solo si su tabla y su campo están en una lista blanca: una columna nueva no se registra sola. Un campo fuera de la lista se registra como cambiado, sin su valor.
- Un evento se escribe en su propia transacción, salvo el de un cambio de fila, que va en la del cambio: un fallo queda aunque la petición se deshaga, y un cambio deshecho no queda.
- El rol de la app se llama como la app, y solo tiene `INSERT` y `SELECT` sobre `event_log`: un error o una inyección en la app no cambian ni borran el rastro. El rol no es el dueño de la tabla.
- `actor_id` es un `uuid` sin clave foránea, y `ip_address`, un `inet`: el rastro sobrevive a la cuenta, e `inet` rechaza una dirección malformada.
- La purga es una tarea periódica que borra lo que pasó la retención con la credencial del dueño del esquema, la de las migraciones: el servidor no la recibe.
- Un evento que no se puede escribir hace fallar la operación que lo registra: un rastro incompleto no pasa en silencio.
- La retención de `event_log` es una constante en días en `services/events.py`, y la plantilla guarda 365.
- `action` es el nombre del vocabulario sin sus parámetros, como `authn_login_fail`. Los parámetros van en sus columnas: así se consultan ([Logging Vocabulary, *The Vocabulary*](../fuentes/owasp/Logging_Vocabulary.md)).
- `level` es `info`, `warn` o `critical`, el nivel que el vocabulario da al evento ([Logging Vocabulary, *The Vocabulary*](../fuentes/owasp/Logging_Vocabulary.md)).
- `event_log` se retiene un plazo fijo, mayor que cero: la IP y el user agent son datos personales ([Logging Cheat Sheet, *Disposal of logs*](../fuentes/owasp/Logging.md)).
- Solo el rol de la app y el dueño leen `event_log`, y ningún rol es miembro de ellos. La migración de `event_log` se lo quita a `<app>_read`, que lee el resto de la base ([despliegue.md](despliegue.md#postgresql)) ([Logging Cheat Sheet, *Protection*](../fuentes/owasp/Logging.md)).
- La copia en solo lectura de `event_log` es el respaldo de [despliegue.md](despliegue.md#respaldos), en cada corrida ([Logging Cheat Sheet, *Protection*](../fuentes/owasp/Logging.md)).
- Detectar que una fila de `event_log` se cambió o se borró le toca a quien la copia fuera de la máquina por la ruta de [Salud](#salud): en la máquina, solo el dueño y `root` pueden cambiarla, y `root` también cambia lo que lo detectaría ([Logging Cheat Sheet, *Protection*](../fuentes/owasp/Logging.md)).
- Cada evento guarda cuándo, desde dónde, quién y qué: `occurred_at`, `ip_address`, `user_agent`, `actor_id`, `actor_label`, `action`, `level`, `target_type`, `target_id` y `details` en `jsonb` y, si el repositorio es multi-tenant, `tenant_id` ([Logging Cheat Sheet, *Event attributes*](../fuentes/owasp/Logging.md)).
- `trace_id` es el trace-id del span actual, el mismo del log y del `traceId` del error ([Logging Cheat Sheet, *Event attributes*](../fuentes/owasp/Logging.md)).
- Se registran los inicios de sesión, buenos y fallidos, como `authn_login_success`, `authn_login_successafterfail`, `authn_login_fail` y `authn_login_fail_max`; el bloqueo de un autenticador, como `authn_login_lock`; el cambio de contraseña, como `authn_password_change` o `authn_password_change_fail`, cada token para acceder a un servicio que se crea, se revoca o se borra, como `authn_token_created`, `authn_token_revoked` y `authn_token_delete`, y el token revocado que se vuelve a presentar, como `authn_token_reuse`, también el secreto de refresco que ya rotó. Los tokens de una sesión registran los eventos de la sesión ([Logging Vocabulary, *Authentication*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran el acceso denegado, como `authz_fail`; el cambio de los permisos de una cuenta, como `authz_change`, y cada acción de un administrador, como `authz_admin` ([Logging Vocabulary, *Authorization*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran la sesión que se crea, se renueva, vence, se cierra o se usa vencida, como `session_created`, `session_renewed`, `session_expired`, `session_logout` y `session_use_after_expire`, y la cuenta que pasa su máximo de sesiones, como `excess_sessions_exceeded` ([Logging Vocabulary, *Session Management*](../fuentes/owasp/Logging_Vocabulary.md) y [*Excessive Use*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran el fallo de validación de la entrada, como `input_validation_fail`, el de un valor que no está en su lista, como `input_validation_discrete_fail`, y el campo que el servidor no espera, como `malicious_extraneous` ([Logging Vocabulary, *Input Validation*](../fuentes/owasp/Logging_Vocabulary.md) y [*Malicious Behavior*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran el límite de tasa que se pasa, como `excess_rate_limit_exceeded`, y la petición sin un `Origin` válido, como `malicious_csrf` ([Logging Vocabulary, *Excessive Use*](../fuentes/owasp/Logging_Vocabulary.md) y [*Malicious Behavior*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran cada archivo que se sube, se valida, se guarda o se borra, como `upload_complete`, `upload_validation`, `upload_stored` y `upload_delete` ([Logging Vocabulary, *File Upload*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran la cuenta que se crea, se cambia, se archiva o se borra, como `user_created`, `user_updated`, `user_archived` y `user_deleted`, y el permiso de un objeto que cambia, como `privilege_permissions_changed` ([Logging Vocabulary, *User Management*](../fuentes/owasp/Logging_Vocabulary.md) y [*Privilege Changes*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran el fallo de un cifrado o un descifrado, como `crypt_encrypt_fail` y `crypt_decrypt_fail`, y el paso que llega fuera de su orden, como `sequence_fail` ([Logging Vocabulary, *Encryption/Decryption*](../fuentes/owasp/Logging_Vocabulary.md) y [*Sequence Errors*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran la creación, la lectura, el cambio y el borrado de un dato sensible, como `sensitive_create`, `sensitive_read`, `sensitive_update` y `sensitive_delete`, sin copiar el dato ([Logging Vocabulary, *Sensitive Data Changes*](../fuentes/owasp/Logging_Vocabulary.md)).
- Se registran el arranque y la parada del servidor, como `sys_startup` y `sys_shutdown` ([Logging Vocabulary, *System Events*](../fuentes/owasp/Logging_Vocabulary.md)).
- Un error de la app, como una excepción sin manejar o el fallo de un tercero, va al log con su traceback ([Logging Cheat Sheet, *Which events to log*](../fuentes/owasp/Logging.md)).
- Ningún usuario queda fuera del registro, tampoco un administrador ni quien vigila el servidor ([Logging Cheat Sheet, *Data to exclude*](../fuentes/owasp/Logging.md)).
- Ni el log ni `event_log` guardan código, un id de sesión, una contraseña, una cadena de conexión, una clave, datos de pago ni datos personales sensibles, además de los tokens de [autenticacion.md](autenticacion.md#sesión) ([Logging Cheat Sheet, *Data to exclude*](../fuentes/owasp/Logging.md)).
- Un valor que llega de afuera entra al log sin retornos de carro ni saltos de línea: una línea no se hace pasar por otra ([Logging Cheat Sheet, *Event collection*](../fuentes/owasp/Logging.md)).
- Un dato de un evento que llega de afuera se valida antes de registrarlo: un campo malformado se omite, y el evento se registra igual, con el fallo de validación ([Logging Cheat Sheet, *Event collection*](../fuentes/owasp/Logging.md)).

## Salud

- `GET /api/health` responde 204, o 503 si la base o Valkey no contestan.
- `GET /api/health/events` responde `lastCriticalAt`, la hora del último evento `critical` de `event_log`, y `lastBackupAt`, la fecha de `last-backup` de [despliegue.md](despliegue.md#respaldos), o `null` si no hay. Quien lo consulta decide cuándo avisar: el servidor no fija umbrales.
- La misma ruta responde `lastEventAt`, la hora del último evento de `event_log` de cualquier nivel, o `null`.
- La misma ruta responde `diskFreeBytes` y `diskTotalBytes`, del disco de su `StateDirectory=`. El libre es el que puede escribir un usuario sin privilegios, como PostgreSQL.
- La ruta exige el token de `health_token` en `Authorization: Bearer`, comparado en tiempo constante, y sin él responde 401.
- Un token equivocado deja un evento `authn_login_fail`, de nivel `warn`.
- El servidor lee `last-backup` en la carpeta padre de su `StateDirectory=`, sin otra configuración.
- `GET /api/health/event-log`, con el mismo token, responde las filas de `event_log` en un `Page` de [Paginación](#paginación), en orden de transacción.
- `event_log` tiene la columna `xid`, un `xid8` con `pg_current_xact_id()` por defecto, y la ruta solo responde las filas con un `xid` menor que `pg_snapshot_xmin(pg_current_snapshot())`.

## Trazas

- La app configura un `TracerProvider` del SDK de OpenTelemetry: sin él, FastAPI no crea spans y no hay trace-id.
- La telemetría no sale del proceso: el `TracerProvider` no tiene exportador, y la app crea FastAPI con `telemetry={"auto_configure": False}`. Una traza no ve la base ni sigue a otro servicio, y su trace-id ya está en cada log y en cada error. Sin ese parámetro, si el exportador OTLP llega instalado, como con `fastapi[standard]`, `FASTAPI_OTEL_AUTO_CONFIGURE=true` y `OTEL_EXPORTER_OTLP_ENDPOINT` le agregan uno sin cambiar el código. [FastAPI 0.165.0](https://raw.githubusercontent.com/fastapi/fastapi/0.165.0/fastapi/telemetry/_runtime.py)
- El propagador global de OpenTelemetry ignora `traceparent`: cada petición y cada WebSocket empiezan una traza nueva. El cliente no elige el id con el que se buscan sus registros. Es un propagador propio: con `OTEL_PROPAGATORS=none`, FastAPI falla en cada petición.
- Cada vuelta de una tarea periódica o de un worker empieza su propia traza.
- Cada línea de log lleva el trace-id del span actual.

## Verificación

Opcional: lo lleva el servidor con cuentas que comprueba quién es una persona, el que tiene `routers/verifications.py` ([ADR-0353](../adr/0353-la-verificacion-de-identidad-es-un-modulo-comun-y-cada-producto-declara-lo-suyo-en-verified-py.md)).

- La persona manda las fotos de su documento, y alguien del producto decide sobre ellas. Las fotos y la decisión quedan en el servidor del producto.
- El repositorio declara en `services/verified.py` los documentos que toma de cada país y las fotos de cada uno, en `DOCUMENTS`; cuánto vale una aprobación, en `VALID`; y cuánto guarda las fotos, en `KEPT`. El de la plantilla es un ejemplo: un repositorio no lo deja igual.
- `decided`, de `verified.py`, hace lo que la decisión significa en el producto, en su misma transacción: si falla, no se decidió nada.
- Una verificación está en `draft` mientras la persona manda sus fotos, en `submitted` mientras espera, en `returned` si hay fotos por repetir, y termina en `approved` o en `rejected`.
- Una cuenta tiene a lo sumo una abierta, y otra responde 409. La aprobada vale hasta `expiresAt`, también mientras otra espera o si otra se rechaza.
- `GET /api/verification-documents` responde lo que toma el producto, y `PUT /api/verifications/{id}` empieza una con el país, el documento, el consentimiento, que tiene que ser `true`, y la versión del aviso de privacidad en `notice`. Repetida responde 200, y con otro documento, antes de enviarla, borra las fotos que ese no pide.
- `PUT /api/verifications/{id}/photos/{photo}` manda una foto en lugar de la anterior: JPEG, PNG o WebP, de hasta 8 MB. Una que el documento no pide responde 404.
- `PUT /api/verifications/{id}/submission` la envía, y responde 409 si falta una foto. Lo enviado no cambia, salvo la foto que pide el operador en una [videollamada](#videollamada). `GET /api/verifications/current` responde a la persona su última verificación, con lo que falta, y la aprobada que vale.
- Una cuenta manda a lo sumo 60 imágenes por hora.
- Decide quien tiene el permiso `verify`, sobre la gente de su tenant, o de su división si es de una, y nunca sobre sí mismo. Ve solo lo enviado: `GET /api/verifications`, paginadas, primero la que más espera, con `status` y `accountId` como filtros, y `GET /api/verifications/{id}`, con sus fotos.
- Cada foto que ve quien decide, por `GET /api/verifications/{id}/files/{fileId}`, deja `sensitive_read`.
- `PUT /api/verifications/{id}/decision` lleva el `submittedAt` que se leyó: si la verificación cambió desde entonces, o ya decidió otra persona, responde 409. Aprobar dice cómo se comprobó, por las fotos, en persona o por videollamada; rechazar dice por qué, y devolver, además, qué fotos repetir.
- La tarea `verifications`, cada día, borra las fotos de las que pasaron `KEPT` desde su último cambio, aprobadas o no. La decisión queda sin sus fotos, la que nunca se decidió se borra entera, y la que espera las conserva.
- Las verificaciones se borran con la cuenta. Un repositorio cuyo `erasing` deja la fila de la cuenta las borra ahí.

Plantilla: de [plantilla/server/](../plantilla/server/), se copian sin editar `models/stored.py`, `models/verification/`, `routers/verifications.py`, `schemas/verifications.py`, `services/uploads.py`, `services/verifications.py`, `tests/test_uploads.py` y `tests/test_verifications.py`. El servidor que lo adopta completa `services/verified.py`; `enums.py`, con el permiso `verify`, `IdentityDocument` e `IdentityPhoto`; `errors.py`, con `IMAGE_REJECTED`; `methods.py`, con los roles que tienen `verify`; `main.py`, con `verifications.router`; `tasks.py`, con la tarea `verifications` en `TASKS` y `"verifications": "daily"` en `TIMERS`; `pyproject.toml`, con `python-multipart`, y la migración, con los permisos del producto. La tabla `_file` de otro recurso puede usar `Stored` y `uploads.py`.

## Videollamada

Opcional: la lleva el servidor con cuentas donde una persona llama a un operador, el que tiene `routers/video_calls.py` ([ADR-0361](../adr/0361-la-videollamada-es-un-modulo-comun-que-no-sabe-para-que-se-llama.md)).

- La persona llama desde la app o la web, espera, y la atiende un operador en el panel. Las salas, las señales y coturn son de Equipaggio: el servidor abre la sala con la clave del producto, y le da a cada lado su llave del WebSocket de Equipaggio. Guarda quién llamó, quién atendió y cuándo, sin video ni sonido.
- El repositorio declara en `services/calling.py` los motivos de una llamada, en `REASONS`; qué página abre el aviso, en `PAGE` y `PIECES`; y cuánto guarda las llamadas, en `KEPT`. El de la plantilla tiene la verificación como único motivo.
- Un `Reason` dice qué permiso atiende, cuándo no se puede llamar (`opening`), qué se hace con la foto que pide el operador (`photos`) y qué pasa al terminar (`ended`), que corre en la transacción que termina la llamada.
- El panel de quien atiende repite `PUT /api/video-calls/attendance` cada minuto, y manda `DELETE` al dejar de atender. Atender vence a los 3 minutos sin repetirlo, y vale en el tenant del operador, o en su división si es de una.
- `GET /api/video-calls/availability` dice a la persona si alguien atiende su motivo. Sin nadie, `PUT /api/video-calls/{id}` responde 409 `nobody-attends`.
- Una cuenta tiene a lo sumo una llamada sin terminar, otra responde 409, y `GET /api/video-calls/current` la devuelve en `videoCall` para volver a ella. Dura a lo sumo 2 horas, con su espera, y una cuenta empieza a lo sumo 20 por hora.
- Cada lado pide su llave al entrar, también si recargó la página. Después de un corte vuelve con la misma: la persona con `POST /api/video-calls/{id}/key`, y el operador con `POST /api/video-calls/{id}/attendance`, que además toma la llamada. Otro operador recibe 409, salvo que el primero se haya ido y la persona siga esperando. Nadie atiende su propia llamada.
- Equipaggio avisa quién está en la sala con los webhooks `video_room.*`. Uno más viejo que el último se descarta, y el de una persona que espera manda un push a quienes atienden.
- `GET /api/video-calls` da a quien atiende las llamadas que esperan y las que siguen, primero la más vieja. El panel la vuelve a pedir mientras atiende.
- El operador que atiende pide una foto con `PUT /api/video-calls/{id}/asked`, y la persona la manda con `PUT /api/video-calls/{id}/photos/{photo}`: la red de un teléfono puede no dar un video donde se lea un documento. Una que nadie pidió responde 409.
- Cualquiera de los dos cuelga con `POST /api/video-calls/{id}/end`, que cierra la sala para los dos.
- La llamada de una verificación empieza con las fotos ya enviadas, y la foto que se pide en ella reemplaza a la enviada: una decisión sobre lo que se leyó antes responde 409. El producto que exige la llamada para aprobar llama a `verification_calls.require` en `decided`, de `verified.py`.
- La tarea `video_calls`, cada día, borra las llamadas que pasaron `KEPT`.

Plantilla: de [plantilla/server/](../plantilla/server/), se copian sin editar `models/call/`, `models/stored.py`, `routers/video_calls.py`, `schemas/video_calls.py`, `services/call_reason.py`, `services/uploads.py`, `services/video_calls.py`, `services/video_rooms.py` y `tests/test_video_calls.py`, y si el servidor también lleva la [verificación](#verificación), `services/verification_calls.py` y `tests/test_verification_calls.py`. El servidor que la adopta completa `services/calling.py`; `enums.py`, con `CallReason` y el permiso de cada motivo; `errors.py`, con `NOBODY_ATTENDS` e `IMAGE_REJECTED`; `main.py`, con `video_calls.router` y `webhooks.HANDLERS["video_room"]`; `tasks.py`, con la tarea `video_calls` en `TASKS` y `"video_calls": "daily"` en `TIMERS`; `pyproject.toml`, con `python-multipart`; `messages.po`, con los textos del aviso, y la migración, con los motivos del producto.

## Versión mínima de cliente

Contrato: [transversal.md](transversal.md#versión-mínima-de-cliente).

- La configuración guarda la versión mínima de cada pieza.
- La comprobación es una dependencia del router de `/api`: corre antes que las dependencias de cada ruta y que la validación, y un cliente viejo recibe `client-outdated` antes que un 401 o un 422.

## WebSocket

Estándar: el [*WebSocket Security Cheat Sheet*](../fuentes/owasp/WebSocket_Security.md) de OWASP.

Contrato: [transversal.md](transversal.md#websocket) y [autenticacion.md](autenticacion.md#websocket).

- El WebSocket es `GET /api/websocket`.
- Cada proceso se suscribe a Valkey y reenvía a sus conexiones, con un canal por usuario.
- Un mensaje para un usuario, o el cierre de sus sesiones, se publica después del commit, antes que los correos y los SMS de la petición.
- Un proceso que pierde su suscripción a Valkey cierra sus conexiones con 1012: lo que se publicó mientras tanto, como el cierre de una sesión, no llega.
- Una conexión no usa la dependencia de la `AsyncSession`: abre una sesión corta para cada lectura. La dependencia ocupa una conexión del pool mientras dura el WebSocket.
- La conexión número 11 responde 429 con `Retry-After` de 30 segundos.
- Cada conexión ocupa un lugar en Valkey que vence a los 60 segundos y se renueva cada 30: el de un proceso que murió se libera solo.
- Una conexión guarda su lugar hasta que termina su TCP, también la que dejó de leer: Uvicorn no cierra la que tiene datos sin entregar. [Uvicorn 0.54.0](https://raw.githubusercontent.com/encode/uvicorn/0.54.0/uvicorn/protocols/websockets/websockets_sansio_impl.py)
- Una conexión tiene a lo sumo 100 mensajes por enviar, y la que se pasa se cierra con 1013.
- Un mensaje binario cierra la conexión con 1003.
- Un mensaje que no se acepta deja el mismo evento que el cuerpo de una petición.
- Una conexión sin mensajes no se cierra: la conexión existe para esperar eventos del servidor, y el ping de Uvicorn ya cierra la que se cayó.
- Los mensajes no llevan nonce: WSS ya impide que alguien fuera de la conexión repita un mensaje.
- Los contadores de los límites del WebSocket viven en Valkey, compartidos por todos los procesos.
- Un usuario tiene a lo sumo 10 conexiones abiertas, y la siguiente se rechaza en el handshake ([WebSocket Security, *Denial-of-Service Protection*](../fuentes/owasp/WebSocket_Security.md)).
- Un usuario manda a lo sumo 100 mensajes por minuto, y la conexión que se pasa se cierra con 1008 ([WebSocket Security, *Denial-of-Service Protection*](../fuentes/owasp/WebSocket_Security.md) y [*Input Validation*](../fuentes/owasp/WebSocket_Security.md)).
- Cada mensaje que pide una acción comprueba su permiso, como la ruta que haría lo mismo ([WebSocket Security, *Message-Level Authorization*](../fuentes/owasp/WebSocket_Security.md)).
- Cada mensaje que llega se valida con su esquema ([WebSocket Security, *Input Validation*](../fuentes/owasp/WebSocket_Security.md)).
- La lectura de cada mensaje atrapa su excepción: un mensaje malformado no tumba la app ([WebSocket Security, *Framework-Specific Best Practices*](../fuentes/owasp/WebSocket_Security.md)).
- Un envío a una conexión lenta no acumula mensajes en memoria sin límite ([WebSocket Security, *Denial-of-Service Protection*](../fuentes/owasp/WebSocket_Security.md)).
- El WebSocket no hace de túnel hacia otro servicio ([WebSocket Security, *Service Tunneling Risks*](../fuentes/owasp/WebSocket_Security.md)).

## Pruebas

- Las pruebas asíncronas corren con el plugin de pytest de AnyIO, con `anyio_mode = "auto"`, y `anyio_backend` es `asyncio`: asyncpg y la app solo corren en asyncio.
- Las pruebas corren contra PostgreSQL. Ven los mismos tipos y restricciones que producción.
- La base de prueba se arma con `python -m app.tasks migrate` antes de pytest: las pruebas ven el esquema de las migraciones, no el de los modelos, y los datos de los seeders.
- Las migraciones de prueba entran como el rol dueño del esquema, y cada conexión de las pruebas toma el rol del servidor con `SET ROLE`: una prueba tiene los permisos del servidor en producción, y una tabla sin su `GRANT` falla en el CI. Lo que corre el dueño, como la purga, se prueba con el fixture `owner`.
- Las pruebas corren contra Valkey, que se vacía en cada prueba: un conteo de intentos no pasa de una prueba a la siguiente.
- Cada prueba corre en una transacción que se deshace al terminar, y las sesiones de la app se unen a ella con `join_transaction_mode="create_savepoint"`: un commit de la app no sale de la prueba.
- Una prueba llama a la app con `AsyncClient` y `ASGITransport` de httpx, y a un WebSocket con `ASGIWebSocketTransport` de httpx-ws, nunca con `TestClient`: corren en el loop de la prueba y ven su transacción, y `TestClient` corre la app en otro loop.
- Una dependencia se reemplaza en una prueba con `app.dependency_overrides`.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «server/» | Los archivos que se copian sin editar coinciden con la plantilla | `verificar.py --repo` |
| Idiomas | «El catálogo de cada idioma» | El catálogo de cada idioma traduce los textos de los archivos de las cuentas | `verificar.py --repo` |
| Contacto | «Opcional: lo lleva el servidor», «Los textos del correo» | El servidor con el contacto copia sus archivos sin editar, y solo él traduce sus textos | `verificar.py --repo` |
| Contacto | «`POST /api/contact-requests`», «Un `website`», «Cada dirección» | El formulario abre una solicitud; el campo oculto, el aviso de privacidad y el límite por IP | `test_the_form_opens_a_request_and_the_superadmin_lists_it`, `test_a_bot_privacy_unaccepted_and_too_many_requests` |
| Contacto | «El superadministrador» | Solo el superadministrador lee el contacto | `test_only_a_superadmin_reads_the_contact` |
| Contacto | «Contesta con `POST /api/contact-requests/{id}/replies`» | La respuesta sale con `replyTo` y en el hilo; la respuesta de la persona vuelve a su solicitud | `test_an_answer_goes_from_the_address_of_the_replies`, `test_an_email_opens_a_request_and_its_reply_joins_it` |
| Contacto | «El producto recibe» | Una sola dirección lleva las respuestas, y quitarla la suelta en Equipaggio | `test_one_address_takes_the_replies_and_another_is_released` |
| Contacto | «Cada superadministrador», «La tarea `contact`» | Un aviso por hora como máximo, por el canal que elige cada superadministrador | `test_each_superadmin_hears_at_most_once_an_hour` |
| Contacto | «La misma tarea» | Una solicitud se borra 365 días después de su último mensaje | `test_a_request_goes_365_days_after_its_last_message` |
| Verificación | «Opcional: lo lleva el servidor», «El repositorio declara» | El servidor que la adopta copia sus archivos sin editar, y su `verified.py` no es el de la plantilla | `verificar.py --repo` |
| Verificación | «`decided`, de `verified.py`» | Si lo del producto falla, no se decidió nada | `test_the_decision_and_what_it_means_go_together` |
| Verificación | «Una cuenta tiene» | Una sola abierta por cuenta, y la aprobada vale mientras otra espera, hasta que vence | `test_an_account_has_one_open_and_no_id_of_another` y `test_the_approved_one_holds_while_another_waits` |
| Verificación | «`GET /api/verification-documents`» | Sin un documento del producto o sin consentimiento no empieza, y otro documento borra las fotos que no pide | `test_a_document_not_taken_or_no_consent_is_refused` y `test_a_repeated_put_is_the_same_and_another_document_drops_photos` |
| Verificación | «`PUT /api/verifications/{id}/photos/{photo}`», «`PUT /api/verifications/{id}/submission`» | Una foto que no se pide es un 404, no se envía sin todas, y lo enviado no cambia | `test_nothing_is_submitted_without_every_photo` y `test_what_was_submitted_does_not_change` |
| Verificación | «Una cuenta manda» | Una imagen que pasa el límite de la cuenta responde 429 | `test_an_account_sends_and_downloads_so_many_images` |
| Verificación | «Decide quien tiene» | Solo quien tiene `verify` decide, en su tenant y su división, sobre lo enviado y nunca sobre sí mismo | `test_only_whoever_verifies_decides_and_never_on_itself`, `test_a_tenant_and_a_division_decide_only_on_their_people` y `test_nobody_decides_on_what_was_not_submitted` |
| Verificación | «Cada foto que ve» | Cada foto que se lee deja `sensitive_read` | `test_a_photo_is_given_to_whoever_decides_and_logged` |
| Verificación | «`PUT /api/verifications/{id}/decision`» | Se decide una vez sobre lo que se leyó, y cada resultado dice lo que necesita | `test_a_decision_is_taken_once_on_what_was_read` y `test_each_outcome_says_what_it_needs` |
| Verificación | «La tarea `verifications`» | Las fotos se borran pasado su plazo, y la decisión queda | `test_the_photos_go_past_their_time_and_the_decision_stays` |
| Videollamada | «Opcional: la lleva el servidor», «El repositorio declara» | El servidor que la adopta copia sus archivos sin editar y declara sus motivos en `calling.py` | `verificar.py --repo` |
| Videollamada | «La persona llama desde» | Cada lado entra con su llave, y quedan quién atendió y cuándo | `test_a_person_calls_waits_and_is_attended` y `test_a_call_needs_equipaggio` |
| Videollamada | «Un `Reason` dice» | Solo quien tiene el permiso del motivo atiende, y un motivo sin fotos no las pide | `test_only_whoever_has_the_permission_attends` y `test_a_reason_without_photos_asks_for_none` |
| Videollamada | «El panel de quien atiende», «`GET /api/video-calls/availability`» | Nadie llama si nadie atiende, y nada cruza a otro tenant ni a otra división | `test_nobody_calls_while_nobody_attends` y `test_an_operator_attends_its_tenant_and_its_division` |
| Videollamada | «Una cuenta tiene» | Una sola llamada sin terminar por cuenta, que se retoma, y que vence con su sala | `test_a_person_has_one_call_and_comes_back_to_it` |
| Videollamada | «Cada lado pide su llave» | Atiende el primer operador, y otro solo si el primero se fue | `test_the_first_operator_attends_until_it_leaves` |
| Videollamada | «Equipaggio avisa quién» | Un webhook viejo no cambia nada, y el de quien espera avisa a quienes atienden | `test_a_late_webhook_changes_nothing` y `test_whoever_waits_is_told_to_those_who_attend` |
| Videollamada | «El operador que atiende» | Solo llega la foto que se pidió, y puede llegar dos veces | `test_the_operator_asks_for_a_photo` |
| Videollamada | «La llamada de una verificación» | Empieza con lo enviado, su foto reemplaza a la enviada, y el producto que la exige no aprueba sin ella | `test_a_person_calls_about_what_it_sent`, `test_the_photo_of_the_call_takes_the_place_of_the_sent_one` y `test_an_approval_needs_the_call_its_decider_attended` |
| Videollamada | «La tarea `video_calls`» | Las llamadas se borran pasado su plazo | `test_old_calls_are_purged` |
| Configuración | «Todo campo de `Settings`» | Todo campo de `Settings` es obligatorio | `test_settings_are_required` |
| Configuración | «`server/sample.json` lleva» | Que `server/sample.json`, si está, lleve cada campo de `Settings` y ninguno más | [scripts/verificar.py](../scripts/verificar.py) |
| Inyección de dependencias | «Las dependencias» | Las dependencias y los parámetros con `Depends`, `Query`, `Path`, `Header`, `Cookie`, `Body`, `Form` o `File` se declaran con `Annotated` | ruff `FAST002` |
| Inyección de dependencias | «La dependencia» | El commit corre antes de enviar la respuesta | `test_failed_commit_is_a_server_error` |
| Errores | «Un error que tiene» | Un `KeptError` hace commit de lo que escribió la petición y sale como el error que envuelve, y otro error lo deshace | `test_kept_error_commits_what_the_request_wrote` |
| Esquemas | «`alias_generator=to_camel` y `serialize_by_alias=True`» | Los nombres en camelCase: todo esquema de la app hereda del esquema base | `test_schemas_inherit_schema` |
| Esquemas | «`validate_by_name=True` en el esquema», «`validate_by_name=False` en los esquemas» | El esquema base lee por nombre, y el de entrada solo por alias | `test_schemas_read_rows_by_name` |
| Base de datos | «Toda relación» | `lazy="raise"` | `test_relationships_raise` |
| Base de datos | «Una relación de uno» | Una relación de uno a muchos deja el borrado al `ON DELETE` | `test_one_to_many_leaves_deletes_to_the_database` |
| Fechas | «Los campos de fecha y hora» | `Timestamp` en los esquemas | `test_schema_datetimes_are_timestamps` |
| Fechas | «Los campos de fecha sin hora» | `Day` en los esquemas, y que solo lee `AAAA-MM-DD` | `test_schema_dates_are_days` y `test_day_takes_only_a_full_date` |
| Base de datos | «Un enum hereda» | Un enum hereda de `StrEnum` | `test_enums_are_strenums`, `test_enums_are_checked_text` y ruff `UP042` |
| Estilo | «Cada columna» | Una columna o relación por línea, y `models/` sin el límite de 99 | `test_mapped_attributes_fit_one_line`, y `ruff format` con `line-length = 320`, el máximo de ruff, en `models/ruff.toml` |
| Trazas | «El propagador» | `traceparent` no continúa la traza | `test_traceparent_starts_a_new_trace` |
| Trazas | «Cada vuelta de una tarea» | Cada vuelta de una tarea periódica o de un worker empieza su propia traza | `test_each_round_has_its_own_trace` |
| Trazas | «La telemetría» | La app no se configura la telemetría desde el entorno, y las variables OTLP no agregan un exportador | `test_otlp_variables_export_nothing` |
| OpenAPI y clientes | «El `operationId`» | Un solo tag por router y el `operationId` en camelCase | `test_operation_ids` |
| OpenAPI y clientes | «Cada operación» | Cada operación declara sus errores solo como problem+json, con el esquema de su problema, y el 422 con el de `validation` | `test_errors_are_problems` |
| Esquemas | «`extra="forbid"` en el esquema» | `Problem`, `ValidationProblem` y `FieldError` sin `additionalProperties: false` | `test_problems_let_extensions_through` |
| Esquemas | «`json_schema_serialization_defaults_required=True`» | El OpenAPI de una respuesta declara requerido cada campo de su esquema | `test_response_fields_are_required` |
| Permisos | «El servidor comprueba» | Cada ruta de `routers/` declara quién la llama, y el router de `/api` responde 404 a la que no lo declara | `test_routes_declare_access` y `test_undeclared_route_is_not_found` |
| Permisos | «Un `PUT` que crea» | Un `PUT` con el id de un recurso de otra cuenta responde 404 y no lo cambia | `test_the_id_of_a_passkey_of_another_account_is_a_404` |
| OpenAPI y clientes | «El OpenAPI se exporta» | `server/openapi.json` coincide con la app | `test_openapi_file_is_current` |
| Migraciones | «Todo cambio de un modelo» | Un cambio de modelo que la autogeneración detecta, también de un `server_default`, sin su migración | `uv run alembic check` después de las migraciones, en el job `server` de CI |
| Pruebas | «La base de prueba» | La base de prueba con las migraciones | `uv run python -m app.tasks migrate` antes de pytest en el job `server` de CI |
| Pruebas | «Las migraciones» | Las migraciones de prueba como el dueño, y las pruebas con los permisos del servidor | `python -m app.tasks migrate` con la credencial del dueño en el job `server` de CI, y `run_as_server` de `tests/conftest.py` |
| Seeders | «Cada módulo trae» | Que los seeders corren por módulo y por nombre, y solo las funciones `seed_` asíncronas del módulo | `test_seeders_run_by_module_and_name` |
| Seeders | «Un seeder es idempotente», «`mock_data/` corre» | Que un seeder que falla deshace las migraciones, que cada despliegue corre los seeders, y que `mock_data/` corre solo en desarrollo | [scripts/infra/deploy.sh](../scripts/infra/deploy.sh) de Canone, como dice [despliegue.md](despliegue.md#cumplimiento), sobre el `database.py` que se copia sin editar |
| Seeders | «Los datos de ejemplo cruzan» | Que los datos de ejemplo corren con el alcance de la plataforma | `test_example_data_reaches_every_tenant` |
| Tareas | «Una vuelta de un worker» | Una vuelta de un worker que falla va al log, y el worker sigue con la siguiente | `test_worker_runs_after_a_failed_round` |
| Tareas | «Un worker que recibe» | Un worker que recibe `SIGTERM` termina la vuelta que corre y sale, sin empezar otra | `test_worker_ends_its_round_on_sigterm` |
| Pruebas | «Una prueba llama» | Las pruebas nunca llaman a la app con `TestClient` | ruff `TID251` con `fastapi.testclient` y `starlette.testclient` en `banned-api` |
| Registro de eventos | «El rol de la app», «La retención», «La purga es una tarea» | El rol de la app no cambia ni borra `event_log`, y la purga respeta la retención | `test_server_cannot_change_events` y `test_purge_deletes_only_expired_events` |
| Registro de eventos | «Solo el rol de la app» | Solo el rol de la app y el dueño leen `event_log` | `test_only_the_server_and_owner_read_events` |
| Salud | «La ruta exige» | `GET /api/health/events` y `GET /api/health/event-log` exigen el token | `test_events_need_the_token` |
| Salud | «Un token equivocado» | Un token equivocado deja `authn_login_fail`, de nivel `warn` | `test_wrong_token_is_an_event` |
| Salud | «`GET /api/health`» | `GET /api/health` responde 204, o 503 si la base o Valkey no contestan | `test_health_answers_with_its_dependencies`, `test_health_needs_the_database` y `test_health_needs_valkey` |
| Salud | «La misma ruta responde `lastEventAt`» | `GET /api/health/events` dice el último evento de cualquier nivel | `test_events_tell_the_last_event` |
| Salud | «La misma ruta responde `diskFreeBytes`» | `GET /api/health/events` dice el disco de su carpeta | `test_events_tell_the_disk` |
| Salud | «`event_log` tiene» | `GET /api/health/event-log` no responde una fila mientras siga abierta una transacción anterior | `test_event_log_waits_for_an_open_transaction` |
| Registro de eventos | «Se registran el fallo de validación» | Un 422 deja su evento: `input_validation_fail`, `input_validation_discrete_fail` o `malicious_extraneous` | `test_validation_error_is_an_event` |
| Registro de eventos | «Se registran el arranque» | El arranque y la parada dejan su evento | `test_lifespan_logs_start_and_stop` |
| Registro de eventos | «Un dato de un evento» | Una dirección malformada se omite y se nombra en `details` | `test_malformed_address_is_left_out` |
| Registro de eventos | «Un valor que llega» | El log de la app no tiene retornos de carro ni saltos de línea de un valor | `test_log_lines_have_no_line_breaks` |
| Archivos | «Pillow decodifica», «Toda imagen se vuelve», «Antes de volver» | Pillow vuelve a codificar la imagen derecha y sin metadatos, solo en los formatos de la lista y bajo su límite de píxeles | `test_reencode_turns_the_image_and_drops_the_metadata`, `test_reencode_rejects_a_format_off_the_list` y `test_reencode_rejects_an_image_past_the_pixel_limit` |
| Archivos | «Una imagen que se muestra» | Cada tamaño de una imagen es un WebP derecho y sin metadatos, con su lado mayor, en la carpeta de su fila, y el barrido borra la carpeta sin fila | `test_sizes_keep_the_ratio_turn_the_image_and_drop_the_metadata`, `test_sizes_reject_a_format_off_the_list` y `test_sweep_deletes_only_old_files_without_row` |
| Archivos | «Una subida que pasa» | Una subida que pasa el tamaño máximo responde 413 | `test_read_rejects_a_file_past_the_limit` |
| Archivos | «Un archivo se responde» | Un archivo se responde como `attachment`, y de tipo desconocido como `application/octet-stream` | `test_download_is_an_attachment` |
| Envíos al exterior | «Un push de una petición» | Un push sale después del commit, también el de un `KeptError`, y una petición que se deshace no envía nada | `test_messages_go_after_the_commit` |
| Push | «El log de un push» | Un push que falla va al log y no cambia la respuesta | `test_failed_delivery_does_not_fail_the_request` |
| Correo y SMS | «El servidor guarda en Valkey» | Un correo o un SMS sale con el id que guarda su estado, `queued` | `test_a_sent_sms_is_queued_with_the_id_equipaggio_gets` |
| Correo y SMS | «Un correo o un SMS» | Un correo o un SMS que Equipaggio rechaza responde 503 de tipo `message-not-sent`, el log dice por qué y no queda estado | `test_a_message_equipaggio_refuses_is_a_503_and_keeps_nothing` y `test_code_that_does_not_reach_equipaggio_is_a_503` |
| Correo y SMS | «El servidor guarda en Valkey» | El webhook guarda cómo terminó el mensaje, y un `sent` tardío no lo cambia | `test_webhook_keeps_how_the_message_ended` |
| Correo y SMS | «El servidor guarda el `webhook-id`» | Un webhook repetido responde 204 sin repetir su efecto | `test_repeated_webhook_does_not_repeat_its_effect` |
| Correo y SMS | «Un correo que llega» | Un `email.received` baja el mensaje una vez y se lo pasa a `received_mail.py`, y uno repetido no repite su efecto | `test_an_email_that_came_is_taken_with_its_message` |
| Correo y SMS | «Un webhook con un `webhook-timestamp`», «El servidor acepta» | Un webhook con otra llave, otro cuerpo o una hora a más de 5 minutos responde 401 | `test_webhook_without_a_right_signature_or_in_time_is_a_401` |
| Correo y SMS | «La petición que manda», «El webhook de Equipaggio» | Un webhook de un mensaje que ya no está responde 204 y va al log; su estado responde 404 | `test_webhook_of_a_message_gone_is_logged` |
| Correo y SMS | «El correo sale», «Cómo sale un correo» | El correo y el SMS de la plantilla van por `PUT` a un id nuevo de la API de Equipaggio, con la clave del cliente | `test_email_goes_to_the_api_of_equipaggio` y `test_sms_goes_to_the_api_of_equipaggio`, de `test_transport.py`, que cada repositorio escribe para su transporte |
| Correo y SMS | «El servidor recibe», «Un correo que llega» | Una dirección se registra y se suelta en la API de Equipaggio, y un correo recibido se baja entero, con la clave del cliente | `test_an_address_is_registered_and_released` y `test_a_received_email_is_fetched_whole`, de `test_transport.py` |
| Límite de tasa | «Cada límite es una ventana», «Todo 429 lleva `Retry-After`», «Una petición», «El `detail` de un 429» | Una petición que pasa su límite responde 429 con `Retry-After`, el `detail` del límite y el evento `excess_rate_limit_exceeded`, en una ventana deslizante | `test_email_gets_one_code_a_minute_and_five_an_hour` |
| Idiomas | «El servidor guarda» | La cuenta guarda el idioma de `Accept-Language` al entrar | `test_sign_in_keeps_the_language_of_the_account` |
| WebSocket | «Cada proceso» | Un mensaje para un usuario llega a cada conexión suya, y a ninguna de otro | `test_message_reaches_each_connection_of_the_account` |
| WebSocket | «Un mensaje para un usuario» | El cierre de una sesión se publica después del commit | `test_close_goes_after_the_commit` |
| WebSocket | «Un proceso que pierde» | Un proceso que pierde su suscripción a Valkey cierra sus conexiones con 1012, y una conexión en silencio no la pierde | `test_lost_subscription_is_1012`, `test_lost_subscription_starts_over_with_a_stuck_connection` y `test_silent_connection_stays` |
| WebSocket | «Una conexión no usa» | Una conexión no ocupa una conexión del pool entre lecturas | `test_connection_holds_no_transaction` |
| WebSocket | «Un usuario tiene», «La conexión número», «Cada conexión» | Un usuario tiene a lo sumo 10 conexiones, la número 11 responde 429 con `Retry-After` de 30 segundos, y el lugar que no se renueva se libera | `test_eleventh_connection_is_a_429` |
| WebSocket | «Cada conexión» | El lugar de una conexión vence a los 60 segundos y se renueva cada 30 | `test_connection_renews_its_place` |
| WebSocket | «Una conexión guarda» | Una conexión que dejó de leer guarda su lugar hasta que termina su TCP | `test_stuck_connection_keeps_its_place` |
| WebSocket | «Una conexión tiene» | Una conexión con más de 100 mensajes por enviar se cierra con 1013 | `test_connection_with_a_hundred_to_send_is_1013` |
| WebSocket | «Un usuario manda» | Un usuario manda a lo sumo 100 mensajes por minuto, y la conexión que se pasa se cierra con 1008 | `test_message_past_the_hundred_is_1008` |
| WebSocket | «Un mensaje binario» | Un mensaje binario cierra la conexión con 1003 | `test_binary_message_is_1003` |
| WebSocket | «Un mensaje que no se acepta» | Un mensaje que no se acepta deja el evento del cuerpo de una petición | `test_message_that_is_not_taken_is_an_error` |
| WebSocket | «La lectura de cada mensaje» | Un mensaje que falla no tumba la app | `test_message_that_fails_is_a_500_and_the_app_goes_on` |
| Push | «El repositorio» | Un servicio de push que el producto no declara en `PUSH` no tiene rutas ni recibe envíos | `test_service_the_product_does_not_use_has_no_routes` y `test_push_goes_only_through_the_services_of_the_product` |
| Push | «La clave pública» | La clave pública de VAPID sale de `vapid_key` | `test_key_is_the_public_one_of_vapid` |
| Idiomas | «El servidor guarda» | El FID y la suscripción guardan el idioma de `Accept-Language` | `test_app_registers_its_fid` y `test_web_registers_its_subscription` |
| Push | «El servidor envía» | FCM recibe los mensajes de a 500, con el FID en `fid` | `test_fcm_takes_500_messages_at_once` y `test_fcm_message_names_its_channel_its_route_and_its_expiry` |
| Push | «El `tag` de un aviso» | El `tag` de un aviso va en `tag` de Android, en `apns-collapse-id` y en el mensaje declarativo; sin `tag`, en ninguno | `test_tag_replaces_the_push_still_shown` |
| Push | «El token de Google» | El token de Google se renueva solo antes de enviar y en un hilo, con el alcance `firebase.messaging` | `test_token_of_google_is_renewed_in_a_thread`, `test_token_of_google_stays_while_it_sends` y `test_token_of_google_is_only_for_fcm` |
| Push | «Un FID al que FCM», «Una suscripción web que responde 410», «Una suscripción web que responde 404» | Un FID que responde `UNREGISTERED` y una suscripción que responde 404 o 410 se borran, si nadie los registró de nuevo | `test_device_that_no_longer_receives_is_deleted` y `test_device_that_registered_again_meanwhile_stays` |
| Push | «Los push de un aviso» | Los push salen a la vez y esperan a lo sumo 5 segundos | `test_pushes_go_at_once_and_wait_a_little` y `test_push_waits_5_seconds` |
| Push | «El log de un push» | El log de un push que falla no lleva el FID, el endpoint ni las claves, y el fallo no tumba la petición | `test_push_that_fails_goes_to_the_log_and_the_device_stays` y `test_push_that_breaks_does_not_fail_the_request` |
| Push | «El endpoint de una suscripción» | Un endpoint solo lleva a direcciones globales | `test_endpoint_does_not_reach_the_machine` y `test_only_a_global_address_is_public` |
| Push | «El endpoint de una suscripción» | El envío de un Web Push no sigue una redirección, no lee el cuerpo ni guarda cookies | `test_redirection_is_not_followed_and_the_body_is_not_read` |
| Push | «El servidor cifra» | Los Web Push salen por una sola `ClientSession`, que se cierra con el proceso | `test_client_opens_one_session_and_closes_it` y `test_lifespan_and_tasks_close_the_client` |
| Push | «Una suscripción web se rechaza con 422 si `p256dh`» | Una suscripción se rechaza con 422 si su endpoint no es `https`, `p256dh` no es un punto de P-256 o `auth` no mide 16 bytes | `test_subscription_that_is_none_is_a_422` |
| Push | «El TTL de un aviso» | El TTL de un aviso es de 28 días | `test_notice_reaches_every_device` |
