# Los cierres de VS Code por falta de memoria

Tema pendiente: **la causa está confirmada. La segunda paginación está aplicada; el tope de WSL y el workspace no están aplicados.** Con cuatro ventanas de VS Code y Claude Code, las ventanas se ponen grises o se cierran. Windows agota la memoria comprometida, y lo que la llena son los analizadores de Dart y WSL, no VS Code ni Claude Code.

El objetivo es que las cuatro ventanas trabajen estables. Reducir ventanas o desactivar extensiones, la GPU, Defender o servicios no es una solución inicial.

## Estado (verificado 2027-01-02, 06:20)

| Qué | Estado |
| :--- | :--- |
| Causa de los cierres con `e0000008` | Confirmada: falta de memoria comprometida (RAM más paginación) |
| Quién la consume | Confirmado por los eventos 2004 de Windows: Dart, WSL y, a ratos, el emulador de Android y Java |
| Por qué el analizador de `consegne` pide 4,7 GB | Por tener los paquetes separados: con un pub workspace, una copia pidió 2,3. Falta saber por qué `raccolta`, con la misma estructura, pide 1,8 |
| Quién arranca WSL | Las sesiones de Claude Code: en los 9 avisos revisados había órdenes de `wsl` suyas en los 12 minutos previos, a menudo de varios repositorios a la vez |
| Quién arranca el emulador y Gradle | Sin confirmar. Lo probable son también esas sesiones |
| Los runners de Windows de este equipo | Descartados: ningún job coincide con los 30 avisos |
| Los otros 64 volcados, que no son de memoria | Sin causa. Ver [La otra familia de fallos](#la-otra-familia-de-fallos) |
| Paginación | Aplicada: la segunda, en E:, vale desde el reinicio de las 05:32. El límite pasó de 31,7 a 39 GB |
| `.wslconfig` | No existe. Lo escribe Consola |

## La máquina

| Qué | Valor |
| :--- | :--- |
| Sistema | Windows 10 Pro N, 19045; i9; ~16 GB de RAM |
| Discos físicos | Crucial CT960M500 (960 GB) y Samsung MZVLB256 (256 GB), los dos SSD |
| Espacio libre | C: 10,5 de 128 GB; D: 17,5 de 109,8; E: 8,8 de 894,3 |
| Paginación | Automática, solo en C:. Asignada 13 463 MB, en uso 2 870, pico 3 477 |
| VS Code | 1.151.1 desde el 1 de enero; antes, 1.147.0 |
| Claude Code | 2.1.357, una sesión por ventana: `vettore`, `raccolta`, `canone` y `consegne` |
| WSL | Una distro, `testing`, versión 2: la de [pruebas.md](../plataformas/pruebas.md). Está en `E:\testing\wsl` y su disco ocupa 49,7 GB |
| `E:\pagefile.sys` | 13,5 GB, del 2026-11-23. Windows no la usa: solo nombra la de C: |
| Flutter | `D:\flutter` |

## Por qué es la memoria

- `main.log` del 2026-12-31 a las 18:50:52: `renderer process gone (reason: oom, code: -536870904)`. Ese número es `0xe0000008`, que Chromium define como [falta de memoria](https://chromium.googlesource.com/chromium/src/+/711ab9bc/base/allocator/partition_allocator/oom.h).
- `KERNELBASE.dll` es solo desde donde se lanza la excepción.
- Los volcados guardan el límite y lo disponible. El límite fue siempre 31,67 GB. Las peticiones que fallaron eran de 1 KB a 2 MB: faltaba memoria en todo el sistema.
- Tres volcados (12-26 21:30, 12-31 00:40 y 01-01 23:17) registran `create-file-mapping|1455`, el error de Windows por paginación insuficiente.
- El límite no pasa de ahí porque la paginación automática [crece hasta un octavo del volumen](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file): en C:, unos 16 GB.

| Caída | Proceso | Disponible |
| :--- | :--- | ---: |
| 2026-11-21 19:53 | Ventana | 10,4 MB |
| 2026-12-29 14:52 | Proceso gráfico | 3,0 MB |
| 2026-12-31 00:40 | Ventana | 5,8 MB |
| 2026-12-31 18:50 | Ventana (pid 5516) | 0 MB |
| 2026-12-31 18:50 | Ventana (pid 12808) | 0 MB |
| 2027-01-02 00:30:18 | Ventana (pid 13276) | 2,1 MB |

El cierre de las cuatro ventanas del 2027-01-02:

| Hora | Qué pasó |
| :--- | :--- |
| 00:03:16 | Aviso 2004 |
| 00:07:17 | Aviso 2004 |
| 00:07:24 | El proceso de las terminales (`ptyHost`) deja de responder |
| 00:08:23 | `ptyHost` y el Extension Host de la ventana 2 terminan con `-36863`: se cierran solos porque el capturador de fallos no responde, y no queda volcado |
| 00:09:15 | Aviso 2004 |
| 00:10:02 a 00:10:32 | Ventanas sin respuesta |
| 00:10:33 | Se cierra todo; VS Code abre de nuevo a las 00:12:58 |

El informe inicial hablaba de un segundo `e0000008` a las 00:15. No hay volcado, evento ni línea de registro a esa hora.

## Mediciones

### Procesos, a las 01:16

Cinco minutos después de abrir VS Code, con las cuatro ventanas. La salida completa está en `%AppData%\Code\logs\diagnostico-memoria.txt`. Es memoria comprometida, y solo de los 40 procesos mayores, que suman 19,0 GB (18 997 MB).

| Programa | Procesos | MB |
| :--- | ---: | ---: |
| `dart.exe`, el analizador | 4 | 9 936 |
| `Code.exe` | 17 | 4 723 |
| `claude.exe`, el de la app de escritorio y el de Claude Code | 7 | 1 456 |
| Vivaldi | 4 | 846 |
| `dartvm.exe` | 4 | 620 |
| Firefox | 2 | 607 |
| `MsMpEng.exe`, Defender | 1 | 570 |
| `msedgewebview2.exe` | 1 | 239 |

WSL y el emulador no estaban entre esos 40.

| Ventana | Analizador de Dart, MB | Claude Code, MB | Paquetes Dart |
| :--- | ---: | ---: | :--- |
| `consegne` | 4 857 | 197 | `mobile-driver`, `mobile-seller`, `packages/mobile` |
| `vettore` | 2 171 | 168 | `mobile` y sus dos plugins |
| `raccolta` | 1 870 | 170 | `mobile-customer`, `mobile-staff`, `packages/mobile` |
| `canone` | 1 038 | 195 | Plantillas y comprobaciones |

- Ningún repositorio usa un pub workspace: cada paquete se resuelve por separado.
- Las tres aplicaciones comparten el mismo `analysis_options.yaml` en sus apps y en `packages/mobile`, que activa `riverpod_lint` 3.2.0 como complemento del analizador.
- El `analysis_options.yaml` de la raíz de `canone`, que excluye las plantillas, es del 2027-01-02 a las 00:42. El 1 038 es posterior.

### WSL, a la 01:28

`hcsdiag list` mostró una sola máquina virtual, de WSL. A la 01:20, `wsl -l -v` daba `testing` detenida.

Entre las 00:27 y las 00:47, `vmmem` tuvo siete pid distintos. Cuadra con que WSL apaga la distro cuando no queda una sesión abierta ([runner.md](../plataformas/runner.md#wsl)) y cada prueba la vuelve a arrancar.

### Avisos de memoria agotada de Windows

Evento 2004 de `Resource-Exhaustion-Detector`, con los tres procesos que más memoria virtual tenían: nombre, pid y GB. Son los 30 más recientes, porque la consulta pidió ese tope: antes del 29 de diciembre puede haber más. Un `dart` de esta lista puede ser el analizador u otra orden, como `build_runner`.

| Fecha y hora local | 1.º | 2.º | 3.º |
| :--- | :--- | :--- | :--- |
| 2026-12-29 19:51:16 | java (26808) 3,8 | dart (22768) 3,8 | vmmem (23744) 2,6 |
| 2026-12-31 00:49:11 | vmmem (20324) 7,7 | dart (16064) 3,3 | dart (1576) 2,7 |
| 2026-12-31 01:03:20 | vmmem (20324) 7,1 | dart (16064) 5,5 | dart (1576) 1,4 |
| 2026-12-31 01:05:48 | vmmem (20324) 7,1 | dart (17420) 6,1 | dart (1576) 1,4 |
| 2026-12-31 01:25:23 | dart (17420) 4,2 | vmmem (20324) 3,9 | dartaotruntime (13192) 3,2 |
| 2026-12-31 03:01:08 | dart (10376) 5,4 | dartaotruntime (20248) 2,9 | java (20372) 1,5 |
| 2026-12-31 04:18:07 | dart (19124) 5,1 | vmmem (15128) 3,6 | dart (20428) 1,4 |
| 2026-12-31 06:13:51 | dart (20324) 4,9 | dartaotruntime (18728) 3,3 | dart (21608) 2,3 |
| 2026-12-31 18:33:16 | vmmem (22264) 7,8 | qemu (14264) 2,1 | dart (18988) 2,1 |
| 2026-12-31 18:50:39 | vmmem (22264) 7,0 | dartaotruntime (1420) 2,8 | dart (18988) 2,2 |
| 2027-01-01 22:25:26 | vmmem (16568) 5,3 | qemu-headless (3620) 3,6 | dartaotruntime (11332) 3,0 |
| 2027-01-01 22:31:50 | vmmem (16568) 6,5 | java (4616) 3,1 | dart (18904) 2,0 |
| 2027-01-01 22:46:32 | dart (16972) 5,1 | dart (18904) 2,1 | dartaotruntime (17392) 2,0 |
| 2027-01-01 23:04:15 | dart (15592) 4,9 | vmmem (16804) 3,9 | dart (18904) 2,0 |
| 2027-01-01 23:08:29 | dart (15592) 4,9 | vmmem (19768) 2,5 | dart (18904) 1,9 |
| 2027-01-01 23:10:07 | dart (15592) 4,9 | vmmem (19768) 4,6 | dart (18904) 1,8 |
| 2027-01-01 23:10:12 | dart (15592) 4,9 | dart (18904) 1,8 | dart (13848) 1,4 |
| 2027-01-01 23:12:27 | vmmem (22952) 5,4 | dart (15592) 4,9 | dart (18904) 1,8 |
| 2027-01-01 23:32:22 | vmmem (16568) 5,3 | dart (4880) 4,1 | dart (18520) 2,3 |
| 2027-01-02 00:03:16 | dart (4880) 4,1 | qemu-headless (6668) 3,9 | dart (18520) 1,9 |
| 2027-01-02 00:07:17 | dart (4880) 4,3 | qemu-headless (6668) 3,7 | dart (18520) 1,9 |
| 2027-01-02 00:09:15 | dart (19884) 5,3 | qemu-headless (6668) 3,7 | dart (18520) 1,9 |
| 2027-01-02 00:27:42 | dart (4420) 4,9 | vmmem (15764) 2,1 | dart (19360) 2,1 |
| 2027-01-02 00:29:05 | vmmem (6256) 5,2 | dart (4420) 4,9 | dart (19360) 2,1 |
| 2027-01-02 00:30:05 | vmmem (15868) 5,4 | dart (4420) 4,9 | dart (19360) 2,1 |
| 2027-01-02 00:35:05 | vmmem (15868) 5,4 | dart (4420) 4,9 | dart (19360) 2,1 |
| 2027-01-02 00:36:42 | vmmem (19216) 5,9 | dart (4420) 5,0 | dart (19360) 2,1 |
| 2027-01-02 00:38:50 | vmmem (20572) 6,3 | dart (4420) 4,9 | dart (19360) 2,1 |
| 2027-01-02 00:40:46 | vmmem (15508) 6,0 | dart (4420) 4,9 | dart (19360) 2,1 |
| 2027-01-02 00:47:25 | vmmem (11972) 5,8 | dart (4420) 4,9 | dart (19360) 2,1 |

| Programa | Avisos en que aparece, de 30 | Máximo de un proceso |
| :--- | ---: | ---: |
| Dart (`dart.exe`, `dartaotruntime.exe`) | 30 | 6,1 GB |
| WSL (`vmmem`) | 23 | 7,8 GB |
| Emulador de Android (`qemu`) | 5 | 3,9 GB |
| `java.exe` | 3 | 3,8 GB |

Un mismo `dart.exe` (4420) se mantuvo en 4,9 a 5,0 GB de las 00:27 a las 00:47. Parece su tamaño normal y no una fuga.

## Las soluciones propuestas

En este orden. La 1 da margen; la 2 y la 3 reducen el consumo.

### 1. Una segunda paginación en E:

Sube el límite de unos 32 GB a unos 43. La aplica el botón «Paginación de Windows» de Consola, del grupo «Equipo», con la casilla de E: y su tamaño inicial y su máximo. En este equipo vale desde el 2027-01-02 a las 05:32, con 12 288 MB en los dos.

- Va en E: porque ahí ya está el `pagefile.sys` de 13,5 GB que Windows no usa: la nueva toma ese lugar y no gasta espacio. En D: quedarían 5,5 GB libres.
- Con el inicial igual al máximo es de tamaño fijo: un disco que se llena no le impide crecer.
- Para deshacerlo, «Volver a la automática».

### 2. WSL a 6 GB

Ayuda poco: WSL pasó de 6 GB en 7 de los 23 avisos en que aparece, y casi todos los del 2 de enero seguirían igual.

Sin configurar, WSL [puede usar la mitad de la RAM](https://learn.microsoft.com/en-us/windows/wsl/wsl-config), y llegó a 7,8 GB. Lo escribe Consola en `.wslconfig`: «Memoria de WSL» en `6G`, y «Distro de pruebas» con «Preparar». WSL lo lee cuando se apagan todas sus distros, o al reiniciar. Se descartó 4 GB: un build de Gradle ya dejó sin memoria a una máquina de ese tamaño ([runner.md](../plataformas/runner.md#memoria)). Con 6 GB no está probado.

### 3. Un pub workspace en los repositorios con varios paquetes de Dart

Con paquetes separados, el analizador crea un contexto por paquete y gasta más memoria; un workspace [la reduce](https://dart.dev/tools/pub/workspaces). Se midió el 2027-01-02 con una copia de los tres paquetes de `consegne`, sin `android/` ni `build/`, y el `dart language-server` de Flutter 3.50.1 abierto en la raíz:

| Corrida | Con workspace | Con paquetes separados |
| :--- | ---: | ---: |
| 1 | 2 356 MB | 6 345 MB |
| 2, en orden inverso | 2 277 MB | 5 091 MB |

Es el máximo de memoria comprometida, y las cuatro terminaron el análisis, con avisos en los mismos 15 archivos. **El ahorro es de 2,8 GB como mínimo**, más de la mitad. Con paquetes separados, la copia pide lo mismo que el analizador de `consegne` en VS Code: de 4,9 a 5,0 GB. El tiempo no se compara: varió de 45 a 143 s según la corrida.

El workspace lleva un `pubspec.yaml` en la raíz con `workspace:` y el `dependency_overrides` de analyzer, que solo vale ahí; `resolution: workspace` en cada paquete, y un solo `pubspec.lock`. `flutter pub get` resolvió los tres juntos. Falta comprobar build_runner, `dependency_validator`, los builds y el CI, y lo que `verificar.py` espera de cada `pubspec.yaml`.

Se descarta `dart.onlyAnalyzeProjectsWithOpenFiles`: la extensión de Dart 3.150.0 la marca obsoleta y no recomendada, porque puede empeorar mucho el rendimiento al moverse por el proyecto.

## Cómo se mide

En PowerShell, antes y después de cada cambio, con las cuatro ventanas abiertas y unos diez minutos de trabajo. No cambia nada, y escribe el resultado en la carpeta de registros de VS Code:

```powershell
$o = "$env:APPDATA\Code\logs\diagnostico-memoria-$(Get-Date -Format yyyyMMdd-HHmm).txt"
$arranque = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
& {
  "=== MEMORIA (GB) desde el arranque $arranque"
  Get-CimInstance Win32_OperatingSystem | Select-Object @{n='Limite';e={[math]::Round($_.TotalVirtualMemorySize/1MB,1)}}, @{n='Disponible';e={[math]::Round($_.FreeVirtualMemory/1MB,1)}} | Format-List
  "=== PAGINACION (MB)"
  Get-CimInstance Win32_PageFileUsage | Format-List Name, AllocatedBaseSize, CurrentUsage, PeakUsage
  "=== DISCOS (GB)"
  Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | Select-Object DeviceID, @{n='Libre';e={[math]::Round($_.FreeSpace/1GB,1)}} | Format-Table -AutoSize
  "=== AVISOS 2004 desde el arranque"
  Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Resource-Exhaustion-Detector'; Id=2004; StartTime=$arranque} -ErrorAction SilentlyContinue | Format-List TimeCreated, Message
  "=== PROCESOS (MB comprometidos)"
  Get-CimInstance Win32_Process | Sort-Object PrivatePageCount -Descending | Select-Object -First 40 ProcessId, ParentProcessId, CreationDate, Name, @{n='MB';e={[int]($_.PrivatePageCount/1MB)}}, @{n='Orden';e={"$($_.CommandLine)" -replace '^(.{0,200}).*$','$1'}} | Format-Table -AutoSize -Wrap
} | Out-File -FilePath $o -Width 320 -Encoding utf8
$o
```

Para saber de qué ventana es cada analizador: su `ParentProcessId` es el pid que da `exthost.log` («Extension host with pid»), en `%AppData%\Code\logs\<sesión>\window<n>\exthost\`.

Está resuelto si, en dos semanas de trabajo normal, no hay ningún volcado `e0000008`, ningún `reason: oom` en `main.log` y ningún aviso 2004.

## La otra familia de fallos

De 70 volcados legibles de `%AppData%\Code\Crashpad\reports` (2026-11-14 a 2027-01-02), 6 son de memoria. Los otros 64 son de procesos auxiliares, no de ventanas:

| Fallo | Cantidad | En la pila |
| :--- | ---: | :--- |
| `c0000005` en `ntdll.dll+0x649e6` | 56 | `vsda.node` (41), `runtime.node` de Copilot (11), sin datos (4) |
| `e06d7363`, excepción de C++ | 8 | `vscode-sqlite3.node` |

La pila se leyó sin símbolos: esos módulos son pistas, no culpables. No hay motivo para desactivar nada por esto.

Windows guarda además un informe de núcleo `Kernel_12b`, que Microsoft asocia a [corrupción de memoria física](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/bug-check-0x12b---faulty-hardware-corrupted-page). No aparece en los eventos desde septiembre. Si vuelve, toca el diagnóstico de memoria de Windows (`mdsched`). Los `Report.wer` no se leyeron: Windows negó el acceso.

## Qué falta averiguar

- Quién arranca WSL, el emulador y Gradle. Las sesiones de Claude Code en `~/.claude/projects/` guardan sus órdenes: se buscan `wsl`, `emulator`, `gradlew` y `flutter` cerca de las horas de los avisos.
- Cuánto pide `consegne` sin `riverpod_lint`.

## Qué hay que decidir

- Si `consegne` pasa a un pub workspace, y después los demás repositorios con varios paquetes de Dart y [flutter.md](../plataformas/flutter.md).
- Si el tope de WSL entra en [pruebas.md](../plataformas/pruebas.md), para cualquier equipo.
- Si dos sesiones pueden correr a la vez pruebas que arrancan WSL, el emulador o Gradle. Es lo que queda si las soluciones no alcanzan.

## Cuándo se retoma

Ahora: se decide si `consegne` pasa a un pub workspace.
