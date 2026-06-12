# SaaSGate QA-005 targeted retest (live API :8000, UI :8080)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Push-Location (Join-Path $root "backend")
try {
    python -m pip install -q openpyxl playwright 2>$null
    python -m playwright install chromium 2>$null
    python scripts/saassgate_qa_005_targeted_retest.py
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($code -eq 0) {
    Write-Host "QA-005 passed (no FAIL)" -ForegroundColor Green
} else {
    Write-Host "QA-005 completed with failures (exit $code) — see docs/qa/SaaSGate-QA-Test-005.xlsx"
}
exit $code
