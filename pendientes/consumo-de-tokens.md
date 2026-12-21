# El consumo de tokens del asistente

Tema pendiente: **qué hace el asistente en cada turno que gasta tokens más allá del código, y qué convenciones lo acotan. Solo está la estructura de los temas; ninguno está decidido.**

## Estado (verificado 2026-12-20)

Medido con `/context` en un chat de Claude Code con `claude-sonnet-5-5`, antes de la primera tarea:

| Categoría | Tokens | Se puede quitar con una regla |
| :--- | ---: | :--- |
| Prompt del sistema | 3.7k | No |
| Herramientas del sistema | 21.1k | Sin confirmar: depende de los conectores y servidores MCP activos |
| Instrucciones de servidores MCP | 0.7k | Sin confirmar: depende de los conectores activos |
| Archivos de memoria (`CLAUDE.md` y `MEMORY.md`) | 1.8k | Sí, se escriben aquí |
| Skills | 6.3k | Sin confirmar: depende de los skills y plugins activos |
| Mensajes | 23.5k | Sí, es lo que se lee y se hace en el chat |
| Reserva de autocompactación | 33.0k | No: es una reserva, no un gasto |

Lo que se lee crece con el objetivo. Para «Trabajar en Canone», [Aplicación](../README.md#aplicación) pide leer páginas que pesan, en bytes:

| Archivo | Bytes |
| :--- | ---: |
| `README.md` | 10 591 |
| `principios.md` | 6 959 |
| `plataformas/README.md` | 26 753 |
| `fuentes/README.md` | 23 070 |
| `plantilla/README.md` | 11 110 |
| `adr/README.md` | 61 198 |

Lo leído queda en el historial y se reenvía en cada turno siguiente, desde caché. A razón de unos 4 bytes por token, esos seis archivos suman del orden de 35 000 tokens. Es una estimación, no una medida.

Hoy `principios.md` dice que `~/.claude/CLAUDE.md` no repite sus reglas y apunta al README, y el `CLAUDE.md` del desarrollador sí tiene reglas propias (memoria, idioma, pruebas en Linux, cómo reportar). Dónde va una regla de consumo no está dicho.

## Los temas

| # | Tema | Qué abarca |
| :--- | :--- | :--- |
| 1 | Contexto inicial | Lo que se carga antes del primer mensaje: herramientas, skills, servidores MCP, memoria |
| 2 | Lectura | Qué se lee, cuánto y cuándo: el README y las páginas que enlaza, rangos de un archivo, leer una vez por chat |
| 3 | Verificación | Analizador, pruebas, diagnósticos del IDE, regeneración de código y el largo de la salida que vuelve al chat |
| 4 | Delegación | Subagentes, revisiones de código y skills pesados |
| 5 | Respuesta | Largo y formato de lo que el asistente escribe |
| 6 | Vida del chat | Cuándo abrir un chat nuevo, qué pasa al compactarse, turnos largos |
| 7 | Dónde se escribe | Qué regla va en `principios.md`, cuál en `~/.claude/CLAUDE.md` y cuál en la `docs/` de un repositorio |

## Qué hay que decidir

1. El contenido de cada tema de la tabla, uno por vez.
2. Para el tema 1: qué skills, plugins y conectores se desactivan, y quién lo hace, porque no es una regla que el asistente cumpla sino un ajuste del desarrollador.
3. Para el tema 2: si el README y sus enlaces se leen una vez por chat o solo cuando el objetivo toca lo que dicen, y qué páginas de «Trabajar en Canone» pueden leerse por sección.
4. Para el tema 3: qué se corre según el tamaño del cambio, y cómo se acota la salida.
5. Para el tema 7: dónde viven estas reglas, y si `~/.claude/CLAUDE.md` guarda reglas propias o solo apunta a Canone.
6. Cómo se comprueba una regla de consumo, si se puede: `verificar.py` no ve lo que el asistente hace en un chat.
