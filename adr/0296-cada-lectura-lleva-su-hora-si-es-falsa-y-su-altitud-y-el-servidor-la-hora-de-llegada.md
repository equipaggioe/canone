# ADR-0296 · Cada lectura lleva su hora, si es falsa y su altitud, y el servidor guarda la hora de llegada

- **Estado:** Aceptada el 2026-12-11 por el desarrollador
- **Fecha:** 2026-12-11
- **Alcance:** «Ubicación del dispositivo» de `transversal.md`, y los servidores y clientes que
  transmiten o guardan una posición continua

## Contexto

«Ubicación del dispositivo» decía qué lecturas se mandan y cuándo, pero no qué datos lleva cada una
además de la posición y la precisión. Cada repositorio elegía los suyos: banditore guardaba la
velocidad y el rumbo, y tomaba como hora de la lectura la hora en que llegaba al servidor. Una
lectura puede llegar tarde: la última válida del último minuto en un latido, la red lenta o el
dispositivo en reposo.

Revisado el 2026-12-11 en las referencias de `Location` de Android y de `CLLocation` de Apple, y en
el código de geolocator 14:

| Dato | Android | iOS |
| :--- | :--- | :--- |
| Hora de la lectura | `getTime()`. El reloj puede ser el del dispositivo, que puede estar mal | `timestamp` |
| Posición falsa | `isMock()`: la da una app de ubicación de prueba | `sourceInformation.isSimulatedBySoftware`, desde iOS 15 |
| Altitud | `getAltitude()`, sobre el elipsoide WGS 84; `getMslAltitudeMeters()`, sobre el nivel del mar, desde Android 14 y solo si la lectura la trae | `altitude`, sobre el nivel del mar; no vale con `verticalAccuracy` de 0 o menos |
| Piso | No existe | `floor`, solo dentro de los edificios que Apple tiene mapeados por dentro |
| De dónde salió | `getProvider()`. Con el proveedor combinado de Google, el que se usa normalmente, dice siempre `fused`, sin decir si fue GPS, Wi-Fi o antena | No lo dice |

## Decisión

1. Cada lectura lleva su posición, su precisión, la hora en que se midió y si es una posición
   falsa. Cuando el sistema los da, lleva también su velocidad, su rumbo y su altitud sobre el
   nivel del mar con su precisión vertical.
2. El servidor guarda con ella la hora en que llegó. Cada repositorio diseña sus tablas para
   guardar esos datos, y uno que el sistema no da queda vacío.
3. La hora que se muestra de una posición es la de su lectura. El contacto y su plazo se cuentan
   con la hora de llegada.
4. Una posición falsa se guarda marcada y no se rechaza: qué hace con ella lo decide cada app.
5. Una lectura cuya altitud no se sabe sobre el nivel del mar, o sin una precisión vertical
   válida, va sin altitud.

## Consecuencias

- «La posición es vieja, con su hora» dice cuándo se midió, no cuándo llegó.
- El plazo de contacto no depende del reloj del dispositivo.
- La fila de una lectura crece unos 30 bytes: en una tabla de lecturas como la de banditore, cerca
  de un 25 %. Lo que más pesa es cuántas lecturas se guardan y cuánto tiempo, que decide cada
  repositorio.
- Con geolocator 14 en Android, la altitud de `Position` no dice su referencia. Con
  `useMSLAltitude` sale del mensaje NMEA solo si hay uno de menos de 5 s, y si no queda la del
  elipsoide sin avisar; sin la opción, la del nivel del mar solo llega en Android 14 cuando la
  lectura la trae. Una app de Flutter en Android no sabe si la altitud es sobre el nivel del mar,
  así que manda sus lecturas sin altitud.

## Descartado

- **La hora de llegada como hora de la lectura.** Una lectura atrasada se mostraría como nueva.
- **Rechazar la posición falsa.** La documentación de Android pide rechazarla solo cuando el uso
  exige posiciones reales, y puede tener un motivo legítimo.
- **La altitud tal como la da cada sistema.** Mezcla dos referencias que pueden diferir decenas de
  metros.
- **El piso.** En la calle viene vacío, y Android no lo tiene.
- **De dónde salió la lectura.** En el caso normal no se sabe, y la precisión ya dice cuánto
  confiar en ella.
