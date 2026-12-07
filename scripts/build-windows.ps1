$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) { throw "Rust/Cargo is required. Install it from https://rustup.rs/" }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js 22+ is required." }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "npm is required." }

npm --prefix apps/web install
if (-not (Get-Command cargo-tauri -ErrorAction SilentlyContinue)) {
  Write-Host "Installing Tauri CLI 2..."
  cargo install tauri-cli --version "^2"
}
Push-Location apps/desktop
try {
  cargo tauri build
} finally {
  Pop-Location
}
Write-Host "Windows installers are under apps/desktop/target/release/bundle/"
