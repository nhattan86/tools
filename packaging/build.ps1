$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
& (Join-Path $root '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'build.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
