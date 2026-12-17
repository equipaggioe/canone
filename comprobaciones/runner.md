# Runner

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Un runner de Windows que corre como servicio de `NETWORK SERVICE` corre su hook `ACTIONS_RUNNER_HOOK_JOB_STARTED`, un `.ps1`, con la política de la máquina sin definir | No: el runner lo corre con `powershell.EXE -command ". '{0}'"`, y el job falla en «Set up runner» con `File C:\ProgramData\runner\job-started.ps1 cannot be loaded because running scripts is disabled on this system` (`PSSecurityException`). La política `RemoteSigned` de `CurrentUser` es de otra cuenta y no cuenta | Windows PowerShell 5.1; GitHub Actions runner del job | Windows | 2026-12-17 | A mano |
| Un PowerShell lanzado con `PSExecutionPolicyPreference` en su entorno toma esa política en el alcance `Process`, por encima de `CurrentUser` y `LocalMachine` | Sí: con `Restricted`, `Get-ExecutionPolicy` responde `Restricted` y `-List` muestra `Process Restricted`; con `Bypass`, responde `Bypass` | Windows PowerShell 5.1 | Windows | 2026-12-17 | A mano |
