# Transmitir la posición en segundo plano y en reposo

Tema pendiente: **visto en banditore y vettore, sin decidir**. Queda fuera de «Ubicación del
dispositivo» de [transversal.md](../plataformas/transversal.md#ubicación-del-dispositivo), que fija
qué se transmite y no cómo sigue transmitiendo la app con la pantalla apagada.

## Estado (verificado 2026-12-10)

| Quién | Cómo transmite en segundo plano |
| :--- | :--- |
| banditore | Servicio en primer plano de geolocator, con notificación y *wakelock*, y pide la exención de la optimización de batería |
| vettore | Servicio en primer plano propio, de tipo `location`, con *wakelock*; no pide la exención, solo lee si la tiene. En iOS, push silencioso y `BGTaskScheduler` |
| Telegram, cliente de Android | Servicio en primer plano de tipo `location`, con notificación, que pide la posición cada segundo. No pide la exención |
| WhatsApp | No lo documenta. Deja una notificación fija mientras comparte |

Lo medido en banditore, en un Galaxy S10e con Android 12, quieto sobre una mesa: con el servicio
en primer plano y sin la exención, el reposo de Android desactivó el *wakelock* y hubo huecos de 10
a 13 minutos entre posiciones. Con la exención, una hora en batería con la pantalla apagada dio una
posición por minuto, sin un hueco de más de 60 s.

Lo que dice Android: una app en segundo plano recibe la posición unas cuantas veces por hora, y el
servicio en primer plano la exime de ese límite. El reposo suspende la red e ignora los
*wakelocks*, y la documentación no dice que un servicio en primer plano esté exento. Play permite
pedir la exención solo si sin ella la función principal de la app no sirve. Un push de FCM de
prioridad alta despierta a la app con red por un rato.

## Qué hay que decidir

1. En Android, si se pide la exención de batería, o se despierta al dispositivo desde el servidor
   con un push de FCM de prioridad alta cuando le falta un latido.
2. Si la medición sobre la mesa vale para un dispositivo que se mueve: el reposo profundo de
   Android exige que el dispositivo esté quieto.
3. En iOS, cómo sigue transmitiendo una app nativa: ubicación en segundo plano sin pausa
   automática, sin probar en un iPhone. En el navegador del iPhone solo transmite con la página al
   frente.
