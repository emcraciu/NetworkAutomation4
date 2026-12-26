# Create an isolated virtual environment for the Module 1 lab scripts (Windows).
# Students MUST run this instead of installing packages into their system Python.
# Usage:  .\setup_venv.ps1
$ErrorActionPreference = "Stop"

$venvDir = ".venv"
$pythonBin = if ($env:PYTHON_BIN) { $env:PYTHON_BIN } else { "python" }

& $pythonBin -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 'ERROR: Python 3.11+ required, found ' + sys.version.split()[0])"
if ($LASTEXITCODE -ne 0) { exit 1 }

if (-not (Test-Path $venvDir)) {
    & $pythonBin -m venv $venvDir
    Write-Host "Created $venvDir"
} else {
    Write-Host "$venvDir already exists - reusing it"
}

& "$venvDir\Scripts\python.exe" -m pip install --upgrade pip | Out-Null
& "$venvDir\Scripts\python.exe" -m pip install -r requirements.txt

Write-Host ""
Write-Host "Done. Activate with:  .\$venvDir\Scripts\Activate.ps1"
