# ADR-0294 · El servidor filtra la posición por su precisión, y el latido dice que el dispositivo sigue transmitiendo

- **Estado:** Aceptada el 2026-12-10 por el desarrollador. El punto 2 lo reemplaza el
  [ADR-0295](0295-toda-lectura-se-muestra-con-su-precision-y-el-latido-dice-si-hay-posicion.md)
- **Fecha:** 2026-12-10
- **Alcance:** «Ubicación del dispositivo» de `transversal.md`, y los servidores y clientes que
  transmiten una posición continua

## Contexto

Tres repositorios transmiten la posición del teléfono de forma continua, cada uno a su manera:
banditore por distancia con latido, consegne por tiempo, y vettore por distancia con latido y con
cola sin red. Ninguno filtraba por precisión. El 2026-10-05, en un Galaxy S10e, banditore midió
una hora sobre una mesa: 47 movimientos de 20 a 27 m que suman 1049 m, con precisiones de 14 a
134 m.

Telegram, cuyo cliente de Android es abierto, no filtra: manda cada 10 s y le pasa la precisión al
servidor. La guía clásica de Android compara cada lectura con la mejor que tiene, en lugar de usar
un umbral fijo, y dice que sus números dependen del uso y de probarlos en campo.

## Decisión

1. El dispositivo transmite por distancia, con un intervalo mínimo, y manda un latido cuando no
   transmitió nada en su plazo.
2. El filtro lo aplica el servidor: una lectura mueve la posición solo si se alejó de la actual
   más que la mayor de las dos precisiones.
3. Toda lectura y todo latido son contacto, y el dispositivo está desconectado sin contacto en el
   plazo del latido más un margen de desfase.

## Consecuencias

- El latido tiene un solo significado: el dispositivo sigue transmitiendo, quieto. Una lectura
  descartada también dice que sigue transmitiendo.
- La regla vive en un solo lugar, y el servidor ve todas las precisiones para ajustarla.
- El radio cubre el 68 % de las veces: cerca de una de cada tres lecturas con el dispositivo
  quieto puede caer fuera de él y mover la posición.
- Un dispositivo manda también las lecturas que el servidor descarta.

## Descartado

- **Filtrar en el dispositivo.** Las lecturas descartadas no llegan, y el latido termina repitiendo
  una posición vieja como si fuera actual.
- **Un umbral fijo de precisión.** Su número no sale de una fuente, y con la señal mala la posición
  se queda congelada en la última buena.
- **Un umbral de velocidad para detectar que está quieto.** La regla del radio ya cubre los saltos
  del dispositivo quieto, y su número tampoco sale de una fuente.
- **Dar por desconectado al dispositivo después de varios latidos.** Si el latido no llega en su
  plazo, el dispositivo dejó de transmitir.
