# Comprobaciones

Lo que se comprobó del software de terceros, con su resultado y sus versiones, para no volver a probarlo. Entra salga como salga: una trampa o un caso que funciona como se esperaba.

Se busca aquí antes de probar algo, y se registra aquí lo que se prueba, desde Canone o desde una aplicación ([principios.md](../principios.md#antes-de-comprobar)).

Se prueba cuando hace falta saber algo, no para completar el registro: una fila no pide una prueba nueva, y una fila de otra versión no se descarta.

## Qué entra

Lo que se reproduce en un proyecto vacío con solo ese software: un paquete, un servicio, un sistema operativo o una herramienta. Entra aunque Canone no use ese software.

Lo que depende del código, los datos o la configuración de una aplicación no entra: va en el documento 30 de su repositorio ([documentacion.md](../documentacion.md#el-documento-30)).

Una trampa que cambia lo que se escribe lleva además una convención propia en su página de [plataformas/](../plataformas/), que enlaza su fila como evidencia ([plataformas/README.md](../plataformas/README.md#qué-entra-en-una-página)).

## Archivos

Un archivo por página de [plataformas/](../plataformas/), con su mismo nombre: `fastapi.md`, `flutter.md`. El software que no tiene página va en la de la plataforma donde se usa: flutter_map, en `flutter.md`.

Cada archivo es una tabla:

| Columna | Contenido |
| :--- | :--- |
| Qué se comprobó | La afirmación que se puso a prueba |
| Resultado | Lo que se observó, con el error o el valor exacto |
| Versiones | Cada software del que depende el resultado, como `<nombre> <versión>`, separados por `; `. El nombre es aquel con que empieza su fila de [stack.md](../stack.md) cuando la tiene, sin lo que sigue a la coma, y si no, el del software |
| Sistema | Dónde se probó: Linux, Windows, macOS, Android, iOS o un navegador |
| Fecha | `AAAA-MM-DD` |
| Prueba | El enlace a la prueba automática, o «A mano» |

## Pruebas automáticas

Lo que el CI puede reproducir se comprueba con una prueba en `comprobaciones/<plataforma>/`, un proyecto mínimo con las versiones de [stack.md](../stack.md). La prueba se escribe al comprobar, no después. Lo que pide un dispositivo, un navegador real o un servidor queda «A mano», y también lo que se registró sin prueba, como lo que se pasó de los ADR.

- La prueba afirma lo que se observó, también una trampa. Si una versión nueva cambia el resultado, la prueba falla: se vuelve a comprobar, la prueba y la fila pasan a afirmar el resultado nuevo, y la convención que enlaza la fila se corrige, o se borra si la trampa desapareció.
- Si el resultado depende del sistema, la prueba corre en cada sistema de su fila.
- [comprobaciones.yml](../.github/workflows/comprobaciones.yml) las corre.

## Versiones

`scripts/verificar.py --canone` comprueba que los proyectos de `comprobaciones/` declaren las versiones de [stack.md](../stack.md), y lista aparte, sin contarla como incumplimiento, cada fila con una versión distinta de la de [stack.md](../stack.md). Esa fila sigue diciendo qué pasó con su versión: no se descarta, y se vuelve a comprobar cuando hace falta saberlo con la versión nueva. Al comprobarla, se actualizan su resultado, sus versiones y su fecha.

Una fila no se borra por el tiempo ni por la versión. Cambia solo al volver a comprobarla, o si se descubre que estaba mal comprobada: entonces se corrige, o se borra.

## Cumplimiento

| Convención | Herramienta |
| :--- | :--- |
| Los proyectos de `comprobaciones/` declaran las versiones de [stack.md](../stack.md), y una fila con otra versión se lista aparte | [scripts/verificar.py](../scripts/verificar.py) |
| Las pruebas automáticas pasan con esas versiones | [comprobaciones.yml](../.github/workflows/comprobaciones.yml) |
