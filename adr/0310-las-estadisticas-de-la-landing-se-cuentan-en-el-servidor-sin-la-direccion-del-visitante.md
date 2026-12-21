# ADR-0310 · Las estadísticas de la landing se cuentan en el servidor, sin la dirección del visitante

- **Estado:** Aceptada. El usuario la pidió (2026-12-20): contar sin banner ni permisos, con GoatCounter leyendo el registro de Caddy sin la IP, los ajustes en su panel, en la máquina de cada producto. Confirmó los puntos 8 a 11 el mismo día, y después pidió abrir el panel desde cualquier lugar, en `/stats/` detrás de la sesión del superadministrador (punto 5), y confirmó el punto 12. Reemplaza el [ADR-0292](0292-las-estadisticas-de-uso-son-de-umami-en-las-maquinas-propias-y-anonimas.md)
- **Fecha:** 2026-12-20
- **Alcance:** [`despliegue.md`](../plataformas/despliegue.md), [`autenticacion.md`](../plataformas/autenticacion.md), [`sveltekit.md`](../plataformas/sveltekit.md), [`stack.md`](../stack.md), `plantilla/infra/`, `plantilla/server/` y `scripts/infra/`

## Contexto

El ADR-0292 eligió Umami v3, en una instalación central, con embudos, retención, el id de la empresa en la sesión y eventos de las apps, sin banner porque no usa cookies. Nada se había construido. Al revisarlo desde cero:

- Sin cookies no es sin consentimiento: un script que manda la IP y el user agent ya cae en el art. 5(3) de ePrivacy, y que haga falta consentimiento depende de una exención ([EDPB, Guidelines 2/2023 v2](https://edpb.europa.eu/system/files/2024-10/edpb_guidelines_202302_technical_scope_art_53_eprivacydirective_v2_en_0.pdf), §43, §51, §54–56). La exención de la CNIL pide estadísticas anónimas, sin cruzarlas con otros tratamientos ([CNIL](https://www.cnil.fr/fr/cookies-solutions-pour-la-mesure-daudience)): el id de la empresa en la sesión es un cruce.
- En México, el mercado principal, un mecanismo que recaba datos personales de forma automática pide una advertencia visible, el aviso y la forma de desactivarlo ([Lineamientos del Aviso de Privacidad](https://dof.gob.mx/nota_detalle_popup.php?codigo=5284966), Trigésimo primero).
- La sesión de Umami 3.5.1 es `uuid(sitio, IP, user agent, sal del mes, APP_SECRET)`, guardada en la base: seudónima, no anónima. Pide además Node y compilar Next.js en producción.
- El usuario concluyó que el contenido web de sus productos no necesita un conteo complejo, y pidió el que no requiera banner ni permisos.

Lo que se comprobó de GoatCounter y de Caddy está en [comprobaciones/despliegue.md](../comprobaciones/despliegue.md).

## Decisión

1. **Las estadísticas son las de la landing:** las páginas, las descargas, el origen y la campaña. Lo que hacen las cuentas sale de la base del producto.
2. **Se cuentan en el servidor, con GoatCounter, desde el registro de Caddy:** la página no lleva script, nada se guarda en el dispositivo y nadie recibe un identificador.
3. **El registro no lleva la dirección del visitante:** el filtro de Caddy borra sus campos y las cabeceras que pueden traerla, en lugar de reemplazarla.
4. **Caddy registra solo las páginas de la landing y las descargas**, en un archivo propio, fuera del journal, que dura a lo sumo dos días.
5. **GoatCounter corre en la máquina de cada producto**, con su propia base en el PostgreSQL de la máquina, y su panel se abre en `<dominio>/stats/`, desde cualquier navegador, solo con la sesión de un superadministrador: Caddy le pregunta al servidor de la app antes de cada petición, y sin ella la petición no llega a GoatCounter.
6. **La primera vez, `install.py` deja la retención en 25 meses** y lo que se recoge en el origen y el navegador. Después, el panel es la única fuente de esos ajustes.
7. **Un programa que Debian 13 no trae sale del release de su proyecto, fijado por su SHA-256**, como uv y GoatCounter.
8. El respaldo lleva el dump de las estadísticas. Se restaura con `pg_restore --clean`, y `install.py` le da al import una llave nueva en cada corrida.
9. El usuario del panel es `<cuenta que administra>@<dominio>`, e `install.py` imprime su contraseña la primera vez.
10. Sin landing, `install.py` apaga las unidades de las estadísticas, y su base, su cuenta y su registro quedan hasta `uninstall.py app`.
11. La consulta de la URL queda en el registro: el filtro de Caddy no deja solo los `utm_*`, porque borra parámetros por su nombre y no por exclusión. GoatCounter guarda de ella solo el origen y la campaña.
12. El tablero de GoatCounter es público detrás de esa puerta: el superadministrador lo ve sin otra contraseña, y los ajustes y el borrado piden la del usuario del panel de GoatCounter.

## Consecuencias

- No se distinguen personas ni se arman embudos, y no hay país: pedirían un identificador o la IP, y con ellos la advertencia en México y el consentimiento en la UE.
- El idioma tampoco: `goatcounter import` no manda `Accept-Language` a GoatCounter.
- La navegación dentro de la landing no pide la página al servidor si SvelteKit la hace en el cliente: se cuentan sobre todo las entradas (sin probar).
- Lo que Caddy escribe mientras el import no corre no se cuenta: sigue el registro desde su final.
- El aviso de privacidad de cada landing lo dice, en una línea.
- banditore y equipaggio pasaron a las estadísticas de este ADR el 2026-12-21. Los demás repositorios con landing lo hacen cuando el usuario lo indica.

## Descartado

- **Umami (ADR-0292):** su sesión es seudónima por un mes, el script en la página cae en el art. 5(3), y pide Node en producción.
- **Un script en la página, con GoatCounter o Umami:** en México pide la advertencia visible, y en la UE, una exención o el consentimiento.
- **GoAccess:** está en Debian, pero no tiene panel para cambiar la retención ni borrar, y su informe pide un timer.
- **Una instalación central en Equipaggio:** las estadísticas no piden la infraestructura especial que justifica centralizar el correo o el journal, y los datos de cada producto quedan con él.
- **El panel solo por un túnel de `ssh`:** se abría solo desde una PC con la llave de la máquina, y no desde el celular ni desde otra PC.
- **Una página propia del panel del producto, con la API de GoatCounter:** rehace y mantiene lo que GoatCounter ya muestra, con sus ajustes y su borrado.
- **GoatCounter en un subdominio:** la cookie de sesión, `__Host-`, no llega a otro host, así que la única puerta sería la contraseña de GoatCounter, en internet.
- **El país por la IP:** usar la IP pide la advertencia en México y, en general, el consentimiento en la UE.
- **Reemplazar la IP por `0.0.0.0`:** el campo se borra, y GoatCounter no lo necesita.
- **Estadísticas en las apps:** ningún producto pidió medir la app antes del login, y lo de las cuentas está en la base.
