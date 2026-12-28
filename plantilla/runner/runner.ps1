<#
runner.md: install or remove the runners of GitHub Actions of a Windows PC, one per repository.

    .\runner.ps1 install -Owner <owner> -Repositories <repository>,... [-Prepare] [-Jobs <n>] [-Memory <cap>] [-Manual] [-Release] < tokens
    .\runner.ps1 prepare [-Jobs <n>] [-Memory <cap>] [-Release]
    .\runner.ps1 remove -Owner <owner> [-Repositories <repository>,...] [-Uninstall] < tokens
    .\runner.ps1 list
    .\runner.ps1 status
    .\runner.ps1 mode [-Manual]
    .\runner.ps1 first -Runs <run>,...

It runs in a console of an administrator. tokens has one line per repository, in the same order:
its registration token for install, its removal token for remove. GitHub gives them for an hour.

install registers in each repository a runner named <PC>-windows, which runs as a service of
NETWORK SERVICE and updates itself, and touches nothing else of the PC: it has to be prepared. A
repository given that has a runner here gets it anew: its service and its folder go first, so one
that GitHub no longer has registers again. With -Manual the service does not start with Windows,
and the user who runs this can start and stop it; without it, it starts with Windows. With
-Prepare it prepares the PC first.

prepare installs Git for Windows and Python 3.13 if the PC has neither, and sets the PC for its
runners; it registers none. The PC runs at most -Jobs jobs at a time, 1 if it is not given, adding
all its runners: the others wait; each run sets it again, -Memory, and the environment of the
runners already here. The jobs of the PC take together at most -Memory, a size like 4G or a
percentage of the memory of the PC like 50%, 90% if it is not given: a process that asks for more
gets an error, and the PC keeps answering. A new -Memory holds from the next job. With -Release it
fails if the PC has no Build Tools with MSVC x64. A scheduled task deletes every week what the
runners no longer use.

mode sets the start of every runner of the PC, as -Manual of install. Without -Manual it also
starts them; with it, it leaves them as they are.

remove unregisters the runner of each repository, which deletes its service, and its folder. With
-Uninstall it then takes off the PC what install left for the runners: the scheduled task of the
cleanup and the folder of the runners. The runner here of a repository not given goes too, its
service and its folder, without unregistering it: the repositories given are every one that
GitHub still has. Git for Windows and Python stay: install does not know whether they were there
before.

list prints the repositories that have their runner here, one per line.

status prints how the PC is set, one fact per line: `jobs <n>`, the jobs it runs at a time;
`busy <n>`, the slots that jobs hold now; `waiting <n>`, the jobs that wait for one, and
`runner <repository> <state>` for each runner, with the state of its service in lowercase:
running, stopped. Without install, it prints `jobs 0`.

first puts the jobs of those runs of GitHub, by their id, ahead of the others that wait for a slot,
in the order given and before those of an earlier first. The rest keep their turn, by arrival. A
run whose jobs did not arrive yet goes ahead when they do. It prints `waits <run>` for each job
that waits, the next one first.

From canone: plataformas/runner.md.
#>
param(
    [Parameter(Mandatory, Position = 0)] [ValidateSet("install", "prepare", "remove", "list", "status", "mode", "first")] [string] $Action,
    [string] $Owner,
    [string[]] $Repositories = @(),
    [string[]] $Runs = @(),
    [int] $Jobs = 1,
    [string] $Memory = "90%",
    [switch] $Manual,
    [switch] $Prepare,
    [switch] $Release,
    [switch] $Uninstall
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
# With -File, a list arrives as one text: a,b is two repositories either way.
$Repositories = @($Repositories -split "," | Where-Object { $_ })
$Runs = @($Runs -split "," | Where-Object { $_ })

# runner.md, «Runner»: the version that registers; it updates itself after. Not 2.339.0: its
# package for Windows brings the stub of ServiceController, and config.cmd registers the runner
# but does not create its service (actions/runner#4929).
$version = "2.338.2"
$runnerSha = "a1f17aa987fc8158bc7521d284912267a0d01b7c2c4684b33c86783b5e8221cc"
# runner.md, «Windows»: the jobs run their steps with bash.
$gitUrl = "https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.2/Git-2.56.1.2-64-bit.exe"
$gitSha = "4666c08263a3d9e2b2631cc27a4b4b4fac67ce9815470b8fe10219dc09bd8b1f"
$git = "C:\Program Files\Git"
# python.md, «Proyecto»: uv uses only the Python of the system. 3.13.17 is the last 3.13 with an
# installer for Windows.
$pythonUrl = "https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe"
$pythonSha = "5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190"
$python = "C:\Program Files\Python313"
$root = Join-Path $env:ProgramData "runner"
$cleanup = Join-Path $root "cleanup.ps1"
# runner.md, «Jobs a la vez»: each job waits for a slot of the PC and holds it until it ends.
$started = Join-Path $root "job-started.ps1"
$holder = Join-Path $root "slot.ps1"
$slots = Join-Path $root "_slots"
# The runs that go ahead. Out of _slots, where a job can write.
$firstFile = Join-Path $root "first"
# The hook of each job, in the job: it leaves a holder that takes a slot, and waits until it has
# one. The holder is created by WMI, out of the processes of the job and without
# RUNNER_TRACKING_ID: the runner ends what a job leaves, and that would free the slot before the
# job ends.
$startedScript = @'
$ErrorActionPreference = "Stop"
$jobs = {jobs}
$process = Get-CimInstance Win32_Process -Filter "ProcessId = $PID"
while ($process -and $process.Name -ne "Runner.Worker.exe") {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($process.ParentProcessId)"
}
if (-not $process) { throw "job-started.ps1 runs in the job of a runner." }
$worker = $process.ProcessId
# runner.md, «Memoria»: the Runner.Worker of the job, and what it starts after, go in the job object
# of the PC, which caps the memory of all its jobs together.
Add-Type -Path (Join-Path $PSScriptRoot "memory.cs")
[RunnerMemory]::Hold($worker, {memory})
$taken = Join-Path $PSScriptRoot "_slots\taken-$worker"
Remove-Item -LiteralPath $taken -ErrorAction Ignore
$command = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\slot.ps1`" $jobs $worker $([long] $env:GITHUB_RUN_ID)"
$created = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $command }
if ($created.ReturnValue -ne 0) { throw "Win32_Process.Create ended with $($created.ReturnValue)." }
$told = $false
while (-not (Test-Path -LiteralPath $taken)) {
    if (-not (Get-Process -Id $created.ProcessId -ErrorAction Ignore)) { throw "The holder of the slot ended without one." }
    if (-not $told) {
        Write-Output "The $jobs slots of the PC are busy: the job waits for one."
        $told = $true
    }
    Start-Sleep -Seconds 2
}
Get-Content -LiteralPath $taken
'@
# The holder: it opens a slot only for itself and keeps it open until the Runner.Worker of the job
# ends, finished or killed; Windows closes the file if the holder dies. While it waits it leaves a
# file with its run, and only the next one takes a slot: first the runs of the file `first`, in its
# order, and then by arrival. With -Queue it prints the runs that wait, the next one first.
$holderScript = @'
param([int] $Jobs, [int] $Worker, [long] $Run, [switch] $Queue)
$slots = Join-Path $PSScriptRoot "_slots"
function Get-Queue {
    $first = @(Get-Content -LiteralPath (Join-Path $PSScriptRoot "first") -ErrorAction Ignore)
    $waiting = foreach ($file in Get-ChildItem -Path $slots -Filter "waiting-*") {
        $id = [int] ($file.Name -replace "^waiting-", "")
        $start, $of = "$(Get-Content -LiteralPath $file.FullName -ErrorAction Ignore)" -split " "
        $process = Get-Process -Id $id -ErrorAction Ignore
        if (-not $process -or "$($process.StartTime.Ticks)" -ne $start) {
            Remove-Item -LiteralPath $file.FullName -ErrorAction Ignore
            continue
        }
        $rank = [array]::IndexOf($first, $of)
        if ($rank -lt 0) { $rank = $first.Count }
        [pscustomobject] @{ Rank = $rank; Start = [long] $start; Id = $id; Run = $of }
    }
    $waiting | Sort-Object Rank, Start, Id
}
if ($Queue) {
    Get-Queue | ForEach-Object { $_.Run }
    return
}
$taken = Join-Path $slots "taken-$Worker"
$job = Get-Process -Id $Worker -ErrorAction Ignore
# Whole from the start: another job may read it at any time.
$mine = Join-Path $slots "waiting-$PID"
$draft = Join-Path $slots "draft-$PID"
Set-Content -LiteralPath $draft -Value "$((Get-Process -Id $PID).StartTime.Ticks) $Run"
Move-Item -LiteralPath $draft -Destination $mine -Force
while ($job -and -not $job.HasExited) {
    $turn = @(Get-Queue)[0].Id -eq $PID
    for ($slot = 1; $turn -and $slot -le $Jobs; $slot++) {
        try {
            $lock = [System.IO.File]::Open((Join-Path $slots $slot), "OpenOrCreate", "ReadWrite", "None")
        }
        catch { continue }
        Remove-Item -LiteralPath $mine -ErrorAction Ignore
        Set-Content -LiteralPath $taken -Value "The job takes the slot $slot of $Jobs of the PC."
        $job.WaitForExit()
        $lock.Dispose()
        Remove-Item -LiteralPath $taken -ErrorAction Ignore
        exit 0
    }
    Start-Sleep -Seconds 5
}
Remove-Item -LiteralPath $mine -ErrorAction Ignore
'@
# runner.md, «Memoria»: a job object with a name, which the hook of each job opens, or creates if
# none of the PC is alive. Its cap counts the memory that its processes commit, together: one that
# asks for more gets an error, and the PC keeps answering. A job object lasts while a process is in
# it or a handle is open.
$memoryCode = @'
using System;
using System.Runtime.InteropServices;

public static class RunnerMemory {
    [StructLayout(LayoutKind.Sequential)]
    struct Basic {
        public long PerProcessUserTimeLimit, PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize, MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass, SchedulingClass;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Counters { public ulong Reads, Writes, Others, ReadBytes, WriteBytes, OtherBytes; }

    [StructLayout(LayoutKind.Sequential)]
    struct Extended {
        public Basic Limits;
        public Counters Io;
        public UIntPtr ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed;
    }

    const int ExtendedLimitInformation = 9;
    const uint LimitJobMemory = 0x200;
    const uint SetQuotaAndTerminate = 0x0101;

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateJobObject(IntPtr attributes, string name);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref Extended info, int size);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint access, bool inherit, int id);

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);

    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr handle);

    public static void Hold(int worker, long bytes) {
        IntPtr job = CreateJobObject(IntPtr.Zero, "runner-memory");
        if (job == IntPtr.Zero) Fail("CreateJobObject");
        Extended info = new Extended();
        info.Limits.LimitFlags = LimitJobMemory;
        info.JobMemoryLimit = new UIntPtr((ulong) bytes);
        if (!SetInformationJobObject(job, ExtendedLimitInformation, ref info, Marshal.SizeOf(info))) {
            Fail("SetInformationJobObject");
        }
        IntPtr process = OpenProcess(SetQuotaAndTerminate, false, worker);
        if (process == IntPtr.Zero) Fail("OpenProcess");
        if (!AssignProcessToJobObject(job, process)) Fail("AssignProcessToJobObject");
        CloseHandle(process);
        CloseHandle(job);
    }

    static void Fail(string call) {
        throw new InvalidOperationException(call + " failed with " + Marshal.GetLastWin32Error() + ".");
    }
}
'@
$memoryFile = Join-Path $root "memory.cs"
# runner.md, «Disco»: every week, each version of a tool that is not its newest and did not change
# in 30 days.
$cleanupScript = @'
$ErrorActionPreference = "Stop"
$limit = (Get-Date).AddDays(-30)
foreach ($tool in Get-ChildItem -Directory -Path (Join-Path $env:ProgramData "runner\*\_work\_tool\*")) {
    Get-ChildItem -Directory -Path $tool.FullName | Sort-Object LastWriteTime -Descending |
        Select-Object -Skip 1 | Where-Object { $_.LastWriteTime -lt $limit } |
        ForEach-Object { Remove-Item -Recurse -Force -LiteralPath $_.FullName }
}
'@

function Get-Verified([string] $Url, [string] $Sha, [string] $Target) {
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Target
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $Target).Hash -ne $Sha.ToUpperInvariant()) {
        Remove-Item -LiteralPath $Target
        throw "$Url does not match its SHA-256, and nothing was installed."
    }
}

function Install-Program([string] $Url, [string] $Sha, [string[]] $Arguments) {
    $installer = Join-Path $env:TEMP ([IO.Path]::GetFileName($Url))
    Get-Verified $Url $Sha $installer
    $process = Start-Process -FilePath $installer -ArgumentList $Arguments -Wait -PassThru
    Remove-Item -LiteralPath $installer
    if ($process.ExitCode -ne 0) { throw "$installer ended with $($process.ExitCode)" }
}

function Read-Tokens {
    $tokens = @([Console]::In.ReadToEnd() -split "\s+" | Where-Object { $_ })
    if ($tokens.Count -ne $Repositories.Count) {
        throw "stdin has $($tokens.Count) tokens for $($Repositories.Count) repositories."
    }
    return $tokens
}

function Invoke-Config([string] $Folder, [string[]] $Arguments) {
    & (Join-Path $Folder "config.cmd") @Arguments
    if ($LASTEXITCODE -ne 0) { throw "config.cmd ended with $LASTEXITCODE" }
}

# runner.md, «Windows»: with -Manual the service does not start with Windows, and the user who runs
# this starts, stops and queries it; without it, it starts with Windows.
function Set-Start([string] $Service) {
    if (-not $Manual) {
        Set-Service -Name $Service -StartupType Automatic
        Start-Service -Name $Service
        return
    }
    Set-Service -Name $Service -StartupType Manual
    $user = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $ace = "(A;;RPWPLCRC;;;$user)"
    $sddl = (& sc.exe sdshow $Service | Where-Object { $_ }) -join ""
    if ($sddl.Contains($ace)) { return }
    $sddl = $sddl -replace "^(D:(?:\([^)]*\))*)", "`$1$ace"
    & sc.exe sdset $Service $sddl | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "sc.exe sdset ended with $LASTEXITCODE" }
}

$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "runner.ps1 runs in a console of an administrator."
}
if ($Jobs -lt 1) {
    throw "-Jobs is 1 or more."
}
# runner.md, «Memoria»: -Memory in bytes, a size or a percentage of the memory of the PC.
function Get-MemoryCap([string] $Value) {
    $text = ($Value -replace "\s", "").ToUpperInvariant() -replace "B$", ""
    if ($text -match '^(100|[1-9]\d?)%$') {
        $total = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
        return [long] ($total * [int] $Matches[1] / 100)
    }
    if ($text -match '^([1-9]\d*(\.\d+)?)([KMGT])$') {
        $unit = @{ K = 1KB; M = 1MB; G = 1GB; T = 1TB }[$Matches[3]]
        return [long] ([double] $Matches[1] * $unit)
    }
    throw "-Memory is a size, like 4G or 512M, or a percentage, like 50%; not $Value."
}
$memoryCap = Get-MemoryCap $Memory
if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64") {
    throw "runner.ps1 installs only on x64."
}
function Get-Here {
    if (-not (Test-Path $root)) { return @() }
    return @(Get-ChildItem -Directory -Path $root | Where-Object { Test-Path (Join-Path $_.FullName ".runner") } |
        ForEach-Object Name | Sort-Object)
}

# Take the runner of a repository off the PC, its service and its folder, without unregistering it.
function Remove-Here([string] $Repository) {
    $service = "actions.runner.$Owner-$Repository.$env:COMPUTERNAME-windows"
    if (Get-Service -Name $service -ErrorAction SilentlyContinue) {
        Stop-Service -Name $service -Force -ErrorAction SilentlyContinue
        & sc.exe delete $service | Out-Null
    }
    $folder = Join-Path $root $Repository
    if (Test-Path $folder) { Remove-Item -Recurse -Force -LiteralPath $folder }
}

if ($Action -eq "list") {
    Get-Here
    exit 0
}
if ($Action -eq "first") {
    if (-not $Runs -or ($Runs -notmatch "^\d+$")) { throw "first needs the ids of the runs, which are numbers." }
    if (-not (Test-Path $holder) -or -not (Select-String -LiteralPath $holder -Pattern "function Get-Queue" -Quiet)) {
        throw "The PC does not order its jobs: run prepare with this runner.ps1."
    }
    # The runs that ended stay in the file until a hundred newer ones take their place.
    $before = @(Get-Content -LiteralPath $firstFile -ErrorAction Ignore)
    $order = @($Runs + $before | Select-Object -Unique | Select-Object -First 100)
    Set-Content -LiteralPath "$firstFile.new" -Value $order -Encoding ASCII
    Move-Item -LiteralPath "$firstFile.new" -Destination $firstFile -Force
    & $holder -Queue | ForEach-Object { Write-Output "waits $_" }
    exit 0
}
if ($Action -eq "status") {
    $set = 0
    if (Test-Path $started) {
        $found = Select-String -LiteralPath $started -Pattern '^\$jobs = (\d+)$' | Select-Object -First 1
        if ($found) { $set = [int] $found.Matches[0].Groups[1].Value }
    }
    # A slot is busy while the Runner.Worker of its job lives; a holder that has none waits.
    $busy = @(Get-ChildItem -Path $slots -Filter "taken-*" -ErrorAction Ignore |
        Where-Object { Get-Process -Id ($_.Name -replace "^taken-", "") -ErrorAction Ignore }).Count
    $holders = @(Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" |
        Where-Object { $_.CommandLine -like "*\runner\slot.ps1*" }).Count
    Write-Output "jobs $set"
    Write-Output "busy $busy"
    Write-Output "waiting $([Math]::Max(0, $holders - $busy))"
    foreach ($repository in Get-Here) {
        $service = Get-Service -Name "actions.runner.*-$repository.$env:COMPUTERNAME-windows" -ErrorAction SilentlyContinue |
            Select-Object -First 1
        $state = if ($service) { "$($service.Status)".ToLowerInvariant() } else { "unknown" }
        Write-Output "runner $repository $state"
    }
    exit 0
}
if ($Action -eq "mode") {
    $services = @(Get-Service -Name "actions.runner.*" -ErrorAction SilentlyContinue | ForEach-Object Name)
    if (-not $services.Count) { throw "The PC has no runner." }
    foreach ($service in $services) { Set-Start $service }
    exit 0
}
if ($Action -ne "prepare" -and (-not $Owner -or -not ($Repositories.Count -or ($Action -eq "remove" -and $Uninstall)))) {
    throw "$Action needs -Owner and -Repositories."
}
# @() around the if: an if returns one token as a text, even from @(), and $tokens[0] would be
# its first letter.
$tokens = @(if ($Repositories.Count) { Read-Tokens })

if ($Action -eq "remove") {
    for ($i = 0; $i -lt $Repositories.Count; $i++) {
        $folder = Join-Path $root $Repositories[$i]
        if (-not (Test-Path (Join-Path $folder ".runner"))) { throw "$($Repositories[$i]) has no runner here." }
        Invoke-Config $folder @("remove", "--token", $tokens[$i])
        Remove-Item -Recurse -Force -LiteralPath $folder
    }
    if ($Uninstall) {
        # GitHub no longer has them: their PC was left while it did not answer.
        foreach ($other in @(Get-Here | Where-Object { $Repositories -notcontains $_ })) {
            Write-Output "$other is not given: its runner goes from here, not from GitHub."
            Remove-Here $other
        }
        if (Get-ScheduledTask -TaskName "runner-cleanup" -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName "runner-cleanup" -Confirm:$false
        }
        if (Test-Path $root) { Remove-Item -Recurse -Force -LiteralPath $root }
        Write-Output "The PC has no runner left. Git for Windows and Python stay."
    }
    exit 0
}

# runner.md, «Windows»: bash is the one of Git, not the one of WSL in System32, and the
# PowerShell of the runner runs job-started.ps1 whatever the policy of the PC is.
$machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$environment = "PATH=$git\bin;$python;$python\Scripts;$machinePath`r`nACTIONS_RUNNER_HOOK_JOB_STARTED=$started`r`nPSExecutionPolicyPreference=Bypass"
if ($Action -eq "install" -and -not $Prepare -and -not (Test-Path $started)) {
    throw "The PC is not prepared: run prepare, or install with -Prepare."
}
if ($Action -eq "prepare" -or $Prepare) {
    if ($Release) {
        $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
        $tools = if (Test-Path $vswhere) {
            & $vswhere -latest -products "*" -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        }
        if (-not $tools) { throw "The PC has no Build Tools with MSVC x64, which the .exe of a release needs." }
    }
    if (-not (Test-Path "$git\bin\bash.exe")) {
        Install-Program $gitUrl $gitSha @("/VERYSILENT", "/NORESTART", "/NOCANCEL", "/SP-", "/SUPPRESSMSGBOXES")
    }
    if (-not (Test-Path "$python\python.exe")) {
        Install-Program $pythonUrl $pythonSha @("/quiet", "InstallAllUsers=1", "PrependPath=0", "Include_test=0", "TargetDir=`"$python`"")
    }
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    Set-Content -LiteralPath $cleanup -Value $cleanupScript -Encoding UTF8
    $task = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$cleanup`""
    $weekly = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 3am
    $system = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName "runner-cleanup" -Action $task -Trigger $weekly -Principal $system -Force | Out-Null
    New-Item -ItemType Directory -Force -Path $slots | Out-Null
    # The runners run as NETWORK SERVICE (S-1-5-20): they open the slots and say there what they took.
    & icacls.exe $slots /grant "*S-1-5-20:(OI)(CI)M" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "icacls.exe ended with $LASTEXITCODE" }
    Set-Content -LiteralPath $started -Value ($startedScript -replace "\{jobs\}", $Jobs -replace "\{memory\}", $memoryCap) -Encoding UTF8
    Set-Content -LiteralPath $holder -Value $holderScript -Encoding UTF8
    Set-Content -LiteralPath $memoryFile -Value $memoryCode -Encoding UTF8
    # A runner reads its .env when it starts: one already here takes this one's.
    foreach ($repository in Get-Here) {
        $file = Join-Path (Join-Path $root $repository) ".env"
        if ((Get-Content -LiteralPath $file -Raw -ErrorAction Ignore).TrimEnd() -ne $environment) {
            Set-Content -LiteralPath $file -Value $environment -Encoding ASCII
            Get-Service -Name "actions.runner.*-$repository.$env:COMPUTERNAME-windows" -ErrorAction SilentlyContinue |
                Where-Object Status -eq "Running" | Restart-Service
        }
    }
}
if ($Action -eq "prepare") {
    Write-Output "The PC is ready for its runners."
    exit 0
}

$archive = Join-Path $env:TEMP "actions-runner-win-x64-$version.zip"
Get-Verified "https://github.com/actions/runner/releases/download/v$version/actions-runner-win-x64-$version.zip" $runnerSha $archive
try {
    for ($i = 0; $i -lt $Repositories.Count; $i++) {
        $repository = $Repositories[$i]
        $folder = Join-Path $root $repository
        $name = "$env:COMPUTERNAME-windows"
        $service = "actions.runner.$Owner-$repository.$name"
        if (Test-Path $folder) { Write-Output "$repository had a runner here: it registers anew." }
        Remove-Here $repository
        Expand-Archive -LiteralPath $archive -DestinationPath $folder
        Set-Content -LiteralPath (Join-Path $folder ".env") -Value $environment -Encoding ASCII
        Invoke-Config $folder @(
            "--unattended", "--replace", "--url", "https://github.com/$Owner/$repository", "--token", $tokens[$i],
            "--name", $name, "--work", "_work", "--runasservice"
        )
        # config.cmd ends with 0 when it registers the runner and then fails to create the service.
        if (-not (Get-Service -Name $service -ErrorAction SilentlyContinue)) {
            throw "config.cmd registered $repository but did not create the service $service."
        }
        if ($Manual) { Stop-Service -Name $service }
        Set-Start $service
    }
}
finally {
    Remove-Item -LiteralPath $archive
}
