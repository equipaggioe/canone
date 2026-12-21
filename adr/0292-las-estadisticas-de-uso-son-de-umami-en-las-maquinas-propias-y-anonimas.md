# ADR-0292 · Las estadísticas de uso son de Umami v3, en las máquinas propias, y anónimas

- **Estado:** Reemplazada por [ADR-0310](0310-las-estadisticas-de-la-landing-se-cuentan-en-el-servidor-sin-la-direccion-del-visitante.md)
- **Fecha:** 2026-12-10
- **Alcance:** `transversal.md`, `stack.md`, `despliegue.md` y los clientes: landing, web, panel y
  apps

## Contexto

Ningún producto medía su uso, y canone no decía con qué. Lo que necesitan los productos, no solo
el primero que lo pidió: visitas, orígenes y campañas de cada landing; eventos y embudos hasta la
primera acción útil; retención; uso por empresa cliente en los productos con varias; y apps de
Flutter que mandan eventos. Todo sin cookies ni banner de consentimiento, y con los datos en
máquinas propias.

## Decisión

1. Las estadísticas de uso de todo cliente las recibe Umami v3, instalado en las máquinas propias.
2. Son anónimas: cada dispositivo es una sesión, sin ligarla a la cuenta.
3. Ningún evento ni dato de sesión lleva un dato personal.
4. En un producto con varias empresas cliente, la sesión lleva el id de la empresa.
5. *(propuesta)* Una sola instalación sirve a todos los productos, en la máquina de Equipaggio, con
   un sitio por cada pieza de cada producto.

## Consecuencias

- Umami v3 solo usa PostgreSQL, el que canone ya instala, y corre como una app de Node.
- Umami no tiene un SDK oficial de Flutter: las apps mandan sus eventos a su API `/api/send`.
- Lo que se sabe de cada cuenta (si está activa, desde cuándo, qué hizo) sale de la base del
  producto y de su `event_log`, no de Umami.

## Descartado

- **GoatCounter.** Solo mide la web, sin embudos ni retención: habría que cambiarlo al primer
  embudo.
- **Plausible Community Edition.** La edición propia no tiene embudos, y pide ClickHouse.
- **Matomo.** Corre con PHP y solo con MySQL o MariaDB, fuera del stack, y sus embudos son de
  pago.
- **PostHog.** En una máquina propia pide ClickHouse, Kafka y Redis, de 8 a 16 GB de memoria, y
  no tiene soporte; su nube deja los datos con un tercero.
- **OpenPanel.** Pide ClickHouse, Redis y un broker además de PostgreSQL.
- **Ligar las estadísticas a la cuenta.** Lo que daría (retención por persona, embudos después de
  entrar) se aproxima por dispositivo, lo de cada cuenta ya está en la base del producto, y
  volvería datos personales a las estadísticas.
