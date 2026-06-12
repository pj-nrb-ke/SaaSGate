# Product sign-off: unittest suites + live checklist against target env.
$ErrorActionPreference = "Stop"
# Python logging writes to stderr; do not treat as terminating errors.
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "[signoff] Backend unit/integration tests..."
Push-Location "$Root\backend"
cmd /c "python -m unittest tests.test_saassgate_manifest tests.test_saassgate_operator_auth tests.test_saassgate_phase7 tests.test_saassgate_phase8 tests.test_saassgate_e2e_integration -q 2>nul"
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }

$env:SAASGATE_E2E_BASE = "http://127.0.0.1:8000"
$env:SAASGATE_E2E_FORCE = "1"
# Always align with backend/.env (Docker uses the same file).
$opLine = Get-Content "$Root\backend\.env" -ErrorAction SilentlyContinue |
    Where-Object { $_ -match '^SAASGATE_OPERATOR_TOKEN=' } |
    Select-Object -First 1
if ($opLine) {
    $env:SAASGATE_OPERATOR_TOKEN = ($opLine -split '=', 2)[1].Trim()
}
Write-Host "[signoff] Live API E2E (8000)..."
cmd /c "python -m unittest tests.test_saassgate_e2e_live -q 2>nul"
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }

$env:SAASGATE_SIGNOFF_BASE = "http://127.0.0.1:8000"
$env:SAASGATE_UI_BASE = "http://127.0.0.1:8080"
Write-Host "[signoff] Product checklist script..."
python scripts/saassgate_product_signoff.py
$code = $LASTEXITCODE
Pop-Location

if ($code -ne 0) { exit $code }

Write-Host "[signoff] Frontend build..."
Push-Location "$Root\frontend"
cmd /c "npm run build --silent 2>nul"
$buildCode = $LASTEXITCODE
Pop-Location
if ($buildCode -ne 0) { exit $buildCode }
Write-Host "[signoff] Complete. See docs/SAASGATE_PRODUCT_SIGNOFF.md"
