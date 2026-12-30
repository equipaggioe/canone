# Con qué proveedor van los mapas, las direcciones y las rutas

Tema pendiente: **sin decidir**. [transversal.md](../plataformas/transversal.md#mapas) pide MapLibre con
OpenStreetMap, no nombra un servicio de rutas y no dice qué se hace con los datos de Google. Lo abrió la
alineación de Consegne el 2026-12-29, y toca también a cadenza y a navetta.

## Estado (verificado 2026-12-29)

Leído en los términos y las páginas de cada proveedor, y en el código de los tres repositorios. Nada se
probó con una llave ni con direcciones reales. La lectura de los términos no es la de un abogado.

### Qué dice Canone

- [«Mapas»](../plataformas/transversal.md#mapas): teselas vectoriales de OpenFreeMap o propias, MapLibre en
  los clientes, y direcciones de Nominatim consultado desde el servidor.
- No nombra un servicio de rutas, ni dice qué se guarda de lo que responde un proveedor.
- [«Recursos de terceros»](../plataformas/transversal.md#recursos-de-terceros) deja pedir datos a un
  servicio externo, y cargar de su dominio lo que ese servicio exige.
- La [CSP](../plataformas/sveltekit.md#csp) y [stack.md](../stack.md) no tienen nada de Google.

### Qué usa cada repositorio

| Repositorio | Hoy | Guarda de Google | Choca con los términos *(leído en el código)* |
| :--- | :--- | :--- | :--- |
| **cadenza** | Rutas de Google (en auto con tráfico, y a pie); mapas de MapLibre | Distancia, duración, trazado y puntos | Dibuja la ruta de Google sobre MapLibre (`trip_map.dart` de la app y `MonitorMap.svelte` del panel). Guarda distancia y duración. Borra la ruta 30 días después de que **termina** la sesión, así que las coordenadas pueden pasar de 30 días |
| **Consegne** | Todo de Google: mapas, Places, Routes en moto y Navigation SDK | Distancia, duración, coordenadas y `place_id`, sin plazo | Guarda sin plazo coordenadas, distancia y duración. Pide 2 rutas por cotización, y una cada 5 minutos por envío cuando la app no manda el tiempo restante |
| **navetta** | Routes sin tráfico para cada tramo; el panel, con mapa de Google; las apps, `flutter_map` con las teselas de `openstreetmap.org` y una ruta de ejemplo | Trazado, distancia y paradas ajustadas, sin plazo | Supera los 30 días y guarda la distancia. Al pasar el panel a MapLibre, o al mostrar rutas reales en las apps, mostraría datos de Google sobre otro mapa |

El plan de tiempos de navetta, sin construir, guardaría en `segment_duration` las duraciones con tráfico de
Google.

### Qué permite Google

De los [términos generales](https://cloud.google.com/maps-platform/terms), modificados el 2026-08-26, y los
[de cada servicio](https://cloud.google.com/maps-platform/terms/maps-service-terms), el 2026-12-16.

**Mostrar:**

| Qué | ¿Se permite? |
| :--- | :--- |
| Datos de Places o Routes en un mapa de Google | Sí |
| Lo mismo sin ningún mapa, como texto | Sí, con la atribución «Google Maps» (15.1 y 20.1) |
| Lo mismo sobre un mapa que no es de Google, o junto a él en la misma aplicación | No (3.2.3 (e), 15.2 y 20.2) |
| Datos propios, como el GPS del teléfono o una zona dibujada, sobre MapLibre | Sí: no vienen de Google |
| Google en una pantalla y MapLibre en otra, sin mezclar datos | **No está claro**: el texto dice «con o cerca de» |

**Guardar:**

| Dato | ¿Cuánto tiempo? |
| :--- | :--- |
| `place_id` | Sin límite |
| Latitud y longitud de Places, Routes o Navigation SDK | Hasta 30 días seguidos, y se borran |
| Trazado de una ruta | El texto solo nombra latitud y longitud; por ser coordenadas, se entiende que 30 días |
| Distancia y duración de Routes | No: ninguna excepción las permite |
| Dirección elegida en el autocompletado | Para la transacción de ese usuario ([política de Places](https://developers.google.com/maps/documentation/places/web-service/policies)). Reusarla después no está claro |
| Sugerencias, nombres de negocios y reseñas | No |

**Usar:**

| Qué | ¿Se permite? |
| :--- | :--- |
| Calcular en el servidor una distancia, un tiempo o un precio | No se encontró nada que lo prohíba; el límite está en guardar el resultado |
| Comprobar si una coordenada de Places cae en un polígono | No |
| Recrear la navegación de Google Maps | No: para navegar está su Navigation SDK |
| Leer en voz alta los tiempos de viaje | No |
| Entrenar o evaluar una IA con sus datos | No |

**Excepciones que conviene mirar**, sin investigar a fondo:

- **Places UI Kit**, el componente de Google para buscar y mostrar lugares, se puede usar con un mapa que no
  es de Google (16.1), con sus coordenadas 30 días y la atribución que separa lo que es de Google.
- **Address Validation** deja reemplazar lo guardado por lo que el usuario confirma o corrige (1.3). Vale
  solo para esa API.
- **Navigation Connect** deja guardar 30 días distancia, duración y hora de llegada (12.8). Es otro producto,
  no Routes.

### Precios de Google

De su [lista](https://developers.google.com/maps/billing-and-pricing/pricing), primer tramo, por cada 1 000:

| Qué | Precio | Gratis al mes |
| :--- | :--- | :--- |
| Ruta en auto con tráfico (Routes Pro) | US$10 | 5 000 |
| Ruta en moto (Routes Enterprise; [cubre México](https://developers.google.com/maps/documentation/routes/coverage-two-wheeled)) | US$15 | 1 000 |
| Destino de navegación | US$25 | 1 000 |
| Carga de mapa web; en las apps el mapa es gratis | US$7 | 10 000 |
| Autocompletado | US$2,83 | 10 000 |
| Detalle de un lugar (Essentials) | US$5 | 10 000 |

Para Consegne, con los supuestos de su plan: 500 envíos al mes, US$0; 3 000, unos US$210; 10 000, unos
US$920. Aparte, pedir una ruta cada 60 s durante 30 minutos cuesta unos US$0,45 por envío; cada 5 minutos y
como auto, unos US$0,06.

### La ruta y el tiempo que ya paga la navegación

Leído el 2026-12-29 en la documentación de Navigation SDK y en `google_navigation_flutter` 0.11.2; sin probar en un
teléfono. Google cobra el destino al fijarlo, a US$25 por 1 000 pasados los primeros 1 000 del mes, y
[no cobra](https://developers.google.com/maps/documentation/navigation/android-sdk/pricing) iniciar la guía ni los
cambios de ruta por tráfico, cierres o desvíos que siguen. No se encontró un cobro por leer lo que calcula.

| La app puede leer, mientras se navega | Con |
| :--- | :--- |
| Lo que falta, en segundos y metros | `setOnRemainingTimeOrDistanceChangedListener`, `getCurrentTimeAndDistance` |
| El trazado hasta cada destino | `getRouteSegments`, y `setOnRouteChangedListener` para saber cuándo cambió |
| El tráfico por tramos del trazado, solo en Android | `trafficData` de cada segmento |
| El trazado ya recorrido | `getTraveledRoute` |

La app se lo manda a su servidor, y una tienda, un panel o un cliente lo ven sin que el servidor pida la ruta a Routes.
Consegne ya usa así el tiempo; el trazado, todavía no.

| Regla | Consecuencia |
| :--- | :--- |
| [13.1 y 13.2](https://cloud.google.com/maps-platform/terms/maps-service-terms): se puede usar sin un mapa, pero no con uno que no es de Google | El trazado se dibuja solo en un mapa de Google: no arregla el de cadenza sobre MapLibre |
| 13.3: latitud y longitud, 30 días | El trazado se manda y se reemplaza, o se borra a los 30 días |
| Ninguna excepción para la distancia y el tiempo | No se guardan: se muestran mientras dura el viaje |

**Límites:** existe solo con la app abierta navegando, en Android e iOS y no en la web. No da un tiempo antes de salir,
ni desde un punto que no es el del teléfono. No se encontró una cláusula que nombre mandarlo al servidor o mostrárselo a
otro usuario: conviene confirmarlo con Google, porque se leyó solo una parte de los términos.

| Repositorio | Qué le ahorra *(leído, sin medir)* |
| :--- | :--- |
| **Consegne** | Las rutas del tiempo de llegada en Android, y dibujar el camino a la tienda y al cliente |
| **cadenza** | Solo si navega dentro de su app: la hora de salida se calcula antes de navegar, y sigue pidiendo rutas |
| **navetta** | El tiempo a la parada siguiente, si el chofer navega con el SDK. Las rutas fijas de sus paradas siguen aparte |

### Qué hay fuera de Google

| Servicio | Tráfico en vivo en México | ¿Se guardan las rutas? | Gratis | Notas |
| :--- | :--- | :--- | :--- | :--- |
| [Valhalla](https://valhalla.github.io/valhalla/api/route/api-reference/) propio (MIT, datos de OpenStreetMap) | No lo trae: usa [velocidades o cierres](https://raw.githubusercontent.com/valhalla/valhalla/master/docs/docs/speeds.md) que alguien le dé | Sí, con la atribución de OpenStreetMap | Sin límite; hay que operarlo | Mejor ruta, matriz, isócronas, ajuste del GPS a la calle y orden de paradas. Moto en beta |
| [Geoapify](https://www.geoapify.com/routing-api/) (OpenStreetMap) | No: [`traffic=approximated`](https://apidocs.geoapify.com/docs/routing/) solo baja la velocidad de las vías que suelen cargarse | Sí: «you can store and redistribute your results» | 3 000 créditos al día, con uso comercial | Auto, bus y moto |
| Mapbox | Sí ([`driving-traffic`](https://docs.mapbox.com/help/dive-deeper/directions/)) | No ([*Product Terms*](<https://cdn.prod.website-files.com/609ed46055e27a02ffc0749b/6a60463142f6478d57642594_Mapbox%20Product%20Terms%20(July%2021,%202026).pdf>), 1.9 y 2.10.1) | [100 000 peticiones al mes](https://www.mapbox.com/pricing); después, US$2 por 1 000 | Solo consultas que salen de una acción de una persona: sin procesos automáticos. No se encontró que obligue a mostrar la ruta en su mapa |
| TomTom | Sí ([cobertura](https://developer.tomtom.com/routing-api/documentation/tomtom-maps/product-information/market-coverage)) | Casi nada: solo caché en el cliente, según `cache-control` ([términos](https://developer.tomtom.com/terms-and-conditions), por un resumen: falta leerlos) | [20 000 peticiones al mes](https://developer.tomtom.com/pricing) | Tiene modo de moto. Si deja mostrar en otro mapa, sin confirmar |
| Stadia Maps | Perfiles con tráfico en vivo e histórico; cobertura en México sin confirmar | No en el servidor ([términos](https://stadiamaps.com/terms-of-service)). Las direcciones geocodificadas sí, con un plan pago | No revisado | — |
| HERE | La API lo incluye; cobertura de rutas en México sin confirmar | 30 días, en los [términos de 2022](https://www.here.com/en-gb/terms/here-platform-terms-january-2022); vigentes sin confirmar | No revisado | — |

**Direcciones:**

- El Nominatim público [prohíbe el autocompletado](https://operations.osmfoundation.org/policies/nominatim/).
  Para tenerlo sin Google habría que operar [Photon](https://github.com/komoot/photon) o usar un servicio pago.
- En Tijuana, según la cuenta del plan de Consegne, OpenStreetMap tiene unos 12 000 elementos con número de
  casa contra 1 080 000 edificios. Sin repetir: el servicio rechazó la consulta.
- [OpenFreeMap](https://openfreemap.org/tos/) es gratis, con uso comercial y sin garantía de servicio.

### Qué se pierde sin Google

Ninguna función está prohibida en otros mapas: lo restringido son los datos de Google.

| Función | Sin Google |
| :--- | :--- |
| Mapa, marcadores, zonas y trazado | Sí |
| Distancia y tiempo sin tráfico, ajuste del GPS y orden de paradas | Sí, con Valhalla |
| Tráfico en vivo | Solo con un servicio pago, que tampoco deja guardar |
| Autocompletado de direcciones | Sí, con peor cobertura en Tijuana *(sin medir)* |
| Navegación guiada dentro de la app | Posible, con más trabajo |
| Street View, reseñas y fichas de negocios | Sin equivalente abierto comparable |

### Sin confirmar

- La calidad de las rutas y de las direcciones de OpenStreetMap en Tijuana.
- Los términos vigentes de HERE, la documentación de tráfico de Stadia Maps y las cláusulas de TomTom.
- Si Mapbox, TomTom o Stadia Maps dejan mostrar sus rutas en MapLibre.
- Si Places UI Kit sirve en Flutter.

## Qué hay que decidir

1. **La regla de Canone para Google**: cuándo se usa, qué se muestra, qué se guarda, y qué entra en la CSP y
   en `stack.md`.
2. **El servicio de rutas de Canone**: Valhalla propio, Geoapify o ninguno.
3. **Consegne**: ¿sigue con Google? Bloquea las fases 5 a 7 de su alineación.
4. **El cobro de Consegne**: ¿guarda la distancia que lo explica, con el riesgo de que Google suspenda la
   cuenta? Los términos no lo permiten. Bloquea la fase 3.
5. **cadenza**: ¿pasa sus mapas a Google, deja de dibujar la ruta, o cambia de proveedor de rutas?
6. **navetta**: ¿le basta el tráfico habitual de cada hora, o la llegada tiene que reaccionar a un choque o a
   un cierre del momento?
7. Si un abogado, o Google, resuelve los puntos dudosos.
8. **La app que navega**: ¿manda a su servidor lo que falta y el trazado, y el servidor pide una ruta solo cuando nadie
   navega?

## Propuesta, sin confirmar

| Repositorio | Qué usar | Porqué |
| :--- | :--- | :--- |
| **cadenza** | Google, con la ruta en un mapa de Google | Necesita tráfico en vivo: de ahí sale la hora de salida. Mapbox no sirve, porque cadenza guarda la ruta para detectar desvíos |
| **Consegne** | Google | Además de la ruta, necesita direcciones y navegación |
| **navetta** | Valhalla propio con MapLibre; Geoapify para empezar sin operarlo | Las paradas están fijas y el trazado y los kilómetros se guardan. La llegada sale del historial de sus propios viajes, que se puede guardar e incluye el tráfico habitual, pero no un choque del momento ni tiene datos al principio |

Para «Mapas» de Canone:

1. Un producto que usa datos de Google muestra todos sus mapas con Google. Usa Google si necesita tráfico en
   vivo, navegación o autocompletado; si no, MapLibre con OpenStreetMap.
2. Lo de Google que se muestra sin mapa lleva la atribución «Google Maps».
3. Se guarda el `place_id` sin plazo, y las coordenadas, hasta 30 días desde que se piden. Guardar distancia o
   duración exige un ADR del repositorio que acepte el riesgo.
4. La CSP y `stack.md` suman los dominios y los paquetes de Google.
5. Con Navigation SDK, la app manda lo que falta y el trazado cuando cambia, y el servidor pide una ruta solo si no le
   llegan, cada 5 minutos como mucho.

Fuera de Google, las fuentes se podrían combinar, por ejemplo un trazado guardado de Valhalla con un tiempo
con tráfico de TomTom, si sus términos lo dejan.

Antes de decidir conviene probar 20 o 30 direcciones reales en los dos buscadores, y unas 10 rutas de ejemplo
en el servidor público de Valhalla.
