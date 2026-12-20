# Comprobaciones de Java

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| La JVM arranca en una unidad con `MemoryDenyWriteExecute=yes` | No: termina con 1 | Java 21; systemd 257; Debian 13 | Linux | 2026-11-13 | A mano |
| Detener una unidad que corre la JVM, sin `SuccessExitStatus=143`, la deja sin error | No: la deja en `failed`, porque la JVM termina con 143 | Java 21; systemd 257; Debian 13 | Linux | 2026-11-13 | A mano |
| `javac` 25 con `--release 21` escribe clases que corren en el JRE 21 de Debian | Sí: escribe la versión de clase 65, la de Java 21, y un servicio compilado así corre en el JRE de Debian | JDK 25.0.5; Java 21; Debian 13 | Linux | 2026-11-17 | A mano |
| google-java-format corre en el JDK 25 y en el JRE 21 | Sí | google-java-format 2.0.0; JDK 25.0.5; Java 21 | Linux | 2026-11-17 | A mano |
