# ADR-0295 · Toda lectura se muestra con su precisión, lo que se calcula no cuenta un salto dentro de ella, y el latido dice si hay posición

- **Estado:** Aceptada el 2026-12-11 por el desarrollador
- **Fecha:** 2026-12-11
- **Alcance:** «Ubicación del dispositivo» de `transversal.md`, y los servidores y clientes que
  transmiten o muestran una posición continua

## Contexto

El punto 2 del [ADR-0294](0294-el-servidor-filtra-la-posicion-por-su-precision-y-el-latido-dice-que-sigue-transmitiendo.md)
hacía que el servidor moviera la posición solo con una lectura que se alejó más que la mayor de las
dos precisiones. Ese filtro decidía también qué veía quien mira el mapa: una lectura descartada no
se mostraba, y quien mira no sabía cuánto confiar en el punto que sí se mostraba.

El filtro protegía además lo que se calcula con la posición. El umbral de 20 m del dispositivo ya
deja fuera el temblor del dispositivo quieto, pero pasan los saltos de más de 20 m con mala
precisión, que sumarían zigzags a la distancia recorrida y podrían disparar un aviso por cercanía.

El latido del ADR-0294 decía «sigue transmitiendo, quieto». Con el filtro de distancia del sistema,
el dispositivo no recibe nada ni quieto ni sin señal, así que el latido no sabía cuál de los dos
casos era.

Revisado el 2026-12-11: ni la documentación de Android ni la de Apple recomiendan filtrar las
lecturas por su precisión, ni dibujar el círculo. Las dos dan la precisión como un radio en metros:
Android con 68 % de probabilidad (`getAccuracy()`), y garantiza que toda posición del sistema la
trae; Apple, sin un nivel de confianza (`horizontalAccuracy`), con un valor negativo para una
latitud y una longitud que no son válidas.

## Decisión

1. Una lectura sin precisión válida no se manda: en Android, la que no tiene precisión; en iOS, la
   de `horizontalAccuracy` negativa.
2. El dispositivo recibe del sistema todas las lecturas, sin su filtro de distancia, y aplica él
   los 20 m.
3. El latido lleva la última lectura válida del último minuto, y cuenta como una lectura. Si no la
   tiene, va sin posición, y la última posición se muestra como vieja, con la hora de su lectura.
4. Toda lectura mueve la posición que se muestra, y el servidor guarda y entrega su precisión.
5. Quien muestra la posición dibuja alrededor del punto un círculo con la precisión como radio.
6. Lo que se calcula con la posición parte de la última lectura que contó, y cuenta una lectura
   nueva solo si se alejó de ella más que la mayor de las dos precisiones.

## Consecuencias

- Quien mira ve cada lectura y cuánto confiar en ella: con mala señal, el punto salta y el círculo
  crece.
- El mapa distingue tres casos: transmite con posición, transmite sin posición (la posición vieja,
  con su hora) y desconectado.
- El servidor tiene dos posiciones: la última, que se muestra, y la última que contó, con la que se
  calcula.
- Lo que se calcula queda igual de protegido que con el filtro del ADR-0294, y con su mismo límite:
  el radio cubre el 68 % de las veces, así que cerca de una de cada tres lecturas del dispositivo
  quieto puede caer fuera de él y contar como movimiento.
- El dispositivo recibe más lecturas del sistema. No se midió si eso gasta más batería.

## Descartado

- **Filtrar también lo que se muestra** (el punto 2 del ADR-0294). Esconde lecturas reales y no
  dice cuánto confiar en el punto.
- **Mostrar y calcular con toda lectura.** Los saltos con mala precisión suman a la distancia y
  disparan los avisos por cercanía.
- **Un umbral fijo de precisión para no mostrar una lectura.** Su número no sale de una fuente, y el
  círculo ya dice que la lectura es mala.
- **Mandar la lectura sin precisión y contarla con precisión 0.** Es un valor por defecto que la
  trata como perfecta sin saber nada de ella.
- **Un latido que repite la última lectura sin mirar su edad.** Dice «quieto, aquí» de un
  dispositivo que perdió la señal.
