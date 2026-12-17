# ADR-0302 · `install` registra de nuevo el runner que ya está, y `remove --uninstall` borra el que GitHub olvidó

- **Estado:** Aceptada. El usuario lo pidió (2026-12-17)
- **Fecha:** 2026-12-17
- **Alcance:** [`runner.md`](../plataformas/runner.md), `plantilla/runner/runner.py` y `plantilla/runner/runner.ps1`

## Contexto

Una máquina de runners que no contesta, como un VPS apagado, se deja igual: quien la deja borra sus runners solo en GitHub, y en la máquina quedan su carpeta y su servicio. Al volver, esos servicios arrancan, GitHub les dice que su registro ya no existe y se detienen solos: no toman jobs. Pero `install` veía la carpeta, decía que el repositorio ya tenía su runner y no lo registraba, y el repositorio se quedaba sin runner. Y `remove --uninstall` veía esas carpetas como runners de otros repositorios y fallaba sin quitar nada, así que la máquina no se limpiaba nunca.

## Decisión

1. **`install` registra de nuevo el runner de cada repositorio que se le da**, aunque ya esté en la máquina: antes borra su servicio y su carpeta. Quien lo corre le da solo los repositorios que GitHub no tiene registrados con el nombre de esa máquina.
2. **`remove --uninstall` borra también el runner de un repositorio que no se le da**, su servicio y su carpeta, sin darlo de baja: quien lo corre le da todos los que GitHub todavía tiene.
3. **`install` y `prepare` le dan su entorno nuevo a los runners que ya están**, en Linux: antes lo hacía `install` con los que no registraba.

## Consecuencias

- Volver a una máquina que estuvo caída la deja registrada, y dejarla otra vez la limpia.
- Quien corre `install` a mano con un repositorio que ya tiene su runner lo registra de nuevo, con la descarga del runner.
- `remove --uninstall` ya no protege el runner de otro repositorio: quien lo corre tiene que darle todos los que siguen en GitHub.

## Descartado

- **Que el programa le pregunte a GitHub qué runners existen:** los tokens de registro y de baja que recibe no sirven para listarlos, y necesitaría otro token.
- **Una opción aparte para registrar de nuevo:** quien corre el programa ya sabe qué repositorios no tienen su runner en GitHub, y dos maneras de instalar son dos contratos.
