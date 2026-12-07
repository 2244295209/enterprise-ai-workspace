$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".env")) {
  Copy-Item ".env.example" ".env"
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  $jwtBytes = New-Object byte[] 48
  $bootstrapBytes = New-Object byte[] 36
  $encryptionBytes = New-Object byte[] 32
  $rng.GetBytes($jwtBytes)
  $rng.GetBytes($bootstrapBytes)
  $rng.GetBytes($encryptionBytes)
  $rng.Dispose()
  $jwt = [Convert]::ToBase64String($jwtBytes)
  $bootstrap = [Convert]::ToBase64String($bootstrapBytes)
  $encryptionKey = [Convert]::ToBase64String($encryptionBytes).Replace('+', '-').Replace('/', '_')
  $envText = Get-Content ".env" -Raw
  $envText = $envText.Replace("JWT_SECRET=replace-this-with-a-long-random-secret", "JWT_SECRET=$jwt")
  $envText = $envText.Replace("BOOTSTRAP_ADMIN_KEY=replace-with-a-random-one-time-bootstrap-key", "BOOTSTRAP_ADMIN_KEY=$bootstrap")
  $envText = $envText.Replace("MODEL_ENCRYPTION_KEY=replace-with-a-Fernet-key-generated-by-the-startup-script", "MODEL_ENCRYPTION_KEY=$encryptionKey")
  [System.IO.File]::WriteAllText((Join-Path $Root ".env"), $envText, [System.Text.UTF8Encoding]::new($false))
  Write-Host "Created .env and generated local development secrets." -ForegroundColor Green
  Write-Host "One-time administrator bootstrap key (save it now): $bootstrap" -ForegroundColor Yellow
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
Write-Host "API docs: http://127.0.0.1:8000/docs"
Write-Host "Web: http://localhost:5173"
