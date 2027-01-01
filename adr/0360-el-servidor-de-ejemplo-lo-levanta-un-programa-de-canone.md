# ADR-0360 · El servidor de ejemplo de un repositorio lo levanta un programa de Canone, y no deja nada

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-31 construir el servidor desechable en Canone y en
  Consola, y adaptar Banditore, Navetta y Vettore. Se eligió al construirlo *(propuesta)*: los puntos 4 a 7
- **Fecha:** 2026-12-31
- **Alcance:** `pruebas.md`, «Configuración» y «Seeders» de `fastapi.md`, `plantilla/pruebas/server.py`,
  `database.py` de la plantilla del servidor y `verificar.py`

## Contexto

Tres repositorios tenían a mano algo que hacía de servidor fuera del CI. El 2026-12-31:

| Repositorio | Qué tenía | Qué se comprobó |
| :--- | :--- | :--- |
| Banditore | La cámara de capturas creaba una base en el PostgreSQL de trabajo, con la contraseña del administrador | No corría: le faltaban cuatro campos de `Settings`, y el servidor no arranca con un superusuario |
| Vettore | `server.sh`, con sus propios roles y credenciales, y un servidor ficticio para la cámara | — |
| Navetta | Un servidor ficticio para la cámara, con las respuestas escritas a mano | — |

También se comprobó que los datos de ejemplo de Banditore y de Navetta fallaban con el rol del servidor, con el
que los corre `database.py seed --mock`: las políticas de RLS leen `app.tenant_id`, y `mock` no lo fijaba. Las
pruebas no lo veían, porque `conftest.py` fija el alcance de la plataforma.

## Decisión

1. `server.py` de `plantilla/pruebas/` levanta el servidor de un repositorio en la máquina de pruebas, con un
   PostgreSQL y un Valkey que duran lo que dura él. Ningún repositorio lleva otro.
2. Las credenciales son inventadas y están en `server/sample.json`, que git versiona.
3. `mock` de `database.py` fija el alcance de la plataforma.
4. El programa se detiene al cerrarse su entrada, y no con otra orden.
5. `POST /reset`, en un puerto aparte, lo devuelve a sus datos y abre la sesión de un superadministrador.
6. El nombre de la base y de los roles es el de la carpeta del repositorio.
7. `verificar.py` compara `server/sample.json` con `Settings` solo en el repositorio que lo tiene.

## Consecuencias

- Lo que usa un servidor de ejemplo corre contra el código de verdad: si una ruta cambia, falla.
- Un campo nuevo de `Settings` pide su valor en `server/sample.json`, y `verificar.py` lo dice.
- Un módulo de `mock_data/` que fija el alcance por su cuenta sobra.
- Pide la máquina de pruebas: sin ella no hay capturas ni pruebas de una app contra su servidor.

## Descartado

- **Un servidor ficticio por repositorio:** no pide una base, pero repite a mano cada respuesta del servidor, y
  la repetición se separa.
- **Una base en el PostgreSQL de trabajo:** pide la contraseña de su administrador y deja roles en él.
- **Una orden para detenerlo:** si quien lo lanzó muere, queda corriendo y con el puerto tomado.
- **Un script que se copia a cada repositorio:** nada en él es del repositorio, y son copias que mantener.
