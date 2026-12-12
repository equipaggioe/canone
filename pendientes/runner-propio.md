# El CI de los repositorios privados en un runner propio

Tema pendiente: **decidido, sin construir**. El usuario eligió el 2026-12-12 correr el CI y los
releases de los repositorios privados en un runner propio, para no depender de los minutos que
GitHub da gratis. Falta diseñarlo y construirlo desde Canone.

## Estado (verificado 2026-12-12)

| Qué | Estado |
| :--- | :--- |
| Minutos | Una cuenta gratis de GitHub da 2,000 minutos al mes de Actions para todos sus repositorios privados juntos; un minuto en Windows cuenta doble y uno en macOS, diez. Los públicos no gastan minutos |
| Gasto de diciembre | Del 1 al 12 de diciembre, los jobs de los repositorios privados sumaron 1,648 minutos en Linux y 270 en Windows: 2,188 facturables. banditore 978, percorso 751 (su job `desktop` compila en Windows en cada push), equipaggio 268 y los otros 191. Medido sumando la duración de cada job, redondeada al minuto, con `gh api .../actions/runs/{id}/jobs`; la API de facturación pide el permiso `user`, que el `gh` de esta máquina no tiene |
| Efecto | Desde el 2026-12-12 ningún job arranca en los privados: GitHub responde «recent account payments have failed or your spending limit needs to be increased». La cuenta no tiene tarjeta: no cobra, bloquea. Sin CI no corre `release.yml`, y Consola no tiene qué firmar ni desplegar |
| Repositorios | Privados: banditore, cadenza, concordia, ensayo, equipaggio, forziere, navetta, parametri, percorso, posta, presenze, prova, pze, raccolta, servizio y vettore. Públicos, que no gastan: canone, canone-pruebas, consola y nixos |
| Dónde fija Canone el runner | `runs-on` de cada job de `plantilla/.github/workflows/ci.yml` y `release.yml`: `ubuntu-latest`, `windows-latest` y `macos-latest`. [stack.md](../stack.md#ci) fija las acciones y los contenedores, y `verificar.py` los comprueba |

## Qué pide un runner propio

Leído en la plantilla, sin probar en un runner:

- **Contenedores.** El job `server` levanta `postgis/postgis` y `valkey/valkey` como `services:`, y
  los jobs de `infra.yml` usan el contenedor `debian`: el runner de Linux necesita Docker.
- **Paquetes del sistema.** `playwright install --with-deps` y otros pasos instalan con `apt` y
  `sudo`: el runner los necesita, o una imagen que ya los traiga.
- **Las acciones `setup-*`.** Bajan Python, Node, Java, uv y pnpm a la caché de herramientas del
  runner; en uno propio quedan entre corridas.
- **Windows.** El job `desktop` compila con Nuitka y busca `dumpbin` con `vswhere`: el runner de
  Windows necesita las Build Tools de Visual Studio.
- **macOS.** Los jobs de macOS y de iOS necesitan una Mac; esta máquina no lo es.
- **Registro.** En una cuenta personal, un runner se registra en cada repositorio; una
  organización puede compartir uno entre todos (documentación de GitHub, sin verificar aquí).
- **Disponibilidad.** El CI corre con cada push y una vez por semana ([ADR-0019](../adr/0019-el-ci-corre-cada-semana-aunque-no-haya-commits.md)):
  un job espera en la cola mientras la máquina del runner está apagada.
- **Seguridad.** Un runner propio corre el código de cada job en la máquina. En un repositorio
  privado lo empujan solo sus dueños; en uno público, un pull request de cualquiera.

## Qué hay que decidir

- Dónde corre el runner de Linux: la distro WSL `Testing` se rehace desde `clean.tar.gz`, y el
  runner tendría que estar en `D:\_testing\setup.sh` o en otra máquina.
- Si los repositorios privados pasan a una organización, para registrar un solo runner.
- Si `runs-on` pasa a `self-hosted` en la plantilla para todos, o lo elige cada repositorio, y cómo
  lo comprueba `verificar.py`.
- Qué pasa con los jobs de macOS.
- Si además se reduce el gasto, como compilar el `.exe` de Windows solo en `release.yml` y no en
  cada push.

## Mientras tanto

percorso tiene la fase 9 en `main` (2026-12-12) sin CI ni `v0.1.6`: espera a este pendiente o a
que GitHub renueve los minutos.
