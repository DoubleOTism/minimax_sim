# Start the simulator, the Windows version of run.sh.
# Uncomment and change a value to tune it.
# Defaults are in src\minimax_sim\config.py.
# Works in Windows PowerShell 5.1 and in PowerShell 7.
# Only ASCII in this file, Windows PowerShell 5.1 reads a file without a byte order mark in the local code page.
#
# Usage, scripts\windows\run.cmd runs this script without changing the execution policy of Windows:
#   scripts\windows\run.cmd [arguments for the app]          Python and PySide6 from .venv, made by scripts\windows\setup.cmd
#   scripts\windows\run.cmd -System [arguments for the app]  Python installed in Windows with PySide6 (py -m pip install pyside6)

param(
    [switch]$System,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$AppArgs = @()
)

# Language, cs or en
# $env:MINIMAX_LANG = "en"

# Safety cap on events of one run
# $env:MINIMAX_MAX_EVENTS = "2000000"

# Trees with more nodes than this are not drawn
# $env:MINIMAX_MAX_DRAWN_NODES = "100000"

# How the window opens: window, maximized or fullscreen
# $env:MINIMAX_WINDOW_MODE = "maximized"

# Part of the screen a normal window takes, 0.8 = 80 %
# $env:MINIMAX_WINDOW_SCALE = "0.8"

# Colour themes: system, light, or dark
# $env:MINIMAX_THEME = "dark"

# Extra presets for both tabs, a JSON file with the parts trees and tictactoe, the path is relative to the project
# $env:MINIMAX_PRESETS = "presets.example.json"

# Python command split into the program and its first arguments, "py -3" is two parts
function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) { return @("py", "-3") }
    return @("python")
}

# Work in the project folder two levels up, the current folder of the shell stays where it was after the script ends
Push-Location (Join-Path $PSScriptRoot "..\..")
try {
    # Python installed in Windows, the project is not installed, so Python looks for it in src\
    if ($System) {
        # @() keeps a one-part command an array, PowerShell would unpack it into a plain string
        $py = @(Find-Python)
        $pyArgs = @($py | Select-Object -Skip 1)

        # The check prints nothing, it only ends with 1 when PySide6 is missing
        & $py[0] @($pyArgs + @("-c", "import importlib.util, sys; sys.exit(importlib.util.find_spec('PySide6') is None)"))
        if ($LASTEXITCODE -ne 0) {
            Write-Host "The Python installed in Windows has no PySide6. Install it with: $($py -join ' ') -m pip install pyside6"
            exit 1
        }
        if ($env:PYTHONPATH) { $env:PYTHONPATH = "src;$env:PYTHONPATH" } else { $env:PYTHONPATH = "src" }
        & $py[0] @($pyArgs + @("-m", "minimax_sim") + $AppArgs)
        exit $LASTEXITCODE
    }

    # Python from .venv, the project is installed there by scripts\windows\setup.ps1
    $venvPython = Join-Path (Get-Location) ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        Write-Host "No .venv yet. Run scripts\windows\setup.cmd, or scripts\windows\run.cmd -System"
        exit 1
    }
    & $venvPython @(@("-m", "minimax_sim") + $AppArgs)
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
