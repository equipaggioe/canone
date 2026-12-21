# El consumo de tokens del asistente

Tema pendiente: **qué hace el asistente en cada turno que gasta tokens más allá del código, y qué convenciones lo acotan sin perder efectividad. Están los temas y las candidatas de cada uno; ninguna está decidida.**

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

A razón de unos 4 bytes por token, esos seis archivos suman del orden de 35 000 tokens. Es una estimación, no una medida.

Lo leído queda en el historial y se reenvía en cada turno siguiente, desde caché. Un archivo grande leído sin necesidad pesa en todos los turnos que siguen, no solo en el que lo leyó.

Hoy `principios.md` dice que `~/.claude/CLAUDE.md` no repite sus reglas y apunta al README, y el `CLAUDE.md` del desarrollador sí tiene reglas propias (memoria, idioma, pruebas en Linux, cómo reportar). Dónde va una regla de consumo no está dicho.

## Los temas y sus candidatas

Todo lo de estas tablas es una **propuesta sin decidir**. «Ahorro» es una estimación cualitativa, no una medida. «Riesgo» es lo que se puede perder de efectividad.

### 1. Contexto inicial

Lo que se carga antes del primer mensaje, en cada chat.

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Desactivar los conectores y servidores MCP que no se usan | Alto: las herramientas son 21.1k | Perder una herramienta cuando hace falta | El desarrollador, en los ajustes |
| Desactivar los skills y plugins que no se usan (widgets, Word, PowerPoint, Excel, PDF) | Medio: 6.3k | Ninguno si no se usan | El desarrollador, en los ajustes |
| Mantener `CLAUDE.md` corto y sin reglas duplicadas con `principios.md` | Bajo: 1.8k | Ninguno | El desarrollador |
| Comprobar el desglose con `/context` antes y después de cada cambio | Permite medir | Ninguno | El desarrollador |

No está verificado cómo se desactiva cada cosa. Falta confirmarlo antes de escribir una convención.

### 2. Lectura

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Leer el README de Canone y sus enlaces una vez por chat, no por turno | Medio | Ninguno: ya está en el historial | El asistente |
| Leer solo la página del objetivo y las que su «Se lee con» nombra | Alto en «Trabajar en Canone» | Perder una regla de una página no leída | El asistente |
| Leer `adr/README.md` (61 KB) por sección o con búsqueda, no entero | Alto | Perder contexto de una decisión vecina | El asistente |
| Buscar antes de abrir, y leer solo el rango necesario de un archivo | Medio | Ninguno si la búsqueda es buena | El asistente |
| No releer un archivo que se acaba de editar | Bajo | Ninguno: la herramienta de edición falla si no aplicó | El asistente |
| No abrir un ADR salvo para cambiar o registrar una decisión | Medio | Ninguno: ya está en `~/.claude/CLAUDE.md` | El asistente |

### 3. Verificación y entrada

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Analizador después de cada cambio | Es lo barato | Ninguno | El asistente |
| Pruebas del archivo o la carpeta afectados, no la suite completa | Medio, sobre todo en tiempo | No ver una regresión lejana | El asistente |
| Suite completa solo al cerrar algo grande o si el desarrollador la pide | Medio | Ver una regresión tarde | El asistente |
| Acotar la salida de todo comando (`tail`, `grep`, reporter compacto) y mostrar solo los fallos | Alto cuando falla algo | Perder una traza útil | El asistente |
| Dar los errores del IDE por el panel de diagnósticos (`getDiagnostics`) y no por una captura de pantalla | Medio: una imagen cuesta más que el texto | Ninguno | Los dos |
| No repetir una verificación sin cambios entre una y otra | Bajo | Ninguno | El asistente |
| Las cinco comprobaciones de «Antes de cerrar un paso» solo al cerrar, no en cada edición | Medio | Cerrar con una sin hacer | El asistente |

### 4. Delegación

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| No lanzar subagentes salvo petición expresa: cada uno arranca sin contexto y relee lo que ya se sabe | Alto | Perder paralelismo en una búsqueda muy amplia | El asistente |
| No correr revisiones de código ni skills pesados (`code-review`, `deep-research`) salvo petición | Alto | No detectar un fallo que sí encontraban | El asistente |

### 5. Respuesta

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| El resultado y lo que falta, sin repasar el camino | Bajo por turno | Ninguno | El asistente |
| Una tabla antes que un párrafo | Bajo | Ninguno | El asistente |
| Enlazar un archivo en lugar de copiar su contenido a la respuesta | Bajo | Ninguno | El asistente |
| No publicar una página ni un documento externo salvo petición | Medio | Ninguno | El asistente |
| Preguntar cuando la decisión es del desarrollador, en lugar de explorar para inferirla | Medio | Una pregunta más | El asistente |

### 6. Vida del chat

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Un chat por tarea: lo acumulado se reenvía en cada turno | Alto | Perder el contexto de la tarea anterior | El desarrollador |
| Resumir a mano (`/compact`) o limpiar (`/clear`) entre tareas, antes de que se autocompacte | Medio | Perder un detalle en el resumen | El desarrollador |
| Mantener las preguntas de método fuera de los chats de código, y a la inversa | Medio | Ninguno | El desarrollador |
| Un modelo más barato para lo mecánico | Alto | Peor resultado en lo que no es mecánico | El desarrollador |
| Un nivel de razonamiento más bajo para lo mecánico | Medio | Peor resultado en lo que no es mecánico | El desarrollador |
| Retomar un chat dentro del tiempo en que la caché sigue viva | Sin confirmar | Ninguno | El desarrollador |

Lo último no está comprobado: se dice que pasado cierto tiempo sin actividad la caché caduca y el contexto se vuelve a pagar completo, y falta el plazo exacto.

### 7. Dónde se escribe

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Las reglas de método en `principios.md`, y `~/.claude/CLAUDE.md` solo con lo personal | Evita duplicar | Dos fuentes si se mezclan | El desarrollador |
| Lo propio de un repositorio en su `docs/arquitectura/`, no en un archivo de instrucciones aparte | Evita duplicar | Ninguno | El desarrollador |

### 8. Vueltas y llamadas

Cada llamada a una herramienta es una vuelta, y cada vuelta reenvía el contexto acumulado. No está medido cuánto pesa eso frente al texto que entra.

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| Agrupar en un solo turno las llamadas que no dependen unas de otras | Medio | Ninguno | El asistente |
| Una herramienta dedicada antes que un comando de shell para buscar o leer | Bajo | Ninguno | El asistente |
| Una sola edición con varias partes antes que varias ediciones sueltas | Bajo | Ninguno | El asistente |

### 9. Medir

Sin medir no se puede decir que una regla ahorra ni que conserva la efectividad.

| Candidata | Ahorro | Riesgo | Quién la aplica |
| :--- | :--- | :--- | :--- |
| `/context` al empezar y al terminar una tarea tipo, con y sin la regla | Permite decidir | Ninguno | El desarrollador |
| Una tarea tipo fija para comparar, la misma antes y después | Permite decidir | Ninguno | El desarrollador |

### 10. Lo que no se recorta

Lo que cuesta tokens y evita errores. Una regla de ahorro no lo quita sin una razón.

| Regla actual | Dónde está |
| :--- | :--- |
| Verificar una causa con un experimento antes de afirmarla | `~/.claude/CLAUDE.md` |
| Leer un archivo antes de editarlo | El comportamiento del asistente |
| Antes de comprobar un software de terceros, buscar en `comprobaciones/` | `principios.md` |
| Si la prueba que falla ya fallaba antes, se corre sobre el commit anterior | `principios.md` |

## Qué hay que decidir

1. Cuáles de las candidatas de cada tema pasan a convención, una por una. Aprobar una lista no es aprobar cada candidata con el mismo peso.
2. Para el tema 1: cómo se desactivan los conectores, los servidores MCP, los skills y los plugins, comprobado, y cuáles se desactivan.
3. Para el tema 2: si el README y sus enlaces se leen una vez por chat o solo cuando el objetivo toca lo que dicen, y qué páginas de «Trabajar en Canone» pueden leerse por sección.
4. Para el tema 3: qué se corre según el tamaño del cambio, y cuándo cuenta como «cerrar un paso».
5. Para el tema 6: el plazo de la caché y qué hacer pasado ese plazo.
6. Para el tema 7: dónde viven estas reglas, y si `~/.claude/CLAUDE.md` guarda reglas propias o solo apunta a Canone.
7. Para el tema 9: cómo se mide. `verificar.py` no ve lo que el asistente hace en un chat, así que una regla de consumo no tiene herramienta que la verifique.
8. Qué más se quiere en el tema 10 como no negociable.
