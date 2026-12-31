# Las fotos para verificar la identidad de una persona

Tema pendiente: **el servidor, la web, el panel y Flutter están construidos; falta probar con documentos reales y en un
iPhone**. Es la fase 1 de
[verificacion_de_identidad.md](../../equipaggio/docs/planes/verificacion_de_identidad.md) de Equipaggio, que
decide qué va en Canone, en Equipaggio y en cada producto. Aquí está el detalle de la primera: pedir las fotos,
guardarlas y que un operador las revise. Sirve a cualquier producto, y no incluye la videollamada ni el análisis
automático, que son sus fases 2 a 4.

## Estado (verificado 2026-12-31)

El servidor está en `plantilla/server/`, con el
[ADR-0353](../adr/0353-la-verificacion-de-identidad-es-un-modulo-comun-y-cada-producto-declara-lo-suyo-en-verified-py.md)
y «Verificación» de [fastapi.md](../plataformas/fastapi.md#verificación), que dice cómo es. Ningún repositorio lo copió.

La web y el panel están en `plantilla/verification/`, con «Verificación» de
[sveltekit.md](../plataformas/sveltekit.md#verificación). [verification.sh](../scripts/infra/verification.sh) arma con ellos un
producto mínimo y lo prueba entero, con la cámara simulada de Chromium: la persona toma sus fotos, el operador pide una
otra vez y aprueba. Con `serve`, lo deja corriendo y dice en qué dirección, para probarlo a mano. Se probó con Chrome en un
Galaxy S10e: abre la cámara que enfoca, guarda el documento a 2000 × 1333 px, de unos 500 KB, y manda las tres fotos.

Flutter está en `plantilla/verification/flutter/`, con «Verificación» de
[flutter.md](../plataformas/flutter.md#verificación). [verification-app.sh](../scripts/infra/verification-app.sh) arma una app con
él, y con la dirección que da `verification.sh serve`, un APK. Se probó en el mismo teléfono: el permiso negado y dado, la
cámara principal, la foto igual al recuadro, la frontal sin espejo, la cámara apagada al salir de la app y el envío.

Leído en el código de cada repositorio antes de construirlo:

| Repositorio | Lo que ya tiene | Se aprovecha |
| :--- | :--- | :--- |
| consegne | `services/uploads.py`, que recibe, vuelve a codificar, guarda y entrega una foto; cinco fotos por repartidor; la revisión en su panel (`DriverPhotos`, `Photo`, `ReviewCard`); y `PhotoService` en la app, sin usar todavía para esas fotos | `uploads.py`, casi entero, y las tres piezas del panel como modelo |
| posta | Su propio `services/uploads.py`, con el mismo origen y más funciones | Confirma que ese módulo se repite |
| concordia | Estados de una solicitud, con «pedir otra foto»; una cola en su panel; y un campo de archivo en su web, que acepta cualquier imagen guardada | Los estados |
| Los demás | Nada para verificar a una persona | — |

De los once servidores, ocho tienen las cuentas de Canone. concordia, presenze y servizio tienen las suyas, y tendrían
que pasar a las de Canone antes de adoptar esto.

## Cómo funciona

```text
persona: elige país y documento ─▶ acepta el aviso ─▶ toma cada foto ─▶ la revisa ─▶ envía todo
operador: cola ─▶ ve los datos y las fotos ─▶ aprueba · rechaza · pide otra foto
producto: hace lo suyo con el resultado, en la misma transacción
```

| Estado | Qué significa | Sigue |
| :--- | :--- | :--- |
| `draft` | La persona está mandando las fotos | `submitted` |
| `submitted` | Espera al operador | `approved`, `rejected`, `returned` |
| `returned` | El operador pidió otra foto, y dijo cuál y por qué | `submitted` |
| `approved` | Vale hasta su vencimiento, si el producto le puso uno | — |
| `rejected` | No vale, con su motivo | — |

- Una cuenta tiene a lo sumo una verificación abierta. La aprobada sigue valiendo mientras otra espera.
- Dos operadores no deciden lo mismo: el segundo recibe 409. También quien decide sobre fotos que ya cambiaron.
- El operador dice cómo comprobó: por las fotos, en persona o por videollamada.

## Pantallas

| Quién | Pantalla | Qué hace |
| :--- | :--- | :--- |
| Persona | Empezar | País, documento, para qué se piden, y el consentimiento con el enlace al aviso |
| Persona | Tomar la foto | Cámara trasera para un documento y frontal para la cara, con una indicación corta |
| Persona | Revisar la foto | «¿Se lee bien?», con repetir o usar esta |
| Persona | Lista | Qué fotos hay, cuáles faltan, y enviar |
| Persona | Estado | En revisión, aprobada, rechazada con su motivo, o la foto que hay que repetir |
| Operador | Cola | Quién espera y desde cuándo, primero lo más viejo |
| Operador | Revisión | Los datos del perfil, la cara junto a la identificación, las demás fotos, y la decisión |

Una foto se pide al servidor solo cuando el operador la abre, y cada lectura queda en `event_log`.

## Decisiones

Confirmadas por el usuario el 2026-12-30.

| # | Decisión | Por qué | Descartado |
| :--- | :--- | :--- | :--- |
| 1 | El módulo entero del servidor es común: estados, cola, permisos, rutas y borrado. Lo propio de cada producto va en `verified.py` | Un producto lo adopta casi sin programar el servidor, y un arreglo llega a todos | Compartir solo `uploads.py`: cada producto repite lo demás |
| 2 | En la web, la foto se toma con la cámara dentro de la página, `getUserMedia` | No ofrece una imagen guardada, sirve en una computadora y se reúsa en la videollamada | Un campo de archivo con `capture`: en una computadora deja elegir un archivo, y cada navegador lo trata distinto |
| 3 | En Flutter, con el paquete `camera`, dentro de la app y con un marco sobre el documento o la cara | Guía a la persona, elige la cámara frontal o la trasera y es la misma experiencia que en la web | `image_picker`: la pantalla es la de cada teléfono, y Android puede cerrar la app mientras está abierta |
| 4 | Cada producto declara en `verified.py` cuánto guarda las fotos, sin valor por defecto | Cada uno las necesita por un tiempo distinto, y lo justifica en su aviso | Un plazo único: con la cuenta, o 30 días |
| 5 | Las rechazadas y las sin terminar llevan el mismo plazo que las aprobadas | Un rechazo no significa que la persona se fue: puede usar ya el producto, o intentarlo otra vez | Borrarlas a los 30 días |
| 6 | Se prueba primero en una app y una página mínimas, en Canone | No depende de ningún producto, y se prueba en un teléfono real | Probarlo directamente en un producto: lo común nace con su forma |

El resultado se conserva siempre: quién decidió, cuándo y cómo. Una copia de la foto sigue en los respaldos hasta un año.

## Pasos

| # | Qué | Termina cuando |
| :--- | :--- | :--- |
| 1 | Probar con documentos reales, con `verification.sh serve` y el APK de `verification-app.sh` | Se lee la identificación en el panel, o se corrige el tamaño de la foto |
| 2 | Probar en un iPhone, la web y la app | Abre la cámara que enfoca de cerca |

Ningún producto cambia con esto: cada uno lo adopta cuando su dueño lo decida.

## Sin verificar

- Que `getUserMedia` dé detalle suficiente para leer una identificación, en Android y en iPhone: en Android está medido el tamaño,
  y no la lectura. En iPhone, que Safari dé la cámara trasera que enfoca de cerca.
- Qué tamaño de foto hace falta: la web guarda hasta 2000 px por lado, con calidad 90. Se mide con documentos reales.
- Los jobs `verification` y `verification-app` de `infra.yml`: corren los mismos scripts que se corrieron en la máquina de
  pruebas, y no corrieron todavía en GitHub.
- Que `camera` enfoque bien un documento de cerca en teléfonos de gama baja.
- La app de Flutter publicada como PWA: `CameraService` borra la foto con `dart:io`, que no existe en el navegador, y
  `camera_web` puede dar la cámara de foco fijo, como Chrome.
- Que un botón baste como consentimiento «expreso y por escrito». Lo dice un abogado.
