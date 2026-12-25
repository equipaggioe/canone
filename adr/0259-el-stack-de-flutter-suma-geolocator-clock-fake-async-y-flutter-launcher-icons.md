# ADR-0259 · El stack de Flutter suma geolocator, clock, fake_async y flutter_launcher_icons

- **Estado:** Propuesta. La propone banditore el 2026-11-30; ningún punto está confirmado. En geolocator, el punto 1 lo reemplaza el
  [ADR-0332](0332-el-stack-de-flutter-suma-la-posicion-los-avisos-locales-las-zonas-horarias-y-el-qr.md)
- **Fecha:** 2026-11-30
- **Alcance:** `stack.md` y `flutter.md`

## Contexto

Las apps de Flutter de banditore declaran cuatro paquetes que el bloque de Flutter de
[stack.md](../stack.md#flutter) no tiene, y «Quién decide» pide presentarlos para que los decida
el desarrollador:

| Paquete | Para qué lo usa banditore |
| :--- | :--- |
| geolocator 14.1.1 | La posición del teléfono: la del vendedor mientras vende, con servicio en primer plano, y la ubicación base del cliente |
| clock 1.1.3 | El reloj que leen las reglas de tiempo del reporte de posición, para que una prueba lo controle |
| fake_async 1.3.3, en `dev_dependencies` | Las pruebas de esas reglas de tiempo, sin esperar el reloj real |
| flutter_launcher_icons 0.14.4, en `dev_dependencies` | Los íconos de cada plataforma desde el PNG que Consola genera de `brand/logomark.svg` («Generar íconos») |

`scripts/tokens.py` y `brand/` no generan los íconos de una app de Flutter: dan los colores y el
logo, y Consola el PNG.

## Decisión

Todos los puntos son *(propuesta)*.

1. El bloque de Flutter de `stack.md` suma geolocator 14.1.1, clock 1.1.3, fake_async 1.3.3 y
   flutter_launcher_icons 0.14.4.
2. `flutter.md` escribe en «Ubicación» cómo se lee la posición con geolocator, y en «Entrega» que
   los íconos salen de flutter_launcher_icons sobre el PNG de Consola.

## Consecuencias

- Una app de Flutter que lee la posición o prueba reglas de tiempo no elige su paquete por cuenta
  propia.

## Descartado

- **Generar los íconos de Flutter con `scripts/tokens.py`:** reescribiría lo que
  flutter_launcher_icons ya hace en cada plataforma.
