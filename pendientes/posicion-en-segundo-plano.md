# Transmitir la posición en segundo plano y en reposo

Tema pendiente: **visto en banditore y vettore, sin decidir hasta medir**. Queda fuera de
«Ubicación del dispositivo» de [transversal.md](../plataformas/transversal.md#ubicación-del-dispositivo),
que fija qué se transmite (20 m, 5 s, latido de 60 s, contacto de 70 s) y no cómo sigue
transmitiendo la app con la pantalla apagada. Este archivo junta todo lo que se averiguó, de
varias sesiones, y el plan para cerrarlo midiendo; se borra cuando canone escriba la regla.

**Objetivo:** que la posición llegue en segundo plano y en reposo como en la ubicación en tiempo
real de WhatsApp: sin huecos de más de 70 s, el plazo de contacto, con la solución más barata
que lo logre.

## Estado (verificado 2026-12-11)

| Punto | Estado |
| :--- | :--- |
| Qué se transmite | Decidido y escrito en canone (ADR-0294, ADR-0295) y aplicado en banditore (ADR-0092, ADR-0093) |
| Cómo se sigue transmitiendo en reposo | Sin decidir. Ninguna solución sin la exención de batería está medida |
| Decisión del desarrollador | Probar primero sin la exención, como hacen Telegram y vettore, porque sería lo más barato. El push (FCM) queda aparte por ahora |
| banditore mientras tanto | Sigue pidiendo la exención con el diálogo directo (su ADR-0043), lo único medido que funciona |
| La prueba | Planeada, sin construir: falta lo que se le pidió al desarrollador (ver «Lo que falta para empezar») |

## Lo medido

Todo en un Samsung Galaxy S10e (SM-G970F, Android 12), con banditore, el 2026-10-05, por adb
inalámbrico y contra el servidor local. Registrado en `docs/arquitectura/mobile-vendor/30_pendientes.md`
de banditore (hallazgos 1 y 2) y en su ADR-0043.

| Condición | Resultado |
| :--- | :--- |
| Servicio en primer plano de geolocator con *wakelock*, sin la exención, quieto sobre una mesa, en batería y con la pantalla apagada | Android entra en reposo y desactiva el *wakelock* (`GeolocatorLocationService:Wakelock DISABLED` en `dumpsys power`). En 30 min llegaron posiciones a las 07:34, 07:44, 07:56 y 08:02: huecos de 10 a 13 min |
| Lo mismo, en el cargador | 3 h 40 min sin un hueco de más de 60 s: cargando, Android no entra en reposo. El cargador inalámbrico cuenta como cargador |
| Con la exención (`dumpsys deviceidle whitelist +<paquete>`, lo mismo que «Sin restricciones» en los ajustes), reposo profundo forzado | Una posición por minuto durante 10 min. Al quitarle la exención, ninguna en 6 min |
| Con la exención pedida con el diálogo del sistema, 1 h en batería con la pantalla apagada | 61 posiciones, sin un hueco de más de 60 s |
| Batería, 1 h de venta con la pantalla apagada | Con la exención, del 89 % al 81 %. Sin ella, del 100 % al 93 % en unos 45 min |

**Lo que no se midió:** el teléfono en movimiento, un Android 14 o más nuevo, otra marca,
vettore, Telegram y WhatsApp en reposo, y cuánta batería cuesta recibir todas las lecturas sin
el filtro de distancia del sistema (lo pide el ADR-0295).

## Lo que dicen las plataformas

### Android

| Tema | Lo que dice la documentación |
| :--- | :--- |
| App en segundo plano sin servicio | Recibe la ubicación «solo unas cuantas veces por hora». El servicio en primer plano la exime de ese límite |
| Reposo (Doze) | Empieza con el teléfono desenchufado, quieto y con la pantalla apagada. Suspende la red e ignora los *wakelocks*. No dice nada sobre los servicios en primer plano ni sobre el GPS, y pide no usar un servicio en primer plano solo para evitar el reposo |
| Grupos de espera (*standby buckets*) | Una app con un servicio en primer plano está en el grupo «activo». Una app con la exención queda fuera de las restricciones por grupo |
| Exención de batería | La lista de casos aceptables acepta las apps de seguridad y las de la familia, y rechaza la mensajería que puede usar FCM. La ubicación compartida no está en la lista |
| Arrancar un servicio en primer plano desde segundo plano (Android 12+) | Prohibido salvo excepciones. Entre ellas: un push de prioridad alta, una transición de geocerca y que el usuario haya desactivado la optimización de batería de la app |
| Android 14+ | Un servicio de tipo `location` no se puede crear desde segundo plano (`SecurityException`), salvo con `ACCESS_BACKGROUND_LOCATION`. Según vettore (`df363e2`), declarar un tipo sin su permiso concedido es una `SecurityException` que mata el proceso |
| FCM de prioridad alta | Despierta al teléfono y le da red y *wakelocks* por «unos segundos», sin un plazo. Lo baja a prioridad normal si la app no muestra notificaciones visibles, según los últimos 7 días |

### Google Play

| Tema | Lo que dice |
| :--- | :--- |
| Exención con el diálogo directo (`ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`) | Necesita el permiso `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, restringido por política: solo si sin la exención «se afecta la función principal de la app». No tiene formulario |
| Llevar al usuario a la lista general de batería (`ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS`) | No necesita el permiso y la política no aplica. El usuario tiene que buscar la app en la lista, y en Samsung esa pantalla cambia entre versiones (por eso banditore la descartó en su ADR-0043) |
| Servicio en primer plano de ubicación | Tiene que ser «iniciado por el usuario y temporal». En Play Console se declara con el caso de uso «Acción de compartir la ubicación iniciada por el usuario», una descripción, el impacto si se aplaza o se interrumpe, y un video |
| `ACCESS_BACKGROUND_LOCATION` | Formulario aparte con un video de 30 s o menos, y un aviso propio en la app **antes** de pedir el permiso, que diga «ubicación», «en segundo plano» y la función. Puede rechazarse si basta el servicio arrancado con la app al frente. Sin probar si la venta de banditore sigue con «solo mientras se usa» |

### iOS

Nada de esto se probó en un iPhone; ningún repo tiene hoy app nativa de iOS.

| Tema | Lo que dice la documentación |
| :--- | :--- |
| Seguir transmitiendo | `UIBackgroundModes` con `location`, `allowsBackgroundLocationUpdates = true` y empezar con la app al frente. El sistema mantiene la app corriendo y muestra el indicador azul |
| iOS 17+ | `CLBackgroundActivitySession`, que también se crea con la app al frente |
| Pausa automática | `pausesLocationUpdatesAutomatically` viene en `true`, y una pausa corta la ubicación hasta que se vuelva a abrir la app: hay que ponerla en `false` |
| Reposo | No hay un equivalente documentado al Doze: mientras la ubicación siga activa, la app sigue corriendo |
| Red en segundo plano | Las páginas leídas no lo dicen |
| Arrancar desde segundo plano | En vettore, `location_stream` no arranca desde segundo plano en iOS y devuelve `pending` (su ADR-0011); usa push silencioso y `BGTaskScheduler`, que es oportunista |
| Navegador del iPhone | Solo transmite con la página al frente |

## Lo que hacen otras apps

Código leído el 2026-12-11; ninguna se midió.

| App | Servicio | *Wakelock* | Exención | Otros |
| :--- | :--- | :--- | :--- | :--- |
| Telegram (`LocationSharingService.java`, `AndroidManifest.xml`) | En primer plano, tipo `location`, pide la posición cada segundo | No en ese servicio | No la pide: no está en su manifiesto ni en `org/telegram/messenger` | Sin `ACCESS_BACKGROUND_LOCATION`. La ubicación en vivo dura un plazo fijo |
| OwnTracks (`ui/status/BatteryOptimizingIntents.kt`) | En primer plano | — | En la versión de Play lleva a la lista general de batería, sin el permiso, porque Play no le deja abrir el diálogo directo. En la de F-Droid declara el permiso y abre el diálogo | Pantalla de estado que muestra si falta la exención |
| Traccar Client (`TrackerExtensions.kt`, `WakeLockHolder.kt`) | En primer plano, tipo `location` | Opcional (`wakeLock = false` por defecto), `PARTIAL_WAKE_LOCK` mientras rastrea | La primera vez que se activa el rastreo abre la lista general de batería, sin el permiso, y no vuelve a preguntar | `ACCESS_BACKGROUND_LOCATION`, `ACTIVITY_RECOGNITION`, `RECEIVE_BOOT_COMPLETED`, cola de posiciones sin red, detección de parada, latido apagado por defecto |
| Home Assistant (en Play) | En primer plano en el «modo de alta precisión» | — | Declara el permiso y abre el diálogo directo | `ACCESS_BACKGROUND_LOCATION` |
| Element X (en Play) | En primer plano para la ubicación en vivo | — | Declara el permiso en la versión de Play; si el diálogo falla, abre la lista general | Lo usa para sincronizar con el servidor |
| GPSLogger | — | — | Declara el permiso | Sin revisar más |
| Pasarela de Equipaggio (`GatewayService.kt`) | En primer plano, tipo `remoteMessaging`, `START_STICKY`, arranque con el teléfono | No | Declara el permiso | Sin probar en el S10e con la pantalla apagada |
| WhatsApp | No es abierto. Deja una notificación fija mientras comparte, la marca de un servicio en primer plano. En iOS pide la ubicación «siempre» | — | No se sabe | No documenta cómo lo hace |
| Signal | No tiene ubicación en tiempo real | — | — | — |

**Conclusión de la lectura:** todas usan el servicio en primer plano. Las que viven de rastrear
(OwnTracks, Traccar, Home Assistant) además le piden la exención al usuario. Telegram es la
excepción, con una ubicación en vivo de plazo fijo. Que Telegram transmita sin huecos en reposo
no lo muestra ninguna medición conocida.

## banditore y vettore hoy

| | banditore (app de vendedor) | vettore |
| :--- | :--- | :--- |
| Servicio | El de geolocator, con su notificación, arrancado al empezar la venta con la app al frente | `LocationStreamService` propio, tipo `location`, `START_STICKY`, que aloja un `FlutterEngine` propio. Dentro corre geolocator con su notificación |
| *Wakelock* | Sí (`enableWakeLock: true`) | No: ni su servicio ni geolocator |
| Exención | La pide con el diálogo directo en cada venta, si falta (ADR-0043) | No la pide: solo lee si la tiene, para su diagnóstico |
| Quién inicia | El vendedor | A veces el usuario (compartir ubicación); a veces nadie: una orden a distancia por push (`location_stream`), una geocerca o el rastreo continuo (`location_track`) |
| Permisos | Fina, aproximada, en segundo plano, servicio en primer plano y de ubicación, notificaciones, `WAKE_LOCK`, `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS` | `ACCESS_BACKGROUND_LOCATION` |
| Captura | Todas las lecturas cada 5 s, sin filtro de distancia; la app aplica los 20 m y el latido de 60 s (ADR-0093) | Filtro de distancia nativo de 20 m, piso de 10 s, latido de 60 s, con `hb` sin coordenadas («vivo, sin fix», su ADR-0032) |
| Sin red | No acumula: el siguiente envío lleva la posición de ese momento | Guarda en disco y sube todo al volver la red |
| En reposo | Medido: con la exención, sin huecos; sin ella, de 10 a 13 min | Sin medir. Sus docs marcan `LocationStreamService` como «sin verificar en teléfono real» |

Lo que resolvió el trabajo largo de vettore no es el reposo, sino que el rastreo arrancado por
un push sobreviva con la app cerrada: el isolate del push moría y se llevaba el servicio de
geolocator. Hubo tres intentos (`13a8c4a`, 2026-08-22) y un error de punto de entrada que dejaba
la notificación puesta sin rastreo. Su código anota que, con la optimización de batería activa
(viene activa de fábrica), el sistema baja la prioridad del push y no deja arrancar el servicio
(`ForegroundServiceStartNotAllowedException`). Sigue abierto en sus docs
(`docs/arquitectura/mobile/30_riesgos_y_glosario.md`): con el supervisado en reposo, una orden
`location_stream` queda en `sent` aunque el push vaya con prioridad alta, y la causa está sin
confirmar.

Otros repos que transmiten posición: consegne manda por tiempo (cada 5 s con un envío, cada
30 s sin él) con servicio en primer plano, y en iPhone solo con la página abierta. cadenza y
navetta se nombraron como futuros usuarios de `LocationReporter`.

## Opciones vistas

| Opción | A favor | En contra | Estado |
| :--- | :--- | :--- | :--- |
| A. Solo el servicio en primer plano (Telegram, vettore) | No se pide nada al usuario ni a Play | En el S10e quieto, huecos de 10 a 13 min | Es la que el desarrollador quiere probar primero |
| B. Servicio con *wakelock* | Barato | En reposo Android lo desactiva (medido) | Se prueba como variante |
| C. Servicio y exención con el diálogo directo (banditore) | Medida: sin huecos | Permiso restringido en Play, a justificar como «función principal» | Control de la prueba |
| D. Servicio y exención por la lista general de batería (OwnTracks, Traccar) | Sin el permiso restringido | El usuario tiene que encontrar la app en la lista | Propuesta sin confirmar |
| E. Servicio y push de FCM cuando faltan 70 s de contacto | No pide la exención | Firebase en el servidor; el push sin notificación visible pierde prioridad en días; la ventana es corta y sin plazo; el GPS en reposo sin documentar; vettore no resolvió así su caso | Aparte por decisión del desarrollador; quizás como último recurso |
| Alarmas que Android deja correr en reposo | — | Limitadas a una cada varios minutos | Descartada |

Propuestas de regla que el desarrollador no aceptó, y quedan como registro:

- Escribir ya en canone el servicio más la exención por la lista general, respaldado por la
  medición del S10e y por OwnTracks y Traccar. Respuesta: no adivinar, medir primero.
- Separar dos preguntas: quién inicia la transmisión (decide permisos y arranque) y si
  transmitir es la función principal de la app (decide la exención). Con eso vettore quizás
  califique para la exención como app de seguridad familiar, y la exención quizás resuelva su
  arranque desde un push. Lectura de la documentación, sin comprobar.

Hipótesis sin comprobar:

- El reposo profundo exige quietud, así que un vendedor caminando quizás tenga menos huecos.
  Pero uno parado una hora en una esquina, con el teléfono en el bolsillo o sobre el carrito, es
  el caso de la mesa.
- Algunos fabricantes (Samsung, Xiaomi) cortan apps aunque tengan la exención.
- El latido de banditore y de vettore es un `Timer` de Dart: si la CPU duerme, no corre aunque
  el servicio siga vivo.

## Plan de medición

Una app de prueba propia, para aislar el mecanismo de los servidores y del resto de cada repo,
con el mismo stack que banditore (Flutter y geolocator 14). Propuesta sin confirmar de cómo se
construye: que distinga tres cosas que el reposo puede cortar por separado.

| Qué se anota | Dónde | Qué responde |
| :--- | :--- | :--- |
| La hora de cada lectura que entrega el sistema | Archivo en el teléfono | Si el GPS sigue entregando en reposo |
| La hora de cada disparo de un `Timer` de 60 s | Archivo en el teléfono | Si la CPU corre (el latido) |
| La hora de cada envío que llega | Receptor en la red local, en la PC | Si hay red |

Cada lectura se manda al receptor apenas llega, con un piso de 5 s, y el `Timer` manda un
latido. El receptor es un servidor HTTP en Python que anota la hora de llegada, y un script
cuenta los huecos de más de 70 s y el más largo en cada una de las tres series.

| Variante | Qué es |
| :--- | :--- |
| A | Servicio en primer plano de tipo `location`, sin *wakelock* ni exención: como Telegram y vettore |
| B | A con *wakelock*: banditore sin la exención |
| C | B con la exención: el control |

| Condición | Cómo | Duración |
| :--- | :--- | :--- |
| Reposo forzado | `adb shell dumpsys battery unplug` y `adb shell dumpsys deviceidle force-idle`; al terminar, `deviceidle unforce` y `battery reset` | 1 h |
| Reposo natural | Sobre la mesa, desenchufado, fuera del cargador inalámbrico y con la pantalla apagada | 1 h |
| Caminando | El desarrollador con el teléfono en el bolsillo | 30 min |

Cada variante lleva 2 h 30, unas 7 h 30 las tres. Durante cada corrida se registran
`dumpsys deviceidle get deep`, `dumpsys power` (el estado del *wakelock*) y
`am get-standby-bucket <paquete>`. Los ajustes de batería de Samsung, como «Poner apps en
suspensión», quedan de fábrica, para medir lo que vería un usuario: el resultado vale para ese
teléfono y esa versión.

Aparte:

| Prueba | Qué responde |
| :--- | :--- |
| WhatsApp con la ubicación en tiempo real, en reposo forzado, mirada desde otro teléfono (1 h) | Si WhatsApp transmite en reposo |
| `dumpsys deviceidle whitelist` y `dumpsys activity services com.whatsapp` mientras comparte | Si tiene la exención (a veces la da el fabricante) y qué servicio usa |
| vettore tal cual, en reposo forzado, si el desarrollador quiere | Si su solución real transmite sin la exención |
| Las variantes que funcionen, en un Android 14 o más nuevo | Si el resultado depende de la versión |

### La app de prueba se guarda

Propuesta sin confirmar: la app, el receptor y el script que cuenta los huecos van en un repo
propio, `E:\Git\sonda-posicion`, con git local y con remoto solo si el desarrollador lo quiere.
No van en canone, que no es una aplicación, ni en el scratchpad de una sesión, que se borra.

Se guardan porque la medición se va a repetir:

| Cuándo | Por qué |
| :--- | :--- |
| Con un Android 14 o más nuevo, o con otra marca | Un resultado vale solo para el teléfono y la versión en que se midió |
| Con cada versión nueva de Android | Android cambia las reglas del reposo y del segundo plano |
| En iOS, cuando haya un Mac | La misma prueba para la parte que hoy está sin probar |
| Antes de cambiar la regla que salga de aquí | Para medir en vez de suponer |

La alternativa es borrarla al terminar esta medición y rehacerla cuando haga falta.

### Lo que falta para empezar

Pedido al desarrollador el 2026-12-11, sin respuesta todavía:

| # | Qué | Detalle |
| :--- | :--- | :--- |
| 1 | Dónde va la app de prueba | Ver «La app de prueba se guarda» |
| 2 | Los teléfonos | Si sigue disponible el S10e y si hay uno con Android 14 o más nuevo, con modelo y versión |
| 3 | La red | El teléfono y la PC en la misma Wi-Fi; Windows pide abrir el puerto del receptor la primera vez |
| 4 | adb inalámbrico | El desarrollador lo empareja (Opciones de desarrollador → Depuración inalámbrica → Vincular con código) y pasa el código y el puerto. Por cable el teléfono carga y no entra en reposo. adb está en `D:\Android\platform-tools` |
| 5 | WhatsApp y vettore | Dos teléfonos con WhatsApp. Para vettore, su servidor y dos cuentas, una que supervisa y otra supervisada |

## Qué hay que decidir con el resultado

1. Si A no tiene huecos: el servicio en primer plano solo, sin exención.
2. Si solo C no los tiene: la exención, y si se pide con el diálogo directo o con la lista
   general de batería. Si WhatsApp tiene la exención, el mismo argumento que WhatsApp.
3. Si WhatsApp transmite en reposo sin la exención y A no: estudiar qué más hace antes de
   escribir nada.
4. Arrancar la transmisión sin el usuario (una orden a distancia, una geocerca): aparte,
   después, con el push.
5. iOS: ubicación en segundo plano sin pausa automática, sin probar en un iPhone.
6. Dónde se escribe: la regla en `transversal.md` o en `flutter.md` y `android.md`, y si
   `LocationReporter` pasa a la plantilla para que consegne, cadenza y navetta no lo reescriban.

## Fuentes

- Android: [Background Location Limits](https://developer.android.com/about/versions/oreo/background-location-limits),
  [Doze and App Standby](https://developer.android.com/training/monitoring-device-state/doze-standby),
  [App Standby Buckets](https://developer.android.com/topic/performance/appstandby),
  [Foreground service types](https://developer.android.com/develop/background-work/services/fg-service-types),
  [Restrictions on starting a foreground service from the background](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start),
  [Background location](https://developer.android.com/develop/sensors-and-location/location/background),
  [`Location`](../fuentes/android/location.md).
- FCM: [Message priority](https://firebase.google.com/docs/cloud-messaging/android/message-priority).
- Play: [Servicios en primer plano](https://support.google.com/googleplay/android-developer/answer/13392821?hl=es-419),
  [Ubicación en segundo plano](https://support.google.com/googleplay/android-developer/answer/9799150?hl=es-419),
  [Permisos y API que acceden a información sensible](https://support.google.com/googleplay/android-developer/answer/9888170).
- iOS: [Handling location updates in the background](https://developer.apple.com/documentation/corelocation/handling-location-updates-in-the-background),
  [`allowsBackgroundLocationUpdates`](https://developer.apple.com/documentation/corelocation/cllocationmanager/allowsbackgroundlocationupdates),
  [`pausesLocationUpdatesAutomatically`](https://developer.apple.com/documentation/corelocation/cllocationmanager/pauseslocationupdatesautomatically),
  [`CLBackgroundActivitySession`](https://developer.apple.com/documentation/corelocation/clbackgroundactivitysession).
- Telegram: [`LocationSharingService.java`](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/java/org/telegram/messenger/LocationSharingService.java),
  [`AndroidManifest.xml`](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/AndroidManifest.xml).
- OwnTracks: [`owntracks/android`](https://github.com/owntracks/android), `project/app/src/gms/` y
  `src/oss/`, `ui/status/BatteryOptimizingIntents.kt`.
- Traccar Client: [`traccar/traccar-client`](https://github.com/traccar/traccar-client),
  `TrackerExtensions.kt` y `WakeLockHolder.kt`.
- Home Assistant: [`home-assistant/android`](https://github.com/home-assistant/android),
  `common/util/ContextExt.kt`. Element X: [`element-hq/element-x-android`](https://github.com/element-hq/element-x-android),
  `libraries/push/impl/battery/BatteryOptimization.kt`.
- WhatsApp, lo observable: [Guiding Tech](https://www.guidingtech.com/fix-whatsapp-live-location-not-updating-on-android-and-iphone/).
