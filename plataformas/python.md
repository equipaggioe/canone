# Python

Lo común a toda pieza en Python. Lo propio de cada una va en su página y se suma a esto.

## Proyecto

Estándar: las [*Good Integration Practices*](../fuentes/pytest/goodpractices.rst) de pytest.

- `requires-python` fija con `==` la serie de Python de [stack.md](../stack.md#python), y uv usa solo el Python del sistema, con `python-preference = "only-system"`.
- uv es la misma versión en toda pieza, en el CI, en la máquina de quien desarrolla y en el servidor: `required-version` en `[tool.uv]`, con `==` y la versión de [stack.md](../stack.md#python). El CI la instala con `setup-uv` y `version-file`.
- El bloqueo es `uv.lock`, en git, y se instala con `uv sync --locked`.
- El backend de construcción es `uv_build`.
- `pyproject.toml` declara con `==` la versión que fija [stack.md](../stack.md): así `uv lock` no resuelve otra, y una versión nueva entra solo cuando se adopta ([stack.md](../stack.md#versiones)). `uv.lock` fija la exacta de las demás.
- Las dependencias y la configuración de pytest van en el `pyproject.toml` de la pieza: no hay `requirements.txt`, `pytest.ini`, `.pytest.ini`, `pytest.toml` ni `.pytest.toml`, que le ganan a `pyproject.toml` aunque estén vacíos. [pytest 9.2.0](https://raw.githubusercontent.com/pytest-dev/pytest/9.2.0/doc/en/reference/customize.rst)
- El paquete se llama `app` en toda pieza, con `module-name = "app"` en `[tool.uv.build-backend]`. Un paquete de `packages/` se llama como su carpeta, como `chain` en `packages/chain/`: se instala junto a la pieza que lo importa, y dos paquetes `app` en un mismo entorno chocan.
- uv crea el entorno virtual `.venv` de la pieza, instala en él, bloquea y ejecuta.
- Ninguna dependencia bloqueada tiene una vulnerabilidad conocida.
- Una vulnerabilidad se ignora solo por su identificador, con `--ignore-vuln`.
- CI corre `deptry`, que falla con un paquete que `src/` importa sin declararlo en `dependencies`, o con una dependencia que no se usa ([stack.md](../stack.md#qué-entra)).
- Las pruebas van en `tests/`, fuera del código ([Good Integration Practices, *Choosing a test layout*](../fuentes/pytest/goodpractices.rst)).
- La pieza, sus dependencias y pytest se instalan en un entorno virtual ([Good Integration Practices, *Install package in a virtual environment*](../fuentes/pytest/goodpractices.rst)).
- Las herramientas de desarrollo van en el grupo `dev` de `[dependency-groups]` ([Good Integration Practices, *Install package in a virtual environment*](../fuentes/pytest/goodpractices.rst)).
- El código va en el layout `src` ([Good Integration Practices, *Choosing a test layout*](../fuentes/pytest/goodpractices.rst)).

```text
<pieza>/
  .gitignore
  pyproject.toml
  uv.lock
  src/app/
    __init__.py
  tests/
    __init__.py
    test_<módulo>.py
```

Plantilla: el `pyproject.toml` de cada pieza, en [plantilla/server/](../plantilla/server/), [plantilla/qt/](../plantilla/qt/) y [plantilla/flet/](../plantilla/flet/), [plantilla/python/.gitignore](../plantilla/python/.gitignore) y los jobs de Python de [plantilla/.github/workflows/ci.yml](../plantilla/.github/workflows/ci.yml). Cada uno lleva la configuración de esta página más la de su plataforma.

## Estilo

Estándar: [PEP 8](../fuentes/python/pep-0008.rst).

- El código se formatea con `ruff format`.
- El código cumple las reglas `F` de ruff.
- La pertenencia se niega con `x not in y`, no con `not x in y`, y ninguna cadena lleva una secuencia de escape inválida.
- Un archivo de código es UTF-8 y no declara su codificación.
- Una cadena literal con valores se arma con una f-string, no con `%` ni con `format()`. Un mensaje de logging sigue [Logging](#logging).
- El código cumple *Maximum Line Length*, con líneas de hasta 99 caracteres, y comentarios y docstrings de hasta 72 ([PEP 8, *Maximum Line Length*](../fuentes/python/pep-0008.rst)).
- El código cumple *String Quotes*, con comillas dobles ([PEP 8, *String Quotes*](../fuentes/python/pep-0008.rst)).
- El código cumple *Should a Line Break Before or After a Binary Operator?*: la línea se parte antes del operador ([PEP 8, *Should a Line Break Before or After a Binary Operator?*](../fuentes/python/pep-0008.rst)).
- El código cumple *Indentation* ([PEP 8, *Indentation*](../fuentes/python/pep-0008.rst)).
- El código cumple *Tabs or Spaces?* ([PEP 8, *Tabs or Spaces?*](../fuentes/python/pep-0008.rst)).
- El código cumple *Blank Lines* ([PEP 8, *Blank Lines*](../fuentes/python/pep-0008.rst)).
- El código cumple *Whitespace in Expressions and Statements*, salvo los espacios según la prioridad de los operadores: quedan como los deja `ruff format` ([PEP 8, *Whitespace in Expressions and Statements*](../fuentes/python/pep-0008.rst)).
- El código cumple *When to Use Trailing Commas* ([PEP 8, *When to Use Trailing Commas*](../fuentes/python/pep-0008.rst)).
- El código cumple *Variable Annotations* ([PEP 8, *Variable Annotations*](../fuentes/python/pep-0008.rst)).
- Una comparación con `None` usa `is` o `is not`, y un valor que puede ser `None` se compara así, no por su valor de verdad ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- La identidad se niega con `x is not y`, no con `not x is y` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un booleano no se compara con `True` ni con `False`, ni con `==` ni con `is` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un tipo se comprueba con `isinstance()`, no comparando tipos ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Una secuencia vacía se reconoce por su valor de verdad, no con `len()` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un prefijo o un sufijo se comprueba con `startswith()` o `endswith()`, no cortando la cadena ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Ningún literal de cadena depende de espacios al final ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Una clase que define un orden implementa las seis comparaciones, o las completa con `functools.total_ordering` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Una función se define con `def`, nunca asignando una `lambda` a un nombre ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Si un `return` de una función devuelve un valor, todos lo hacen: el que no devuelve nada dice `return None`, y la función termina con un `return` si su final se alcanza. Si ninguno devuelve un valor, ninguno dice `return None` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un recurso que usa una sola sección del código se libera con `with`, o con `try` y `finally` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un administrador de contexto que hace algo más que tomar y liberar un recurso se obtiene de una función o un método que lo dice, como `conn.begin_transaction()` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).

## Comentarios

Estándares: [PEP 8](../fuentes/python/pep-0008.rst) y [PEP 257](../fuentes/python/pep-0257.rst).

- Un docstring es prosa que resume qué hace o qué es su objeto: no lista lo que exporta un módulo ni lo que tiene una clase, y nombra un argumento solo cuando la firma no basta. La firma ya da el nombre, el tipo y el valor por defecto.
- Un docstring no está vacío y empieza con mayúscula, y una función con `@overload` no lleva docstring.
- Los docstrings cumplen *What is a Docstring?*, y todo módulo lleva el suyo, también el `__init__.py` de cada paquete: así se comprueba en cada archivo, sin excepciones ([PEP 257, *What is a Docstring?*](../fuentes/python/pep-0257.rst)).
- Los docstrings cumplen *One-line Docstrings*, salvo decir la naturaleza del valor de retorno: la anotación ya la da ([PEP 257, *One-line Docstrings*](../fuentes/python/pep-0257.rst)).
- Los docstrings cumplen la forma de *Multi-line Docstrings*: la línea de resumen, la línea en blanco, la sangría y las comillas de cierre ([PEP 257, *Multi-line Docstrings*](../fuentes/python/pep-0257.rst)).
- Un método no público sin docstring lleva, después de la línea `def`, un comentario que dice qué hace ([PEP 8, *Documentation Strings*](../fuentes/python/pep-0008.rst)).
- Ningún comentario contradice el código: se actualiza cuando cambia el código que describe ([PEP 8, *Comments*](../fuentes/python/pep-0008.rst)).
- Un comentario es claro y se escribe en oraciones completas, cada una terminada en punto. Empieza con mayúscula, salvo que su primera palabra sea un identificador en minúscula ([PEP 8, *Comments*](../fuentes/python/pep-0008.rst)).
- Un comentario de bloque tiene la sangría del código que sigue, cada una de sus líneas empieza con `# `, y sus párrafos se separan con una línea que solo tiene `#` ([PEP 8, *Block Comments*](../fuentes/python/pep-0008.rst)).
- Los comentarios en línea son pocos y no dicen lo obvio. Van a dos espacios de la sentencia y empiezan con `# ` ([PEP 8, *Inline Comments*](../fuentes/python/pep-0008.rst)).

## Tipos

Estándares: [*Typing Best Practices*](../fuentes/typing/best_practices.rst), [*Modernizing Superseded Typing Features*](../fuentes/typing/modernizing.rst) y [PEP 8](../fuentes/python/pep-0008.rst).

- Pyrefly en modo strict, salvo `missing-override-decorator`.
- Toda función va anotada.
- Un error de tipos se ignora con `# pyrefly: ignore[<código>]`: Pyrefly aplica `# type: ignore` a toda la línea sin mirar el código. [Pyrefly 1.5.0](https://raw.githubusercontent.com/facebook/pyrefly/1.5.0/website/docs/configuration.mdx)
- Todo ignore y todo `# noqa` llevan el código del error.
- El código no usa lo que está marcado con `@deprecated`.
- Lo que el `typing` de Python 3.13 trae no se importa de `typing_extensions`.
- Una función que estrecha un tipo devuelve `TypeIs`, y `TypeGuard` solo cuando las restricciones de `TypeIs` lo impiden: `TypeIs` se comporta como se espera en más casos ([Modernizing, *``typing.TypeGuard``*](../fuentes/typing/modernizing.rst)).
- Las uniones cumplen *Shorthand Syntax* ([Typing Best Practices, *Shorthand Syntax*](../fuentes/typing/best_practices.rst)).
- Los genéricos cumplen *Generics in the ``typing`` Module* ([Modernizing, *Generics in the ``typing`` Module*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *``typing.Text``* ([Modernizing, *``typing.Text``*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *``typing.TypedDict`` Legacy Forms* ([Modernizing, *``typing.TypedDict`` Legacy Forms*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *Type Aliases*: un alias de tipo se declara con `type` ([Modernizing, *Type Aliases*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *User Defined Generics* ([Modernizing, *User Defined Generics*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *``typing.ByteString``* ([Modernizing, *``typing.ByteString``*](../fuentes/typing/modernizing.rst)).
- Las anotaciones cumplen *``typing.Hashable`` and ``typing.Sized``* ([Modernizing, *``typing.Hashable`` and ``typing.Sized``*](../fuentes/typing/modernizing.rst)).
- Una anotación usa la sintaxis de anotaciones, nunca un comentario `# type:` ([Modernizing, *Type Comments*](../fuentes/typing/modernizing.rst)).
- `Never` reemplaza a `NoReturn`, también como retorno ([Modernizing, *``typing.NoReturn``*](../fuentes/typing/modernizing.rst)).
- Un argumento que acepta cualquier valor, y el retorno de un callback que se ignora, se anotan con `object`. `Any` queda para el tipo que el sistema de tipos no expresa o que es incómodo escribir ([Typing Best Practices, *Using ``Any`` and ``object``*](../fuentes/typing/best_practices.rst)).
- Un argumento se anota con un tipo abstracto o un protocolo, como `Mapping`, `Sequence` o `Iterable`, y el retorno de una implementación concreta, con un tipo concreto, como `list` o `dict` ([Typing Best Practices, *Arguments and Return Types*](../fuentes/typing/best_practices.rst)).
- Un retorno no es una unión que obliga a distinguir sus tipos con `isinstance()`: si hace falta, es `Any` o `X | Any` ([Typing Best Practices, *Arguments and Return Types*](../fuentes/typing/best_practices.rst)).
- Se anota `float`, no `int | float`, y `None`, no `Literal[None]` ([Typing Best Practices, *Types*](../fuentes/typing/best_practices.rst)).
- Las anotaciones de una función siguen la sintaxis de PEP 484 ([PEP 8, *Function Annotations*](../fuentes/python/pep-0008.rst)).

## Paquetes

Estándar: [PEP 8](../fuentes/python/pep-0008.rst).

- Todo directorio de código lleva `__init__.py`: sin él, la carpeta se importa igual, como un paquete de espacio de nombres. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/reference/import.rst)
- En cada grupo de imports, los `import` van antes que los `from`, y unos y otros en orden alfabético del módulo.
- Los nombres de un `from` van en orden alfabético: primero las constantes, después las clases y al final lo demás.
- Los nombres de un mismo módulo se importan en un solo `from`.
- Un módulo importa cada submódulo que usa, aunque otro módulo ya lo cargue.
- Los imports son absolutos: una sola forma, y la que da mejores errores ([PEP 8, *Imports*](../fuentes/python/pep-0008.rst)).
- No se importa con `from <módulo> import *`, tampoco para volver a publicar una interfaz: deja sin saber qué nombres hay, y el `__init__.py` de un paquete expone los de sus submódulos nombre por nombre ([PEP 8, *Imports*](../fuentes/python/pep-0008.rst)).
- Cada import va en su propia línea, al principio del archivo, después de los comentarios y el docstring del módulo y antes de sus variables y constantes ([PEP 8, *Imports*](../fuentes/python/pep-0008.rst)).
- Los imports van en tres grupos separados por una línea en blanco: la biblioteca estándar, los de terceros y los de la pieza ([PEP 8, *Imports*](../fuentes/python/pep-0008.rst)).
- Si el nombre de una clase importada choca con un nombre local, se importa su módulo y se usa `módulo.Clase` ([PEP 8, *Imports*](../fuentes/python/pep-0008.rst)).
- `__all__` y los demás dunders de módulo van después del docstring y antes de los imports, salvo los `from __future__` ([PEP 8, *Module Level Dunder Names*](../fuentes/python/pep-0008.rst)).
- Un módulo no toma de otro un nombre que ese otro solo importó, salvo que lo exponga a propósito, como el `__init__.py` de un paquete con los de sus submódulos ([PEP 8, *Public and Internal Interfaces*](../fuentes/python/pep-0008.rst)).

## Nombres

Estándar: [PEP 8](../fuentes/python/pep-0008.rst).

- Toda clase se nombra en CapWords, también la que se usa como una función: un solo estilo para toda clase ([PEP 8, *Class Names*](../fuentes/python/pep-0008.rst)).
- Las funciones, los métodos, los argumentos y las variables se nombran en minúsculas, con guiones bajos entre palabras, sin mixedCase. Solo un método que sobrescribe otro conserva el nombre del original ([PEP 8, *Function and Variable Names*](../fuentes/python/pep-0008.rst), [PEP 8, *Method Names and Instance Variables*](../fuentes/python/pep-0008.rst) y [PEP 8, *Global Variable Names*](../fuentes/python/pep-0008.rst)).
- Los nombres cumplen *Names to Avoid* ([PEP 8, *Names to Avoid*](../fuentes/python/pep-0008.rst)).
- Un paquete tiene un nombre corto, en minúsculas y sin guiones bajos. Un módulo tiene un nombre corto, en minúsculas, con guiones bajos solo si se lee mejor ([PEP 8, *Package and Module Names*](../fuentes/python/pep-0008.rst)).
- Una constante se nombra en mayúsculas, con guiones bajos entre palabras ([PEP 8, *Constants*](../fuentes/python/pep-0008.rst)).
- Una excepción que es un error lleva el sufijo `Error` ([PEP 8, *Exception Names*](../fuentes/python/pep-0008.rst); [PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Una variable de tipo se nombra en CapWords, con un nombre corto como `T`, y con el sufijo `_co` o `_contra` si se declara covariante o contravariante ([PEP 8, *Type Variable Names*](../fuentes/python/pep-0008.rst)).
- En CapWords, un acrónimo va entero en mayúsculas, como `HTTPServerError` ([PEP 8, *Descriptive: Naming Styles*](../fuentes/python/pep-0008.rst)).
- No se inventan nombres con dos guiones bajos al principio y al final ([PEP 8, *Descriptive: Naming Styles*](../fuentes/python/pep-0008.rst)).
- El primer argumento de un método es `self`, y el de un método de clase, `cls` ([PEP 8, *Function and Method Arguments*](../fuentes/python/pep-0008.rst)).
- Un nombre que choca con una palabra reservada lleva un guion bajo al final, como `class_`, y no una abreviatura ([PEP 8, *Function and Method Arguments*](../fuentes/python/pep-0008.rst); [PEP 8, *Designing for Inheritance*](../fuentes/python/pep-0008.rst)).
- Un dato de una clase se expone como atributo, sin métodos para leerlo y escribirlo. Si necesita lógica, pasa a ser una `property`, sin efectos secundarios ni cálculos caros ([PEP 8, *Designing for Inheritance*](../fuentes/python/pep-0008.rst)).

## Archivos de texto

- Los archivos de texto se abren con `encoding="utf-8"`: la codificación por defecto es la del sistema, que en Windows no suele ser UTF-8. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/io.rst)

## Async

Estándares: [*Developing with asyncio*](../fuentes/python/asyncio-dev.rst) y [*Coroutines and tasks*](../fuentes/python/asyncio-task.rst).

- Una corrutina no llama directamente una E/S síncrona: la corre en un executor.
- Las pruebas de CI corren en el modo de desarrollo de Python: activa el modo debug de asyncio y además muestra los `ResourceWarning` ([Developing with asyncio, *Debug Mode*](../fuentes/python/asyncio-dev.rst)).
- Las tareas concurrentes se lanzan con `TaskGroup`, y no con `create_task` ni `gather`, salvo una tarea que tiene que vivir más que la función que la lanza: no pierde tareas ni excepciones, y si una falla, cancela las demás ([Coroutines and tasks, *Creating tasks*](../fuentes/python/asyncio-task.rst); [Coroutines and tasks, *Running tasks concurrently*](../fuentes/python/asyncio-task.rst)).
- Una corrutina que atrapa `CancelledError` lo relanza cuando termina de limpiar, y no llama a `uncancel()`: `TaskGroup` y `asyncio.timeout()` se basan en la cancelación ([Coroutines and tasks, *Task cancellation*](../fuentes/python/asyncio-task.rst); [Coroutines and tasks, *Shielding from cancellation*](../fuentes/python/asyncio-task.rst)).
- Una corrutina hace su limpieza en un `finally` ([Coroutines and tasks, *Task cancellation*](../fuentes/python/asyncio-task.rst)).
- Una tarea creada fuera de un `TaskGroup` guarda su referencia: el bucle de eventos solo guarda una referencia débil, y la tarea puede desaparecer antes de terminar ([Coroutines and tasks, *Creating tasks*](../fuentes/python/asyncio-task.rst); [Coroutines and tasks, *Shielding from cancellation*](../fuentes/python/asyncio-task.rst)).
- `add_done_callback()` se usa solo en código de bajo nivel basado en callbacks, y para que una tarea quite su referencia de la colección que la guarda ([Coroutines and tasks, *Task object*](../fuentes/python/asyncio-task.rst); [Coroutines and tasks, *Creating tasks*](../fuentes/python/asyncio-task.rst)).
- Un plazo se pone con `asyncio.timeout()` o `asyncio.timeout_at()`, no creando un `Timeout` ([Coroutines and tasks, *Timeouts*](../fuentes/python/asyncio-task.rst)).
- Desde otro hilo, el código llega al bucle de eventos solo con `loop.call_soon_threadsafe` o `asyncio.run_coroutine_threadsafe` ([Developing with asyncio, *Concurrency and Multithreading*](../fuentes/python/asyncio-dev.rst)).
- Una corrutina no llama directamente un cálculo largo: lo corre en un executor ([Developing with asyncio, *Running Blocking Code*](../fuentes/python/asyncio-dev.rst)).
- Toda corrutina que se llama se espera con `await` o se lanza como tarea ([Developing with asyncio, *Detect never-awaited coroutines*](../fuentes/python/asyncio-dev.rst)).
- Un generador asíncrono se recorre dentro de `contextlib.aclosing`, o se cierra con `aclose()` ([Developing with asyncio, *Close asynchronous generators explicitly*](../fuentes/python/asyncio-dev.rst)).
- Un generador asíncrono se crea con el bucle de eventos ya en marcha ([Developing with asyncio, *Create asynchronous generators only when the event loop is running*](../fuentes/python/asyncio-dev.rst)).
- Un generador asíncrono no se recorre ni se cierra desde varias tareas a la vez, ni desde varios bucles de eventos ([Developing with asyncio, *Avoid concurrent iteration and closure of the same generator*](../fuentes/python/asyncio-dev.rst)).

## Excepciones

Estándar: [PEP 8](../fuentes/python/pep-0008.rst).

- Un `except` no nombra una excepción que ya atrapa uno anterior del mismo `try`, ni una subclase de otra que nombra.
- Una excepción deriva de `Exception`, no de `BaseException`. La jerarquía distingue lo que necesita saber quien la atrapa, no dónde se lanza ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Una excepción que reemplaza a otra se lanza con `raise X from Y`. Con `raise X from None`, la nueva lleva los datos de la original, como su mensaje ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un `except` nombra las excepciones que atrapa. `except Exception:` atrapa todos los errores del programa, y `except:` solo registra el traceback, o limpia y relanza con `raise` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un error del sistema operativo se atrapa por su clase, como `FileNotFoundError`, y no mirando `errno` ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- El `try` envuelve solo el código que puede lanzar la excepción que se atrapa ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).
- Un `finally` no tiene un `return`, `break` ni `continue` que salga de él: cancela la excepción que está en curso ([PEP 8, *Programming Recommendations*](../fuentes/python/pep-0008.rst)).

## Fechas

- Toda `datetime` es aware y en UTC, y la fecha de hoy sale de una de ellas; la hora local aparece solo al mostrarla: comparar una naive con una aware lanza `TypeError`, y una naive se toma como hora local. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/datetime.rst)

## Logging

- Toda salida pasa por logging.
- Los mensajes pasan sus valores como argumentos `%s`: el mensaje se arma solo si el nivel está activo. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/howto/logging.rst)

## Rutas

- Una ruta se maneja con `pathlib`: ni con `os.path`, ni con las funciones de `os` y `glob` que reciben una ruta, ni con `open()`.

## Seguridad

Estándar: [RFC 9110](../fuentes/rfc/rfc9110.txt).

- Un archivo temporal se crea con `tempfile.mkstemp` o `NamedTemporaryFile`, nunca con `mktemp`: entre elegir el nombre y abrirlo, otro proceso puede crear el archivo. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/tempfile.rst)
- MD5 y SHA-1 se usan solo con `usedforsecurity=False`: tienen colisiones conocidas. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/hashlib.rst)
- No se usa `logging.config.listen`: ejecuta la configuración que recibe. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/logging.config.rst)
- Un código, un challenge, un token, una clave o cualquier otro valor que protege algo sale de `secrets`, nunca de `random`: la secuencia de `random` se puede predecir. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/random.rst)
- Un proceso se lanza con una lista de argumentos, sin shell: con un shell, un argumento puede ejecutar otro comando. [Python 3.13](https://raw.githubusercontent.com/python/cpython/3.13/Doc/library/subprocess.rst)
- Una conexión TLS usa el contexto de `ssl.create_default_context()`, sin desactivar la verificación ni bajar la versión mínima del protocolo.
- Un certificado que no vale para el host de la URI termina la conexión con un error: seguir deja la conexión expuesta a un ataque ([RFC 9110 §4.3.4](../fuentes/rfc/rfc9110.txt)).
- El cliente verifica que el certificado valga para el host de la URI, y un certificado que no vale va al log ([RFC 9110 §4.3.4](../fuentes/rfc/rfc9110.txt)).

## Pruebas

Estándar: las [*Good Integration Practices*](../fuentes/pytest/goodpractices.rst) de pytest.

- Las pruebas se escriben con pytest.
- Cada módulo de pruebas se llama `test_<módulo>.py`.
- Un aviso hace fallar la prueba en que aparece. Solo se ignora el aviso de un tercero, por su clase y su módulo, y la página de la pieza lo escribe.
- Las pruebas cumplen las reglas `PT` de ruff, la versión de flake8-pytest-style que trae ruff: detecta los usos incorrectos de pytest ([Good Integration Practices, *Checking with flake8-pytest-style*](../fuentes/pytest/goodpractices.rst)).
- pytest importa las pruebas con `--import-mode=importlib` ([Good Integration Practices, *Choosing a test layout*](../fuentes/pytest/goodpractices.rst)).
- pytest corre en modo estricto, con `strict = true`, y su versión queda bloqueada en `uv.lock` ([Good Integration Practices, *Using pytest's strict mode*](../fuentes/pytest/goodpractices.rst)).

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «`requires-python` fija» | El Python de [stack.md](../stack.md#python), y solo el del sistema | `requires-python` y uv con `python-preference = "only-system"` |
| Proyecto | «uv es la misma» | La misma versión de uv en toda pieza | uv con `required-version`, y [scripts/verificar.py](../scripts/verificar.py), que comprueba que cada `pyproject.toml` la declare |
| Proyecto | «`pyproject.toml` declara» | Las versiones de [stack.md](../stack.md), declaradas con `==` | [scripts/verificar.py](../scripts/verificar.py) |
| Proyecto | «El bloqueo es `uv.lock`» | El bloqueo | `uv sync --locked` en CI |
| Proyecto | «Las dependencias» | Sin `requirements.txt`, `pytest.ini`, `.pytest.ini`, `pytest.toml` ni `.pytest.toml` en una pieza | [scripts/verificar.py](../scripts/verificar.py) |
| Proyecto | «Ninguna dependencia» | Vulnerabilidades | pip-audit |
| Proyecto | «CI corre `deptry`» | Imports declarados y dependencias usadas | deptry |
| Estilo | «El código se formatea», «la línea se parte», «El código cumple *Indentation*», «El código cumple *Blank Lines*», «El código cumple *When to Use Trailing Commas*» | El formato, *Should a Line Break Before or After a Binary Operator?*, *Indentation*, *Blank Lines* y *When to Use Trailing Commas* | `ruff format --check` |
| Estilo | «El código cumple *Maximum Line Length*» | *Maximum Line Length*, salvo en una línea que termina en una URL y en el límite de 72 de un comentario en línea | `ruff format`, y ruff `E501` y `W505` con `line-length = 99` y `max-doc-length = 72` |
| Estilo | «El código cumple *String Quotes*» | *String Quotes* | `ruff format` |
| Estilo | «El código cumple *Tabs or Spaces?*» | *Tabs or Spaces?* | `ruff format` |
| Estilo | «El código cumple *Whitespace in Expressions and Statements*» | *Whitespace in Expressions and Statements* | `ruff format`, y ruff `W291` y `W293` |
| Estilo | «El código cumple *Variable Annotations*» | *Variable Annotations* | `ruff format` |
| Estilo | «El código cumple las reglas» | Reglas `F` | ruff `F` |
| Estilo | «La pertenencia» | `not in` y las secuencias de escape | ruff `E713` y `W605` |
| Estilo | «Un archivo de código» | UTF-8, sin declarar UTF-8 | ruff `E902` y `UP009` |
| Estilo | «Una cadena literal» | f-strings: sin `%` en una cadena literal, ni un `format()` que ruff puede convertir | ruff `UP031` y `UP032` |
| Estilo | «Una comparación» | Comparaciones con `None` | ruff `E711` |
| Estilo | «La identidad» | `is not` | ruff `E714` |
| Estilo | «Un booleano no se compara» | Booleanos comparados con `==` | ruff `E712` |
| Estilo | «Un tipo se comprueba» | Tipos comparados con `==` | ruff `E721` |
| Estilo | «Una función se define» | `def` en vez de `lambda` | ruff `E731` |
| Estilo | «Si un `return`» | Los `return` de una función | ruff `RET501`, `RET502` y `RET503` |
| Comentarios | «Los docstrings cumplen *What is a Docstring?*», «Los docstrings cumplen *One-line Docstrings*», «Los docstrings cumplen la forma» | *What is a Docstring?*, *One-line Docstrings* y la forma de *Multi-line Docstrings* | ruff `D` con `convention = "pep257"`, sin `D412` ni `D414` |
| Comentarios | «Un docstring no está» | Docstring no vacío, el de una función con mayúscula, y ninguno en `@overload` | ruff `D419`, `D403` y `D418` |
| Comentarios | «Los comentarios» | El `# ` y los dos espacios de los comentarios | `ruff format` |
| Tipos | «Pyrefly en modo» | Pyrefly en modo strict | `preset = "strict"` y `missing-override-decorator = false` |
| Tipos | «Toda función» | Toda función anotada | Pyrefly con `preset = "strict"` y `unannotated-return = "error"` |
| Tipos | «Un error de tipos» | `# pyrefly: ignore` | Pyrefly con `enabled-ignores = ["pyrefly"]` |
| Tipos | «Todo ignore y todo» | `# noqa` con código | ruff `PGH004` |
| Tipos | «El código no usa» | Sin lo marcado con `@deprecated` | Pyrefly con `deprecated = "error"` |
| Paquetes | «Un módulo importa» | Cada submódulo que se usa, importado | Pyrefly con `implicit-import = "error"` |
| Excepciones | «Un `except` no nombra» | Ningún `except` que nunca se alcanza | Pyrefly con `unreachable-except-clause = "error"` |
| Tipos | «Lo que el `typing`» | Sin `typing_extensions` para lo que trae `typing` | ruff `UP035` con `target-version = "py313"` |
| Tipos | «Las uniones cumplen» | Las uniones | ruff `UP007`, `UP045` y `RUF036` |
| Tipos | «Los genéricos» | Los genéricos, salvo un alias de `collections.abc` escrito como `typing.<Nombre>` | ruff `UP006` y `UP035` |
| Tipos | «Las anotaciones cumplen *``typing.Text``*» | *``typing.Text``* | ruff `UP019` |
| Tipos | «Las anotaciones cumplen *``typing.TypedDict`` Legacy Forms*» | *``typing.TypedDict`` Legacy Forms* | ruff `UP013` |
| Tipos | «Las anotaciones cumplen *Type Aliases*» | *Type Aliases*, en un alias anotado con `TypeAlias` | ruff `UP040` |
| Tipos | «Las anotaciones cumplen *User Defined Generics*» | *User Defined Generics* | ruff `UP046` |
| Tipos | «Las anotaciones cumplen *``typing.ByteString``*» | *``typing.ByteString``* | ruff `PYI057` |
| Tipos | «Las anotaciones cumplen *``typing.Hashable`` and ``typing.Sized``*» | *``typing.Hashable`` and ``typing.Sized``* | ruff `UP035` |
| Tipos | «`Never` reemplaza» | `Never` en los argumentos | ruff `PYI050` |
| Tipos | «Se anota `float`» | `None` y no `Literal[None]` | ruff `PYI061` |
| Paquetes | «Todo directorio» | `__init__.py` | ruff `INP` |
| Paquetes | «Los imports son absolutos» | Imports absolutos | ruff `TID252` con `ban-relative-imports = "all"` |
| Paquetes | «No se importa» | Sin `import *` | ruff `F403` |
| Paquetes | «Cada import va en su propia» | Un import por línea y al principio del archivo | ruff `E401` y `E402` |
| Paquetes | «Los imports van en tres», «En cada grupo», «Los nombres de un `from`» | Los grupos y el orden de los imports | ruff `I` |
| Nombres | «Toda clase se nombra» | Clases en CapWords | ruff `N801` |
| Nombres | «Las funciones» | Funciones, métodos, argumentos y variables en minúsculas | ruff `N802`, `N803`, `N806`, `N815` y `N816` |
| Nombres | «Los nombres cumplen» | *Names to Avoid* | ruff `E741`, `E742` y `E743` |
| Nombres | «Un paquete tiene» | Módulos en minúsculas | ruff `N999` |
| Nombres | «No se inventan» | Sin nombres inventados con dos guiones bajos en una función | ruff `N807` |
| Nombres | «El primer argumento» | `self` y `cls` | ruff `N804` y `N805` |
| Logging | «Toda salida pasa» | Toda salida por logging: sin `print` ni `pprint` | ruff `T20` |
| Logging | «Los mensajes» | Argumentos `%s` en los mensajes | ruff `G00` |
| Fechas | «Toda `datetime`» | Las fechas que crean los constructores de `datetime` y `date`, aware | ruff `DTZ` |
| Async | «Una corrutina no llama directamente una E/S síncrona» | Las llamadas de E/S que bloquean de la biblioteca estándar y de los clientes HTTP síncronos, dentro de una corrutina | ruff `ASYNC2` |
| Async | «Una tarea creada» | Referencia de las tareas fuera de un `TaskGroup` | ruff `RUF006` |
| Async | «Toda corrutina» | Corrutinas sin `await` | Pyrefly `unused-coroutine` |
| Async | «Las pruebas de CI» | Pruebas en modo de desarrollo | `PYTHONDEVMODE=1` en el paso de pytest de CI |
| Archivos de texto | «Los archivos» | Codificación explícita en el código que corren las pruebas | `PYTHONWARNDEFAULTENCODING=1` en el paso de pytest de CI y `error` en `filterwarnings` |
| Rutas | «Una ruta se maneja» | Rutas con `pathlib` | ruff `PTH`, sin `PTH201` ni `PTH210` |
| Pruebas | «Un aviso hace» | Un aviso hace fallar la prueba | `error` en `filterwarnings` |
| Excepciones | «Una excepción que reemplaza» | `raise ... from` dentro de un `except` | ruff `B904` |
| Excepciones | «Un `finally`» | Sin `return`, `break` ni `continue` que salgan de un `finally` | ruff `B012` |
| Seguridad | «Un archivo temporal» | Sin `mktemp` | ruff `S306` |
| Seguridad | «MD5 y SHA-1 se usan» | MD5 y SHA-1 | ruff `S324` |
| Seguridad | «No se usa `logging.config.listen`» | Sin `logging.config.listen` | ruff `S612` |
| Seguridad | «Un proceso se lanza» | Procesos sin shell con `subprocess`, `os.system` y `os.popen` | ruff `S602` y `S605` |
| Seguridad | «Una conexión» | TLS: sin `_create_unverified_context`, sin `verify=False` y sin un protocolo inseguro como valor por defecto | ruff `S323`, `S501` y `S503` |
| Pruebas | «Las pruebas cumplen» | Reglas `PT` | ruff `PT` |
| Pruebas | «pytest corre» | Modo estricto | `strict = true` |
