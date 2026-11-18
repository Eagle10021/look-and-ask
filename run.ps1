# Starts the Look & Ask services that config\config.yaml places on this laptop (Windows).
#   .\run.ps1            create .venv and install on first run, then start
#   .\run.ps1 -Install   reinstall the requirements, then start
#   .\run.ps1 -List      show the layout and service URLs only
param([switch]$Install, [switch]$List)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = ".\.venv\Scripts\python.exe"
$fresh = $false
if (-not (Test-Path $py)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3.12 -m venv .venv }
    else { Write-Error "Python 3.12 not found. Run installer\install.bat first." }
    $fresh = $true
}

if ($List) {
    & $py -m pip install -q -r requirements\base.txt
    & $py -m services.launch --list
    exit $LASTEXITCODE
}
if ($fresh -or $Install) {
    & $py -m pip install -q -r requirements\base.txt
    & $py -m services.launch --install
}
& $py -m services.launch
