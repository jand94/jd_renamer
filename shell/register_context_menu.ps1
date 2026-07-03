# JD Renamer – Explorer Kontextmenü registrieren (Admin-PowerShell)
param(
    [switch]$Unregister,
    [switch]$UseExe
)

$ErrorActionPreference = "Stop"

if ($UseExe) {
    $launcher = Join-Path $PSScriptRoot ".." "dist" "JD_Renamer" "JD_Renamer.exe" | Resolve-Path
    if ($Unregister) {
        & $launcher --unregister-shell
    } else {
        & $launcher --register-shell
    }
    exit $LASTEXITCODE
}

$venvPython = Join-Path $PSScriptRoot ".." ".venv" "Scripts" "python.exe" | Resolve-Path

if ($Unregister) {
    & $venvPython -m jd_renamer --unregister-shell
} else {
    & $venvPython -m jd_renamer --register-shell
}
