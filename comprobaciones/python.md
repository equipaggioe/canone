# Comprobaciones de Python

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `uv version <versión> --no-sync` cambia la versión del proyecto sin tocar nada más | Cambia `[project].version` en `pyproject.toml` y la línea `version` del paquete del proyecto en `uv.lock`, y nada más; con `--offline` no necesita red | uv 0.13.10 | Windows | 2026-12-16 | A mano |
| Un `StrEnum` y un `(str, Enum)` se comportan igual | Con Pydantic, `json.dumps` y la comparación con una cadena, sí. En `str()` y en un f-string, no: con `(str, Enum)`, `f"{Status.ACTIVE}"` da `"Status.ACTIVE"`; con `StrEnum`, `"active"` | Python 3.13 | Sin anotar | 2026-09-23 | A mano |
| `gettext` de Python lee un `.po` | No: `gettext.translation` falla con «No translation file found». Después de `pybabel compile -d src/locales -D pieza`, traduce | Python 3.13; Babel 2.18.0 | Sin anotar | 2026-11-16 | A mano |
| `uv export --locked --no-dev --no-emit-project --no-hashes` sirve como archivo de restricciones de pip | Sí: no escribe extras, y pip lo acepta. Con una ruta local en las restricciones, pip falla con `Invalid requirement: './paquete'`; `--no-emit-local` la saca | uv 0.13.9 | Linux | 2026-11-17 | A mano |
| Un `ruff.toml` anidado con `extend` le agrega su `banned-api` al de `pyproject.toml` | No: lo reemplaza entero, y uno que solo nombraba `PySide6.QtWidgets` dejaba pasar httpx. Hereda lo demás, como `ban-relative-imports` y `per-file-ignores` | ruff 0.17.5 | Sin anotar | 2026-11-18 | A mano |
| `E501` y `W505` marcan una línea larga que termina en una URL | No. `W505` tampoco marca un comentario en línea | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `UP009` marca `# -*- coding: latin-1 -*-` | No. Un archivo que no es UTF-8 da `E902` | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `E721`, `D403`, `UP006`, `UP035`, `UP040`, `N999` y `DTZ` marcan todo lo que su nombre sugiere | No: `E721` acepta `type(x) is int`; `D403` solo mira funciones; `UP006` y `UP035` no marcan `typing.Mapping` usado como atributo; `UP040` no marca `Bare = list[int]`; `N999` no marca una carpeta de paquete en CapWords; `DTZ` no marca `replace(tzinfo=None)` | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `RET501` marca `return None` en una función que solo devuelve `None` | Sí | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `D` con `convention = "pep257"` activa solo reglas de PEP 257 | No: activa también `D412` y `D414`, reglas de secciones que PEP 257 no tiene | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Qué marcan `W191`, `E101`, `E701` a `E703`, `W291` y `W293` que `ruff format --check` no haga fallar | `ruff format --check` ya falla con un tabulador, una sentencia compuesta y un punto y coma, y `W191`, `E101` y `E701` a `E703` no marcan nada más. `W291` y `W293` marcan además espacios dentro de una cadena, que el formateador no toca | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Un `pytest.toml`, `.pytest.toml`, `pytest.ini` o `.pytest.ini` cambia la configuración de `pyproject.toml` | Sí: aunque solo tenga `[pytest]`, le gana a `pyproject.toml` y apaga `strict = true`. `tox.ini` y `setup.cfg`, no | pytest 9.2.0 | Linux y Windows | 2026-11-19 | A mano |
| `S602` y `S605` marcan todo lo que corre una shell | Marcan `subprocess` con `shell=True`, `os.system` y `os.popen`; no marcan `asyncio.create_subprocess_shell` | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Pyrefly falla con una llamada a algo `@deprecated` | No: oculta los avisos y sale con 0 | Pyrefly 1.4.1 | Linux y Windows | 2026-11-19 | A mano |
| `UP031` y `UP032` marcan todo formato con `%` o con `format()` | No marcan el `%s` de logging, ni un `format()` con `**` o con un argumento entre corchetes | ruff 0.17.5; Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Una carpeta sin `__init__.py` se importa | Sí, como paquete de espacio de nombres | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Una tarea de asyncio sin referencia sigue viva | No: la borra `gc` | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Comparar un `datetime` naive con uno aware | Lanza `TypeError` | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `tempfile.mktemp` crea el archivo | No: solo da el nombre | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| `logging.config.listen` ejecuta lo que recibe | Sí: ejecutó un `os.makedirs` que recibió | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| Las salidas de `random` predicen las siguientes | Sí: 624 salidas predicen las siguientes | Python 3.13 | Linux y Windows | 2026-11-19 | A mano |
| deptry marca un `psycopg` declarado y sin usar | Sí, con `DEP002` | deptry 0.25.1 | Windows | 2026-11-20 | A mano |
| pytest corre con pytest-asyncio junto al plugin de AnyIO y `filterwarnings = ["error"]` | No: se detiene con un `INTERNALERROR`, porque el aviso de configuración de pytest-asyncio se vuelve error. deptry no marca un pytest-asyncio del grupo de desarrollo, pero `uv sync` lo instala | pytest-asyncio 1.5.0; pytest 9.2.0; deptry 0.25.1 | Windows | 2026-11-20 | A mano |
| Un proceso de Python sin handler de `SIGTERM` corre su `finally` al recibirlo | No: sale con 143 y no corre el `finally` | Python 3.13; Debian 13 | Linux | 2026-11-27 | A mano |
