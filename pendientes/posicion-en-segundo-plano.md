# Transmitir la posición en segundo plano y en reposo

Tema pendiente: **visto en banditore y vettore, sin decidir hasta medir**. Queda fuera de
«Ubicación del dispositivo» de [transversal.md](../plataformas/transversal.md#ubicación-del-dispositivo),
que fija qué se transmite y no cómo sigue transmitiendo la app con la pantalla apagada. Lo que
busca es que la posición llegue en segundo plano y en reposo sin huecos de más de 70 s, el plazo de
contacto, con la solución más barata que lo logre.

## Estado (verificado 2026-12-11)

| Quién | Cómo transmite en segundo plano |
| :--- | :--- |
| banditore | Servicio en primer plano de geolocator, con notificación y *wakelock*, y pide la exención de la optimización de batería con el diálogo directo |
| vettore | Servicio en primer plano propio, de tipo `location`, que aloja un motor de Flutter para que el rastreo arrancado por un push no muera con él. Sin *wakelock* y sin pedir la exención. Sus docs marcan `LocationStreamService` como sin verificar en un teléfono, y tienen abierto que con el teléfono en reposo una orden de ubicación en vivo queda en `sent` |
| Telegram, cliente de Android | Servicio en primer plano de tipo `location`, que pide la posición cada segundo. No pide la exención. La ubicación en vivo dura un plazo fijo |
| OwnTracks | Servicio en primer plano. En la versión de Play lleva al usuario a la lista general de batería, sin declarar el permiso; en la de F-Droid, abre el diálogo directo |
| Traccar Client | Servicio en primer plano y `ACCESS_BACKGROUND_LOCATION`, *wakelock* opcional y cola de posiciones sin red. Al activar el rastreo abre la lista general de batería, sin el permiso |
| Home Assistant y Element X | Declaran el permiso de la exención en sus versiones de Play |
| WhatsApp | No lo documenta. Deja una notificación fija mientras comparte |

Lo medido en banditore, en un Galaxy S10e con Android 12, quieto sobre una mesa: con el servicio
en primer plano y sin la exención, el reposo de Android desactivó el *wakelock* y hubo huecos de 10
a 13 minutos entre posiciones. Con la exención, una hora en batería con la pantalla apagada dio una
posición por minuto, sin un hueco de más de 60 s. Ninguna medición conocida muestra que Telegram o
vettore transmitan sin huecos en reposo.

Lo que dice Android: una app en segundo plano recibe la posición unas cuantas veces por hora, y el
servicio en primer plano la exime de ese límite. El reposo suspende la red e ignora los
*wakelocks*, y la documentación no dice que un servicio en primer plano esté exento. Play permite
pedir la exención con el diálogo directo solo si sin ella la función principal de la app no sirve;
llevar al usuario a la lista general de batería no necesita el permiso.

## Plan de medición

Una app de prueba con tres variantes, para aislar el mecanismo de los servidores de cada
repositorio. Cada una anota en el teléfono la hora de cada lectura y de cada envío, y un receptor
en la red local anota la hora de cada envío que llega.

| Variante | Qué es |
| :--- | :--- |
| A | Servicio en primer plano de tipo `location`, sin *wakelock* ni exención: como Telegram y vettore |
| B | A con *wakelock*: banditore sin la exención |
| C | B con la exención: el control |

Cada variante se mide con el reposo forzado (`dumpsys battery unplug` y `deviceidle force-idle`)
durante 1 h, en reposo natural sobre una mesa, desenchufado y con la pantalla apagada, durante 1 h,
y caminando durante 30 min, por adb inalámbrico para que el teléfono no cargue. Se cuentan los
huecos de más de 70 s y el más largo, en las lecturas y en lo que llegó. Aparte, WhatsApp con la
ubicación en tiempo real en reposo forzado, mirada desde otro teléfono, y si está en
`dumpsys deviceidle whitelist`.

## Qué hay que decidir con el resultado

1. Si A no tiene huecos: el servicio en primer plano solo, sin exención.
2. Si solo C no los tiene: la exención, y si se pide con el diálogo directo o con la lista general
   de batería.
3. Si WhatsApp transmite en reposo sin la exención y A no: estudiar qué más hace antes de escribir
   nada.
4. Arrancar la transmisión sin el usuario (una orden a distancia, con un push): aparte, después.
5. iOS: ubicación en segundo plano sin pausa automática, sin probar en un iPhone.
