# Run SaaSGate enterprise QA (live API :8000, UI :8080)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Push-Location (Join-Path $root "backend")
try {
    python scripts/saassgate_enterprise_qa.py
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($code -eq 0) {
    & (Join-Path $root "scripts\task-complete-chime.ps1")
} else {
    Write-Host "QA completed with failures (exit $code) — see docs/qa/SaaSGate-QA-Test-*.xlsx"
    & (Join-Path $root "scripts\task-complete-chime.ps1")
}
exit $code
