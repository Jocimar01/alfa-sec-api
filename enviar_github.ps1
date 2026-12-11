# ============================================================
# enviar_github.ps1 — Envia o projeto alfa-sec-api para o GitHub
# ============================================================

$ErrorActionPreference = "Stop"

# --- CONFIGURA AQUI ---
$GitHubUsername = "Jocimar01"
$ProjectPath    = "$env:USERPROFILE\Downloads\alfa-sec-api\alfa-sec-api"  # <-- ajusta se necessário
# ----------------------

$RepoUrl = "https://github.com/$GitHubUsername/alfa-sec-api.git"

Write-Host "A entrar na pasta do projeto: $ProjectPath" -ForegroundColor Cyan
Set-Location $ProjectPath

Write-Host "A criar .gitignore..." -ForegroundColor Cyan
@"
.venv/
.env
*.db
__pycache__/
.pytest_cache/
"@ | Out-File -FilePath ".gitignore" -Encoding utf8 -Force

Write-Host "A iniciar repositório git (branch main)..." -ForegroundColor Cyan
git init -b main

Write-Host "A adicionar ficheiros..." -ForegroundColor Cyan
git add .

Write-Host "A criar o primeiro commit..." -ForegroundColor Cyan
git commit -m "feat: ALFA-Sec-API concluída (Fichas 1 a 5 + Dashboard)"

Write-Host "A associar o repositório remoto: $RepoUrl" -ForegroundColor Cyan
git remote add origin $RepoUrl

Write-Host "A enviar (push) para o GitHub..." -ForegroundColor Cyan
git push -u origin main

Write-Host "Concluído! Projeto enviado para $RepoUrl" -ForegroundColor Green