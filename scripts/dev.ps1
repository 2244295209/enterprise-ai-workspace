$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".env")) {
  Copy-Item ".env.example" ".env"
  Write-Host "Created .env from .env.example. Review secrets before production use." -ForegroundColor Yellow
}

if (-not (Test-Path "apps/api/.venv")) {
  py -3.12 -m venv apps/api/.venv
}
& "apps/api/.venv/Scripts/python.exe" -m pip install --upgrade pip
& "apps/api/.venv/Scripts/python.exe" -m pip install -r apps/api/requirements.txt
npm --prefix apps/web install

docker compose up -d postgres

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root/apps/api'; & '$Root/apps/api/.venv/Scripts/python.exe' -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root/apps/web'; npm run dev"
Write-Host "API: http://127.0.0.1:8000/health"
Write-Host "Web: http://localhost:5173"
