# run-dev.ps1 — start the API and the web app in two PowerShell windows.
# Run one-time setup first (see README): create backend/.venv + pip install, and
# npm install in frontend/.

$root = $PSScriptRoot

if (-not (Test-Path "$root\backend\.venv\Scripts\python.exe")) {
    Write-Error "backend\.venv not found. Do the one-time backend setup first (see README)."
    exit 1
}
if (-not (Test-Path "$root\frontend\node_modules")) {
    Write-Error "frontend\node_modules not found. Run 'npm install' in frontend\ first."
    exit 1
}

Write-Host "Starting API  -> http://localhost:8000  (docs at /docs)"
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\backend'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload"
)

Write-Host "Starting web  -> http://localhost:5173"
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\frontend'; npm run dev"
)

Write-Host ""
Write-Host "Both starting in new windows. Sign in at http://localhost:5173"
Write-Host "  admin@collagencrm.com / admin1234"
