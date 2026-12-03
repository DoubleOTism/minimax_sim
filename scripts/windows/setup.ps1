# Create .venv and install the project (editable) with dev tools, the Windows version of setup.sh.
# When Windows has no Python 3.12 or newer, it is downloaded from python.org and installed first, for this user only.
# Only ASCII in this file, Windows PowerShell 5.1 reads a file without a byte order mark in the local code page.
# Usage: scripts\windows\setup.cmd [python], or with PowerShell directly: scripts\windows\setup.ps1 [python]
# Works in Windows PowerShell 5.1 and in PowerShell 7.

param([string]$Python = "")

# Lowest Python the project runs on, the same as requires-python in pyproject.toml
$MinimumVersion = "3.12"

# Python installed when none is found, the last 3.12 release with an installer for Windows
$InstallVersion = "3.12.10"

# Run a program and stop the script when it fails, native programs do not stop it by themselves
function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

# Whether a Python command runs and is new enough
# The python from the Microsoft Store placeholder only prints a hint and fails, so it does not pass
function Test-Python([string[]]$Command) {
    if (-not (Get-Command $Command[0] -ErrorAction SilentlyContinue)) { return $false }
    $check = "import sys; sys.exit(sys.version_info < ($($MinimumVersion.Replace('.', ', '))))"
    & $Command[0] @(@($Command | Select-Object -Skip 1) + @("-c", $check)) *> $null
    return $LASTEXITCODE -eq 0
}

# First Python command that is new enough, as the program and its first arguments, $null if there is none
# The py launcher comes first, it picks the newest installed Python
function Find-Python([string]$Wanted) {
    $candidates = @(
        , @("py", "-3")
        , @("python")
        , @(Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe")
    )
    if ($Wanted) { $candidates = @(, @($Wanted)) }
    foreach ($command in $candidates) {
        if (Test-Python $command) { return , $command }
    }
    return $null
}

# Download the official installer and install Python for this user, no administrator rights are needed
# The installer adds Python and the py launcher to PATH, this window then reads PATH again
function Install-Python([string]$Version) {
    $arch = if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { "arm64" } else { "amd64" }
    $file = "python-$Version-$arch.exe"
    $installer = Join-Path $env:TEMP $file

    # PowerShell 5.1 may not offer TLS 1.2 on its own and its progress bar slows the download a lot
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = "SilentlyContinue"
    try {
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/$Version/$file" -OutFile $installer -UseBasicParsing
    }
    catch {
        Write-Host "Download failed: $($_.Exception.Message)"
        exit 1
    }

    # The installer is a window program, & would not wait for it
    $arguments = @("/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=1", "Include_test=0")
    $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
    Remove-Item $installer -ErrorAction SilentlyContinue
    if ($process.ExitCode -ne 0) {
        Write-Host "The Python installer ended with code $($process.ExitCode)."
        exit 1
    }
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
        [Environment]::GetEnvironmentVariable("Path", "User")
}

# Work in the project folder two levels up, the current folder of the shell stays where it was after the script ends
Push-Location (Join-Path $PSScriptRoot "..\..")
try {
    $py = Find-Python $Python
    if (-not $py -and -not $Python) {
        Write-Host "Python $MinimumVersion or newer not found, installing Python $InstallVersion from python.org"
        Install-Python $InstallVersion
        $py = Find-Python ""
    }
    if (-not $py) {
        Write-Host "Python $MinimumVersion or newer not found."
        Write-Host "Install it from https://www.python.org/downloads/ and run the setup again."
        exit 1
    }

    Write-Host "Python: $($py -join ' ')"
    Invoke-Checked $py[0] @(@($py | Select-Object -Skip 1) + @("-m", "venv", ".venv"))

    $venvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"
    Invoke-Checked $venvPython @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Checked $venvPython @("-m", "pip", "install", "-e", ".[dev]")

    Write-Host ""
    Write-Host "Done, start the app with scripts\windows\run.cmd"
}
finally {
    Pop-Location
}
