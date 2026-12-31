<#
equipo.md: install on a Windows PC the tools a developer works with, in the versions of stack.md.

    .\setup.ps1 status [-Android <folder>] [-Flutter <folder>]
    .\setup.ps1 install [-Tools <tool>,...] [-Android <folder>] [-Flutter <folder>]

status prints one line per tool, with four columns separated by tabs: the tool, its state, the
version of canone and the one found, or -. The state is ok, missing, or different: another version
than the one of canone. It changes nothing.

install installs the tools that are not ok, all of them or those of -Tools: it can run again. It
stops at the first one that fails, and what it installed before stays. It runs in the console of the
user. git, gh, python, node, java, postgres, postgis, ssh and wsl are of the machine, and Windows
asks once for the administrator to install them; the rest are of the user.

Each file it downloads has its SHA-256 here, and one that does not match is not installed.

An older JDK stays installed, but JAVA_HOME and the PATH point to this one. A PostgreSQL of the
series of stack.md is ok in any minor version, and is never touched. A new one takes the password
postgres for the account postgres. wsl installs WSL without a distribution, and may ask for a
restart of Windows.

A VS Code that is there is ok in any version, because it updates itself. A new one is of the user.

-Android and -Flutter are their folders. Without them, each is where ANDROID_HOME or FLUTTER_HOME
says, or in %LOCALAPPDATA%\Android\Sdk and %LOCALAPPDATA%\flutter. install replaces a Flutter of
another version in its folder.

From canone: plataformas/equipo.md.
#>
param(
    [Parameter(Mandatory, Position = 0)] [ValidateSet("status", "install")] [string] $Action,
    [string[]] $Tools = @(),
    [string] $Android,
    [string] $Flutter
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# stack.md. Each tool in the order it installs: pnpm needs node, and android, java.
$versions = [ordered] @{
    git           = "2.56.1.2"
    gh            = "2.108.0"
    python        = "3.13"
    node          = "26.13.1"
    java          = "25.0.5"
    postgres      = "17"
    postgis       = "3"
    ssh           = "-"
    wsl           = "-"
    uv            = "0.13.10"
    pnpm          = "12.23.0"
    vscode        = "-"
    android       = "23.0"
    flutter       = "3.50.1"
    "restic"      = "0.18.0"
    "rest-server" = "0.15.0"
}
# Those that install for the whole machine, as an administrator.
$machine = @("git", "gh", "python", "node", "java", "postgres", "postgis", "ssh", "wsl")
$urls = @{
    git           = "https://github.com/git-for-windows/git/releases/download/v2.56.1.windows.2/Git-2.56.1.2-64-bit.exe"
    gh            = "https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_windows_amd64.msi"
    python        = "https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe"
    node          = "https://nodejs.org/dist/v26.13.1/node-v26.13.1-x64.msi"
    java          = "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5%2B8/OpenJDK25U-jdk_x64_windows_hotspot_25.0.5_8.msi"
    postgres      = "https://get.enterprisedb.com/postgresql/postgresql-17.12-4-windows-x64.exe"
    postgis       = "https://download.osgeo.org/postgis/windows/pg17/postgis-bundle-pg17x64-setup-3.7.0-2.exe"
    uv            = "https://github.com/astral-sh/uv/releases/download/0.13.10/uv-x86_64-pc-windows-msvc.zip"
    vscode        = "https://vscode.download.prss.microsoft.com/dbazure/download/stable/5333c1dd678257d8b3d71cbd683e0923ad2d3d0d/VSCodeUserSetup-x64-1.151.1.exe"
    android       = "https://dl.google.com/android/repository/commandlinetools-win-16111833_latest.zip"
    flutter       = "https://storage.googleapis.com/flutter_infra_release/releases/stable/windows/flutter_windows_3.50.1-stable.zip"
    "restic"      = "https://github.com/restic/restic/releases/download/v0.18.0/restic_0.18.0_windows_amd64.zip"
    "rest-server" = "https://github.com/restic/rest-server/releases/download/v0.15.0/rest-server_0.15.0_windows_amd64.zip"
}
$hashes = @{
    git           = "4666c08263a3d9e2b2631cc27a4b4b4fac67ce9815470b8fe10219dc09bd8b1f"
    gh            = "1b2c948f86d2735862ba60198e206139b8e1ddfe26e88f14d8278da8495dfa5c"
    python        = "5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190"
    node          = "0398ced8446e119478c724d1aa37c5afd6aa1a76fceab12787eb9714c5ed8b45"
    java          = "e1d3c94032579dc16af9abb311f4552ba271466b74c8767e8ce39585a4c64d40"
    postgres      = "26f260324a9e78330f8d7b2d5cac2e2aab32c6662cf38a9f11bb78f1e20315e2"
    postgis       = "3a9223edcaac2822f5a525002aa88be518a3f55f18ee544227bd17c64d4de462"
    uv            = "297b3881fe1adfb922becc2c1613202abb41dc83ea5ff43d472aa087ca1f8683"
    vscode        = "d83d74ea0a886445c3860b73c7d4ca2ee8c346e89540f0419b4e122f9bb8f4da"
    android       = "e5885e2e59038c0778a85fc19f01de7ce7c567c105553f7617b936b1e0e87b2b"
    flutter       = "33c1e3d4dd08f1136ddb9c7976cfd2b0ab20296f1565b78ba176a4cbb4e140eb"
    "restic"      = "c90cfcd577fe3d60d2529021e76bd5637bdcd19d7fa84840a40fcbbf995902de"
    "rest-server" = "6ed33406785cda587aa2a746bed9c8fcf360153b06b3c5db5e670db7d872ef4a"
}
# The platform of compileSdk and the build-tools that AGP takes by default.
$androidPackages = @("platform-tools", "emulator", "platforms/android-37.2", "build-tools/36.0.0")
$postgresRoot = Join-Path $env:ProgramFiles "PostgreSQL\$($versions.postgres)"
# Where the installer of uv puts it, and the XDG folder of the programs of a user.
$bin = Join-Path $env:USERPROFILE ".local\bin"
$tar = Join-Path $env:SystemRoot "System32\tar.exe"

# What a new terminal sees: this process may be older than the last install.
function Update-Environment {
    $parts = @([Environment]::GetEnvironmentVariable("Path", "Machine"), [Environment]::GetEnvironmentVariable("Path", "User"))
    $env:Path = ($parts | Where-Object { $_ }) -join ";"
    foreach ($name in "JAVA_HOME", "ANDROID_HOME", "FLUTTER_HOME") {
        $value = [Environment]::GetEnvironmentVariable($name, "User")
        if (-not $value) { $value = [Environment]::GetEnvironmentVariable($name, "Machine") }
        Set-Item -Path "env:$name" -Value $value
    }
}

# The first line of a program, or nothing if it is not there or fails. PowerShell 5.1 takes a line of
# stderr for an error, and java and ssh write there.
function Get-Line([string] $Program, [string[]] $Arguments) {
    $found = Get-Command $Program -CommandType Application -ErrorAction Ignore | Select-Object -First 1
    if (-not $found) { return $null }
    $ErrorActionPreference = "Continue"
    $lines = @(& $found.Source @Arguments 2>&1 | ForEach-Object { "$_" })
    if ($LASTEXITCODE -ne 0) { return $null }
    return $lines | Where-Object { $_.Trim() } | Select-Object -First 1
}

function Get-Match([string] $Text, [string] $Pattern) {
    if ($Text -match $Pattern) { return $Matches[1] }
    return $null
}

function Get-Property([string] $File, [string] $Name) {
    if (-not (Test-Path -LiteralPath $File)) { return $null }
    $line = Select-String -LiteralPath $File -Pattern "^\s*$([regex]::Escape($Name))\s*=\s*['`"]?([^'`"]+)" | Select-Object -First 1
    if ($line) { return $line.Matches[0].Groups[1].Value.Trim() }
    return $null
}

function Get-FlutterVersion {
    $written = Join-Path $Flutter "bin\cache\flutter.version.json"
    if (Test-Path -LiteralPath $written) { return (Get-Content -Raw -LiteralPath $written | ConvertFrom-Json).frameworkVersion }
    # Before its first run, a Flutter has only its folder.
    if (Test-Path -LiteralPath (Join-Path $Flutter "bin\flutter.bat")) { return "?" }
    return $null
}

function Get-Lacking {
    return @($androidPackages | Where-Object { -not (Test-Path -LiteralPath (Join-Path $Android $_)) })
}

# The version found of a tool, or nothing.
function Get-Found([string] $Tool) {
    switch ($Tool) {
        "git" { return (Get-Match (Get-Line "git.exe" "--version") "(\d[\w.]+)") -replace "\.windows\.1$", "" -replace "\.windows", "" }
        "gh" { return Get-Match (Get-Line "gh.exe" "--version") "(\d[\d.]+)" }
        "python" {
            foreach ($hive in "HKCU:", "HKLM:") {
                $key = "$hive\Software\Python\PythonCore\$($versions.python)"
                $folder = (Get-ItemProperty -Path "$key\InstallPath" -ErrorAction Ignore)."(default)"
                if ($folder -and (Test-Path -LiteralPath (Join-Path $folder "python.exe"))) {
                    return (Get-ItemProperty -Path $key).Version
                }
            }
            return $null
        }
        "node" { return Get-Match (Get-Line "node.exe" "--version") "(\d[\d.]+)" }
        "java" {
            if (-not $env:JAVA_HOME) { return $null }
            return Get-Property (Join-Path $env:JAVA_HOME "release") "JAVA_VERSION"
        }
        "postgres" { return Get-Match (Get-Line (Join-Path $postgresRoot "bin\psql.exe") "--version") "(\d[\d.]+)" }
        "postgis" { return Get-Property (Join-Path $postgresRoot "share\extension\postgis.control") "default_version" }
        "ssh" { return Get-Match (Get-Line "ssh.exe" "-V") "OpenSSH\w*?_([\d.]+\w*)" }
        "wsl" {
            # It answers in UTF-16 without this.
            $env:WSL_UTF8 = "1"
            return Get-Match (Get-Line "wsl.exe" "--version") "(\d[\d.]+)"
        }
        "uv" { return Get-Match (Get-Line "uv.exe" "--version") "(\d[\d.]+)" }
        "pnpm" { return Get-Match (Get-Line "pnpm.cmd" "--version") "(\d[\d.]+)" }
        "vscode" { return Get-Match (Get-Line "code.cmd" "--version") "^(\d[\d.]+)" }
        "android" { return Get-Property (Join-Path $Android "cmdline-tools\latest\source.properties") "Pkg.Revision" }
        "flutter" { return Get-FlutterVersion }
        "restic" { return Get-Match (Get-Line "restic.exe" "version") "(\d[\d.]+)" }
        "rest-server" { return Get-Match (Get-Line "rest-server.exe" "--version") "rest-server (\d[\d.]+)" }
    }
}

function Get-State([string] $Tool) {
    $wanted = $versions[$Tool]
    $found = Get-Found $Tool
    $state = "different"
    if (-not $found) { $state = "missing"; $found = "-" }
    elseif ($wanted -eq "-" -or $found -eq $wanted) { $state = "ok" }
    # The series of stack.md, in any of its minor versions.
    elseif ($Tool -in "python", "postgres", "postgis" -and $found.StartsWith("$wanted.")) { $state = "ok" }
    if ($Tool -eq "android" -and $state -eq "ok") {
        $lacking = Get-Lacking
        if ($lacking) { $state = "different"; $found = "$found, without $($lacking -join ', ')" }
    }
    return [pscustomobject] @{ Tool = $Tool; State = $state; Wanted = $wanted; Found = $found }
}

function Get-Verified([string] $Tool, [string] $Folder) {
    $target = Join-Path $Folder ([IO.Path]::GetFileName($urls[$Tool]))
    Write-Output "Downloading $($urls[$Tool])" | Out-Host
    & (Join-Path $env:SystemRoot "System32\curl.exe") --fail --location --silent --show-error --output $target $urls[$Tool]
    if ($LASTEXITCODE -ne 0) { throw "$($urls[$Tool]) did not download: curl ended with $LASTEXITCODE." }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash -ne $hashes[$Tool].ToUpperInvariant()) {
        throw "$($urls[$Tool]) does not match its SHA-256, and nothing was installed."
    }
    return $target
}

function Expand-Verified([string] $Tool, [string] $Folder) {
    $file = Get-Verified $Tool $Folder
    # Its own folder: the files of the tool before may still be there.
    $target = Join-Path $Folder $Tool
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    & $tar -xf $file -C $target
    if ($LASTEXITCODE -ne 0) { throw "tar ended with $LASTEXITCODE on $file" }
    Remove-Item -LiteralPath $file
    return $target
}

function Start-Installer([string] $Program, [string[]] $Arguments) {
    $process = Start-Process -FilePath $Program -ArgumentList $Arguments -Wait -PassThru
    # 3010: installed, and Windows has to restart.
    if ($process.ExitCode -eq 3010) { Write-Output "Restart Windows to finish." | Out-Host }
    elseif ($process.ExitCode -ne 0) { throw "$Program ended with $($process.ExitCode)" }
}

function Start-Msi([string] $File, [string[]] $Arguments = @()) {
    Start-Installer "msiexec.exe" (@("/i", "`"$File`"", "/qn", "/norestart") + $Arguments)
}

# Write the PATH without expanding its %variables%, and tell Windows that it changed.
function Set-SearchPath([string] $Scope, [string[]] $Add, [scriptblock] $Drop) {
    if ($Scope -eq "Machine") {
        $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey("SYSTEM\CurrentControlSet\Control\Session Manager\Environment", $true)
    }
    else { $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true) }
    try {
        $before = [string] $key.GetValue("Path", "", "DoNotExpandEnvironmentNames")
        $kept = @($before -split ";" | Where-Object { $_ -and -not (& $Drop $_) })
        $kept += @($Add | Where-Object { $_.TrimEnd("\") -notin @($kept | ForEach-Object { $_.TrimEnd("\") }) })
        $after = $kept -join ";"
        if ($after -eq $before) { return }
        $key.SetValue("Path", $after, "ExpandString")
    }
    finally { $key.Close() }
    # Setting a variable is what broadcasts the change; this one does not exist.
    [Environment]::SetEnvironmentVariable("SETUP_PATH_CHANGED", $null, "User")
}

# Put the programs of a tool in the folder of the user. One that is running, as uv when it runs
# whoever calls this, cannot be replaced, but can be renamed.
function Copy-Programs([string[]] $Files) {
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    Get-ChildItem -Path $bin -Filter "*.exe.old" | Remove-Item -Force -ErrorAction Ignore
    foreach ($file in $Files) {
        $target = Join-Path $bin ([IO.Path]::GetFileName($file))
        if (Test-Path -LiteralPath $target) { Move-Item -Force -LiteralPath $target -Destination "$target.old" }
        Move-Item -LiteralPath $file -Destination $target
        Remove-Item -Force -LiteralPath "$target.old" -ErrorAction Ignore
    }
    Set-SearchPath "User" @($bin) { $false }
}

function Install-Android([string] $Folder) {
    $latest = Join-Path $Android "cmdline-tools\latest"
    if ((Get-Property (Join-Path $latest "source.properties") "Pkg.Revision") -ne $versions.android) {
        $content = Expand-Verified "android" $Folder
        if (Test-Path -LiteralPath $latest) { Remove-Item -Recurse -Force -LiteralPath $latest }
        New-Item -ItemType Directory -Force -Path (Split-Path $latest) | Out-Null
        # Copied and not moved: the folder of the SDK may be on another disk.
        Copy-Item -Recurse -LiteralPath (Join-Path $content "cmdline-tools") -Destination $latest
    }
    $lacking = Get-Lacking
    if ($lacking) {
        # Installing the first one leaves the licenses of the SDK accepted.
        & (Join-Path $latest "bin\android.exe") --no-metrics "--sdk=$Android" sdk install @lacking
        if ($LASTEXITCODE -ne 0) { throw "android ended with $LASTEXITCODE" }
    }
    $avd = Join-Path $Android "avd"
    New-Item -ItemType Directory -Force -Path $avd | Out-Null
    [Environment]::SetEnvironmentVariable("ANDROID_HOME", $Android, "User")
    [Environment]::SetEnvironmentVariable("ANDROID_AVD_HOME", $avd, "User")
    # ANDROID_SDK_ROOT is the old name of ANDROID_HOME, and Gradle fails if they differ.
    [Environment]::SetEnvironmentVariable("ANDROID_SDK_ROOT", $null, "User")
    Set-SearchPath "User" @("$Android\platform-tools", "$Android\emulator", "$latest\bin") {
        param($entry) $entry -match "\\(platform-tools|emulator|cmdline-tools\\latest\\bin)\\?$"
    }
}

function Install-Flutter([string] $Folder) {
    $content = Expand-Verified "flutter" $Folder
    if (Test-Path -LiteralPath $Flutter) {
        # Only a folder with a Flutter in it goes.
        if ((Get-ChildItem -Force -LiteralPath $Flutter) -and -not (Test-Path -LiteralPath (Join-Path $Flutter "bin\flutter.bat"))) {
            throw "$Flutter has something that is not Flutter."
        }
        Remove-Item -Recurse -Force -LiteralPath $Flutter
    }
    # It creates the folder. New-Item cannot create the parent when it is the root of a disk.
    & robocopy.exe (Join-Path $content "flutter") $Flutter /E /MOVE /NFL /NDL /NJH /NJS /NP | Out-Null
    # Up to 7, robocopy copied everything.
    if ($LASTEXITCODE -gt 7) { throw "robocopy ended with $LASTEXITCODE" }
    [Environment]::SetEnvironmentVariable("FLUTTER_HOME", $Flutter, "User")
    Set-SearchPath "User" @("$Flutter\bin") { param($entry) $entry -match "\\flutter[^\\]*\\bin\\?$" }
    # Its first run downloads Dart and writes its version.
    & (Join-Path $Flutter "bin\flutter.bat") --version
    if ($LASTEXITCODE -ne 0) { throw "flutter ended with $LASTEXITCODE" }
}

function Install-Tool([string] $Tool, [string] $Folder) {
    switch ($Tool) {
        "git" { Start-Installer (Get-Verified $Tool $Folder) @("/VERYSILENT", "/NORESTART", "/NOCANCEL", "/SP-", "/SUPPRESSMSGBOXES") }
        "python" { Start-Installer (Get-Verified $Tool $Folder) @("/quiet", "InstallAllUsers=1", "PrependPath=1", "Include_test=0") }
        { $_ -in "gh", "node" } { Start-Msi (Get-Verified $Tool $Folder) }
        "java" {
            Start-Msi (Get-Verified $Tool $Folder) @("ADDLOCAL=FeatureMain,FeatureEnvironment,FeatureJavaHome")
            $current = [Environment]::GetEnvironmentVariable("JAVA_HOME", "Machine").TrimEnd("\")
            Set-SearchPath "Machine" @("$current\bin") {
                param($entry) $entry -match "\\Eclipse Adoptium\\[^\\]+\\bin\\?$" -and $entry.TrimEnd("\") -ne "$current\bin"
            }
        }
        "postgres" {
            Start-Installer (Get-Verified $Tool $Folder) @("--mode", "unattended", "--unattendedmodeui", "none",
                "--superpassword", "postgres", "--disable-components", "pgAdmin,stackbuilder")
        }
        "postgis" { Start-Installer (Get-Verified $Tool $Folder) @("/S") }
        "ssh" { Add-WindowsCapability -Online -Name "OpenSSH.Client~~~~0.0.1.0" | Out-Null }
        "wsl" { Start-Installer (Join-Path $env:SystemRoot "System32\wsl.exe") @("--install", "--no-distribution") }
        "uv" { Copy-Programs @(Get-ChildItem -Path (Expand-Verified $Tool $Folder) -Filter "*.exe" | ForEach-Object FullName) }
        "pnpm" {
            & $env:ComSpec /d /c "npm.cmd install --global --no-fund --no-audit pnpm@$($versions.pnpm) 2>&1"
            if ($LASTEXITCODE -ne 0) { throw "npm ended with $LASTEXITCODE. pnpm needs node." }
        }
        # Silent, it opens VS Code at the end unless told not to.
        "vscode" { Start-Installer (Get-Verified $Tool $Folder) @("/VERYSILENT", "/NORESTART", "/SP-", "/SUPPRESSMSGBOXES", "/MERGETASKS=!runcode") }
        "android" { Install-Android $Folder }
        "flutter" { Install-Flutter $Folder }
        { $_ -in "restic", "rest-server" } {
            $program = Get-ChildItem -Recurse -Path (Expand-Verified $Tool $Folder) -Filter "*.exe" | Select-Object -First 1
            $named = Join-Path $program.DirectoryName "$Tool.exe"
            if ($program.FullName -ne $named) { Move-Item -LiteralPath $program.FullName -Destination $named }
            Copy-Programs @($named)
        }
    }
}

function Test-Administrator {
    $principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Run this same script as an administrator for the tools of the machine, showing what it prints: an
# elevated process has its own console, so its output comes through a file.
function Invoke-Elevated([string[]] $Names, [string] $Folder) {
    $log = Join-Path $Folder "elevated.log"
    New-Item -ItemType File -Path $log | Out-Null
    Write-Output "Windows asks for the administrator: $($Names -join ', ')"
    $command = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" install -Tools $($Names -join ',') > `"$log`" 2>&1"
    $process = Start-Process -FilePath $env:ComSpec -Verb RunAs -WindowStyle Hidden -PassThru -ArgumentList "/d /c `"$command`""
    # Without reading it here, PowerShell 5.1 loses the exit code.
    $null = $process.Handle
    $stream = [IO.File]::Open($log, "Open", "Read", "ReadWrite")
    $reader = New-Object IO.StreamReader($stream, [Console]::OutputEncoding)
    try {
        do {
            $ended = $process.WaitForExit(500)
            $text = $reader.ReadToEnd()
            if ($text) { Write-Output $text.TrimEnd() }
        } until ($ended)
    }
    finally { $reader.Close() }
    if ($process.ExitCode -ne 0) { throw "The tools of the machine ended with $($process.ExitCode)." }
}

if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64") { throw "setup.ps1 runs on Windows x64, in PowerShell of 64 bits." }
Update-Environment
if (-not $Android) { $Android = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:LOCALAPPDATA "Android\Sdk" } }
if (-not $Flutter) { $Flutter = if ($env:FLUTTER_HOME) { $env:FLUTTER_HOME } else { Join-Path $env:LOCALAPPDATA "flutter" } }

if ($Action -eq "status") {
    foreach ($tool in $versions.Keys) {
        $state = Get-State $tool
        Write-Output ($state.Tool, $state.State, $state.Wanted, $state.Found -join "`t")
    }
    exit 0
}

# With -File, a list arrives as one text. An empty one is a mistake of who calls, and not all.
$chosen = @($versions.Keys)
if ($PSBoundParameters.ContainsKey("Tools")) { $chosen = @($Tools | ForEach-Object { $_ -split "," } | Where-Object { $_ }) }
$unknown = @($chosen | Where-Object { $_ -notin $versions.Keys })
if ($unknown) { throw "Unknown tools: $($unknown -join ', ')." }
if (-not $chosen) { throw "-Tools has no tool." }
$pending = @($versions.Keys | Where-Object { $_ -in $chosen } | Where-Object {
        $state = Get-State $_
        if ($state.State -eq "ok") { Write-Output "${_}: already $($state.Found)" | Out-Host }
        $state.State -ne "ok"
    })
$folder = Join-Path $env:TEMP "setup-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $folder | Out-Null
try {
    $elevated = @($pending | Where-Object { $_ -in $machine })
    if ($elevated -and -not (Test-Administrator)) {
        Invoke-Elevated $elevated $folder
        Update-Environment
        $pending = @($pending | Where-Object { $_ -notin $machine })
    }
    foreach ($tool in $pending) {
        Write-Output "${tool}: installing $($versions[$tool])"
        Install-Tool $tool $folder
        Update-Environment
        $state = Get-State $tool
        if ($state.State -eq "ok") { Write-Output "${tool}: $($state.Found)" }
        elseif ($tool -eq "wsl") { Write-Output "wsl: restart Windows to finish." }
        else { throw "${tool} installed, but it is $($state.State): $($state.Found), not $($state.Wanted)." }
    }
}
finally { Remove-Item -Recurse -Force -LiteralPath $folder -ErrorAction Ignore }
