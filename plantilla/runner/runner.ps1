<#
runner.md: install or remove the runners of GitHub Actions of a Windows PC, one per repository.

    .\runner.ps1 install -Owner <owner> -Repositories <repository>,... -ActiveStart <hour> -ActiveEnd <hour> [-Manual] [-Release] < tokens
    .\runner.ps1 remove -Owner <owner> -Repositories <repository>,... < tokens

It runs in a console of an administrator. tokens has one line per repository, in the same order:
its registration token for install, its removal token for remove. GitHub gives them for an hour.

install installs Git for Windows and Python 3.13 if the PC has neither, sets the active hours of
Windows Update, and registers in each repository a runner named <PC>-windows, which runs as a
service of NETWORK SERVICE and updates itself. Run again, it registers only the repositories that
have no runner here. With -Manual the service does not start with Windows, and the user who runs
this can start and stop it. With -Release it fails if the PC has no Build Tools with MSVC x64. A
scheduled task deletes every week what the runners no longer use.

remove unregisters the runner of each repository, which deletes its service, and its folder.

From canone: plataformas/runner.md.
#>
param(
    [Parameter(Mandatory, Position = 0)] [ValidateSet("install", "remove")] [string] $Action,
    [Parameter(Mandatory)] [string] $Owner,
    [Parameter(Mandatory)] [string[]] $Repositories,
    [ValidateRange(0, 23)] [int] $ActiveStart = -1,
    [ValidateRange(0, 23)] [int] $ActiveEnd = -1,
    [switch] $Manual,
    [switch] $Release
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
# With -File, a list arrives as one text: a,b is two repositories either way.
$Repositories = @($Repositories -split "," | Where-Object { $_ })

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

$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "runner.ps1 runs in a console of an administrator."
}
if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64") {
    throw "runner.ps1 installs only on x64."
}
# @(): a function returns one token as a text, and $tokens[0] would be its first letter.
$tokens = @(Read-Tokens)

if ($Action -eq "remove") {
    for ($i = 0; $i -lt $Repositories.Count; $i++) {
        $folder = Join-Path $root $Repositories[$i]
        if (-not (Test-Path (Join-Path $folder ".runner"))) { throw "$($Repositories[$i]) has no runner here." }
        Invoke-Config $folder @("remove", "--token", $tokens[$i])
        Remove-Item -Recurse -Force -LiteralPath $folder
    }
    exit 0
}

if ($ActiveStart -lt 0 -or $ActiveEnd -lt 0) { throw "install needs -ActiveStart and -ActiveEnd." }
# Windows Update takes at most 18 active hours.
if ((($ActiveEnd - $ActiveStart + 24) % 24) -gt 18) { throw "The active hours span more than 18 hours." }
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
# runner.md, «Windows»: a reboot of Windows Update does not cut a job.
$update = "HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
New-Item -Path $update -Force | Out-Null
Set-ItemProperty -Path $update -Name ActiveHoursStart -Value $ActiveStart -Type DWord
Set-ItemProperty -Path $update -Name ActiveHoursEnd -Value $ActiveEnd -Type DWord
Set-ItemProperty -Path $update -Name SmartActiveHoursState -Value 0 -Type DWord

New-Item -ItemType Directory -Force -Path $root | Out-Null
Set-Content -LiteralPath $cleanup -Value $cleanupScript -Encoding UTF8
$task = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$cleanup`""
$weekly = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 3am
$system = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName "runner-cleanup" -Action $task -Trigger $weekly -Principal $system -Force | Out-Null

$archive = Join-Path $env:TEMP "actions-runner-win-x64-$version.zip"
Get-Verified "https://github.com/actions/runner/releases/download/v$version/actions-runner-win-x64-$version.zip" $runnerSha $archive
# runner.md, «Windows»: bash is the one of Git, not the one of WSL in System32.
$machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$path = "PATH=$git\bin;$python;$python\Scripts;$machinePath"
$user = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
try {
    for ($i = 0; $i -lt $Repositories.Count; $i++) {
        $repository = $Repositories[$i]
        $folder = Join-Path $root $repository
        $name = "$env:COMPUTERNAME-windows"
        $service = "actions.runner.$Owner-$repository.$name"
        # A runner registered without its service never comes online: it registers again.
        if ((Test-Path (Join-Path $folder ".runner")) -and (Get-Service -Name $service -ErrorAction SilentlyContinue)) {
            Write-Output "$repository already has its runner here."
            continue
        }
        if (Test-Path $folder) { Remove-Item -Recurse -Force -LiteralPath $folder }
        Expand-Archive -LiteralPath $archive -DestinationPath $folder
        Set-Content -LiteralPath (Join-Path $folder ".env") -Value $path -Encoding ASCII
        Invoke-Config $folder @(
            "--unattended", "--replace", "--url", "https://github.com/$Owner/$repository", "--token", $tokens[$i],
            "--name", $name, "--work", "_work", "--runasservice"
        )
        # config.cmd ends with 0 when it registers the runner and then fails to create the service.
        if (-not (Get-Service -Name $service -ErrorAction SilentlyContinue)) {
            throw "config.cmd registered $repository but did not create the service $service."
        }
        if ($Manual) {
            Stop-Service -Name $service
            Set-Service -Name $service -StartupType Manual
            # Start, stop and query the service, for the user who runs this.
            $sddl = (& sc.exe sdshow $service | Where-Object { $_ }) -join ""
            $sddl = $sddl -replace "^(D:(?:\([^)]*\))*)", "`$1(A;;RPWPLCRC;;;$user)"
            & sc.exe sdset $service $sddl | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "sc.exe sdset ended with $LASTEXITCODE" }
        }
    }
}
finally {
    Remove-Item -LiteralPath $archive
}
