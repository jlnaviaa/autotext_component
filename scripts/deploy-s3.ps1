<#
.SYNOPSIS
    Despliega el build estático PWA de AutoText v14 hacia un bucket de Amazon S3
    con cabeceras Cache-Control optimizadas para reducir tráfico al mínimo.
.EXAMPLE
    .\scripts\deploy-s3.ps1 -BucketName "mi-bucket-autotext" -Profile "default"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$BucketName,

    [string]$Prefix = "",

    [string]$Profile = "",

    [string]$CloudFrontDistributionId = ""
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    Write-Error "AWS CLI no encontrado. Instala AWS CLI v2 y configura tus credenciales localmente (aws configure)."
    exit 1
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$appDir = Join-Path $repoRoot "app"
$distDir = Join-Path $appDir "dist"

Write-Host "[1/4] Auditando catálogos clínicos (.md, Tier 0 estricto)..." -ForegroundColor Cyan
python (Join-Path $repoRoot "audit_catalogs_md.py") --strict
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/4] Probando y construyendo aplicación React + PWA (prebuild ejecuta build_modular.py --v14-only)..." -ForegroundColor Cyan
Push-Location $appDir
try {
    npm run typecheck
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    npm test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    npm run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}

$targetUri = if ($Prefix) { "s3://$BucketName/$($Prefix.Trim('/'))" } else { "s3://$BucketName" }
$profileArgs = if ($Profile) { @("--profile", $Profile) } else { @() }

Write-Host "[3/4] Sincronizando assets inmutables (max-age=1 año) -> $targetUri/assets..." -ForegroundColor Cyan
aws s3 sync (Join-Path $distDir "assets") "$targetUri/assets" `
    --delete `
    --cache-control "public, max-age=31536000, immutable" `
    @profileArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[4/4] Sincronizando shell PWA y catálogos JSON (revalidación ETag) -> $targetUri..." -ForegroundColor Cyan
aws s3 sync $distDir $targetUri `
    --delete `
    --exclude "assets/*" `
    --cache-control "no-cache" `
    @profileArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if ($CloudFrontDistributionId) {
    Write-Host "[EXTRA] Invalidando CloudFront ($CloudFrontDistributionId)..." -ForegroundColor Yellow
    aws cloudfront create-invalidation `
        --distribution-id $CloudFrontDistributionId `
        --paths "/index.html" "/sw.js" "/manifest.webmanifest" "/data/*" `
        @profileArgs
}

Write-Host "[OK] Despliegue S3 completado: $targetUri" -ForegroundColor Green
