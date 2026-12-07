$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".env")) {
  Copy-Item ".env.example" ".env"
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  $jwtBytes = New-Object byte[] 48
  $bootstrapBytes = New-Object byte[] 36
  $encryptionBytes = New-Object byte[] 32
  $agentApiBytes = New-Object byte[] 36
  $agentSecretBytes = New-Object byte[] 36
  $rng.GetBytes($jwtBytes)
  $rng.GetBytes($bootstrapBytes)
  $rng.GetBytes($encryptionBytes)
  $rng.GetBytes($agentApiBytes)
  $rng.GetBytes($agentSecretBytes)
  $rng.Dispose()
  $jwt = [Convert]::ToBase64String($jwtBytes)
  $bootstrap = [Convert]::ToBase64String($bootstrapBytes)
  $encryptionKey = [Convert]::ToBase64String($encryptionBytes).Replace('+', '-').Replace('/', '_')
  $agentApiKey = [Convert]::ToBase64String($agentApiBytes)
  $agentSecretKey = [Convert]::ToBase64String($agentSecretBytes)
  $envText = Get-Content ".env" -Raw
  $envText = $envText.Replace("JWT_SECRET=replace-this-with-a-long-random-secret", "JWT_SECRET=$jwt")
  $envText = $envText.Replace("BOOTSTRAP_ADMIN_KEY=replace-with-a-random-one-time-bootstrap-key", "BOOTSTRAP_ADMIN_KEY=$bootstrap")
  $envText = $envText.Replace("MODEL_ENCRYPTION_KEY=replace-with-a-Fernet-key-generated-by-the-startup-script", "MODEL_ENCRYPTION_KEY=$encryptionKey")
  $envText = $envText.Replace("OPENHANDS_API_KEY=replace-with-a-random-agent-server-session-key", "OPENHANDS_API_KEY=$agentApiKey")
  $envText = $envText.Replace("OPENHANDS_SECRET_KEY=replace-with-a-random-agent-server-secret", "OPENHANDS_SECRET_KEY=$agentSecretKey")
  [System.IO.File]::WriteAllText((Join-Path $Root ".env"), $envText, [System.Text.UTF8Encoding]::new($false))
  Write-Host "Created .env and generated local development secrets." -ForegroundColor Green
  Write-Host "One-time administrator bootstrap key (save it now): $bootstrap" -ForegroundColor Yellow
}

# Upgrade older .env files created before the Agent Server integration.
$envText = Get-Content ".env" -Raw
$changed = $false
if ($envText -notmatch "(?m)^OPENHANDS_API_KEY=" -or $envText -match "OPENHANDS_API_KEY=replace-with") {
  $bytes = New-Object byte[] 36
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  $rng.GetBytes($bytes); $rng.Dispose()
  $value = [Convert]::ToBase64String($bytes)
  if ($envText -match "(?m)^OPENHANDS_API_KEY=.*$") { $envText = [regex]::Replace($envText, "(?m)^OPENHANDS_API_KEY=.*$", "OPENHANDS_API_KEY=$value") } else { $envText += "`nOPENHANDS_API_KEY=$value" }
  $changed = $true
}
if ($envText -notmatch "(?m)^OPENHANDS_SECRET_KEY=" -or $envText -match "OPENHANDS_SECRET_KEY=replace-with") {
  $bytes = New-Object byte[] 36
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  $rng.GetBytes($bytes); $rng.Dispose()
  $value = [Convert]::ToBase64String($bytes)
  if ($envText -match "(?m)^OPENHANDS_SECRET_KEY=.*$") { $envText = [regex]::Replace($envText, "(?m)^OPENHANDS_SECRET_KEY=.*$", "OPENHANDS_SECRET_KEY=$value") } else { $envText += "`nOPENHANDS_SECRET_KEY=$value" }
  $changed = $true
}
if ($changed) { [System.IO.File]::WriteAllText((Join-Path $Root ".env"), $envText, [System.Text.UTF8Encoding]::new($false)) }

if (-not (Test-Path "apps/api/.venv")) {
  py -3.12 -m venv apps/api/.venv
}
& "apps/api/.venv/Scripts/python.exe" -m pip install --upgrade pip
& "apps/api/.venv/Scripts/python.exe" -m pip install -r apps/api/requirements.txt
npm --prefix apps/web install

docker compose --profile agent up -d postgres openhands-agent-server

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root/apps/api'; & '$Root/apps/api/.venv/Scripts/python.exe' -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root/apps/web'; npm run dev"
Write-Host "API: http://127.0.0.1:8000/health"
Write-Host "API docs: http://127.0.0.1:8000/docs"
Write-Host "Web: http://localhost:5173"
