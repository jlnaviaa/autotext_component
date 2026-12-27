# =============================================================================
# test-quality.ps1 - Chequeo Automático de Calidad, Sintaxis y Seguridad (0 Tokens)
# Gauntlet Gate Automático: Ejecuta validaciones estáticas locales sin costo de IA.
# =============================================================================

param (
    [string]$TargetDir = $PSScriptRoot
)

$errorsFound = 0
$warningsFound = 0

function Write-TestResult {
    param([string]$Name, [bool]$Pass, [string]$Details = "")
    if ($Pass) {
        Write-Host "  [PASS] $Name" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $Name - $Details" -ForegroundColor Red
        $script:errorsFound++
    }
}

function Write-TestWarn {
    param([string]$Name, [string]$Details)
    Write-Host "  [WARN] $Name - $Details" -ForegroundColor Yellow
    $script:warningsFound++
}

Write-Host ""
Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host "   GAUNTLET AUTOMATIC CHECK (Zero-Token Local Validator)  " -ForegroundColor Cyan
Write-Host "   Directorio: $TargetDir" -ForegroundColor DarkCyan
Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host ""

# Recorrido único de archivos (optimizado para SMB y disco local)
$allFiles = Get-ChildItem -Path $TargetDir -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -notmatch '\\(\.git|vendor|node_modules|__pycache__|dist)\\' }

# 1. Validación de Sintaxis PowerShell (.ps1)
Write-Host "[1/6] Validando sintaxis de scripts PowerShell (.ps1)..." -ForegroundColor White
$psScripts = $allFiles | Where-Object { $_.Extension -eq ".ps1" }

foreach ($script in $psScripts) {
    $content = Get-Content -Path $script.FullName -Raw -Encoding utf8
    $tokens = $null
    $errors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseInput($content, [ref]$tokens, [ref]$errors)
    
    $relPath = $script.FullName.Replace($TargetDir, "").TrimStart("\")
    if ($errors.Count -eq 0) {
        Write-TestResult "PS Syntax: $relPath" $true
    } else {
        $firstErr = $errors[0].Message
        Write-TestResult "PS Syntax: $relPath" $false "Línea $($errors[0].Extent.StartLineNumber): $firstErr"
    }
}

# 2. Validación de Archivos JSON (.json)
Write-Host ""
Write-Host "[2/6] Validando formato de archivos JSON (.json)..." -ForegroundColor White
$jsonFiles = $allFiles | Where-Object { $_.Extension -eq ".json" -and $_.Name -ne "package-lock.json" }

foreach ($jsonFile in $jsonFiles) {
    $relPath = $jsonFile.FullName.Replace($TargetDir, "").TrimStart("\")
    try {
        $content = Get-Content -Path $jsonFile.FullName -Raw -Encoding utf8
        $null = ConvertFrom-Json -InputObject $content -ErrorAction Stop
        Write-TestResult "JSON Parse: $relPath" $true
    } catch {
        Write-TestResult "JSON Parse: $relPath" $false $_.Exception.Message
    }
}

# 3. Auditoría de Seguridad (Búsqueda de Secretos en texto plano en código y Markdown)
Write-Host ""
Write-Host "[3/6] Auditando presencia de secretos y credenciales..." -ForegroundColor White
$sensitivePatterns = @(
    '(?i)password\s*=\s*["''][^"'']{4,}["'']',
    '(?i)api[_-]?key\s*=\s*["''][^"'']{8,}["'']',
    '(?i)secret\s*=\s*["''][^"'']{8,}["'']',
    '(?i)token\s*=\s*["''][^"'']{8,}["'']',
    '(?i)(contrase[ñn]a|password)\s*(permanente\s*)?[:=]?\s*[`"''''](?![<\$])[^`"'''']{4,}[`"'''']',
    'BEGIN (RSA|EC|OPENSSH) PRIVATE KEY'
)

$textExts = @(".ps1", ".json", ".yml", ".yaml", ".md", ".js", ".ts", ".tsx", ".css", ".html", ".py")
$textFiles = $allFiles | Where-Object { $textExts -contains $_.Extension -and $_.Name -ne "test-quality.ps1" }

$secretViolations = 0
foreach ($file in $textFiles) {
    $content = Get-Content -Path $file.FullName -Raw -Encoding utf8
    if ([string]::IsNullOrEmpty($content)) { continue }
    $relPath = $file.FullName.Replace($TargetDir, "").TrimStart("\")
    
    foreach ($pattern in $sensitivePatterns) {
        if ($content -match $pattern) {
            Write-TestResult "Security Secret Leak: $relPath" $false "Posible secreto detectado por regex: $pattern"
            $secretViolations++
            break
        }
    }
}
if ($secretViolations -eq 0) {
    Write-TestResult "Seguridad: Cero secretos en texto plano" $true
}

# 4. Verificación de Límites de Contexto (Tokens Saver: AGENTS.md, agy_config.md, snapshot <= 8 líneas)
Write-Host ""
Write-Host "[4/6] Verificando límites de contexto (Economía de Tokens)..." -ForegroundColor White

$agentsPath = Join-Path $TargetDir "AGENTS.md"
if (Test-Path $agentsPath) {
    $size = (Get-Item $agentsPath).Length
    if ($size -le 1536) {
        Write-TestResult "AGENTS.md presente y compacto ($size bytes <= 1.5 KB)" $true
    } elseif ($size -le 2048) {
        Write-TestWarn "AGENTS.md supera 1.5 KB ideal ($size bytes)" "Mantener < 1.5 KB según agent-constructor"
    } else {
        Write-TestWarn "AGENTS.md excede tamaño recomendado" "Tamaño: $size bytes (Recomendado < 1.5 KB)"
    }
} else {
    Write-TestWarn "AGENTS.md ausente" "Se recomienda crear AGENTS.md en la raíz del proyecto"
}

$agyConfigPath = Join-Path $TargetDir "agy_config.md"
if (Test-Path $agyConfigPath) {
    $size = (Get-Item $agyConfigPath).Length
    $rawAgy = Get-Content $agyConfigPath -Raw -Encoding utf8
    $hasSnapshot = $rawAgy -match '## Estado Actual \(snapshot\)'
    
    # Verificar longitud del bloque snapshot (máx 8 líneas según project-snapshot)
    $snapshotLines = 0
    if ($hasSnapshot -and $rawAgy -match '(?ms)^## Estado Actual \(snapshot\)\r?\n(.*?)(?=\r?\n## |\z)') {
        $blockText = $Matches[0].TrimEnd()
        $snapshotLines = ($blockText -split '\r?\n').Count
    }

    if (-not $hasSnapshot) {
        Write-TestResult "agy_config.md tiene bloque snapshot" $false "Falta el bloque '## Estado Actual (snapshot)'"
    } elseif ($snapshotLines -gt 8) {
        Write-TestWarn "Bloque snapshot en agy_config.md supera 8 líneas ($snapshotLines líneas)" "Reducir según project-snapshot"
    } elseif ($size -le 3072) {
        Write-TestResult "agy_config.md compacto ($size bytes <= 3 KB) y snapshot ($snapshotLines líneas <= 8)" $true
    } else {
        Write-TestWarn "agy_config.md excede 3 KB" "Tamaño: $size bytes (Aplica context-splitter)"
    }
}

# 5. Compatibilidad ARM64 en Docker (NAS)
Write-Host ""
Write-Host "[5/6] Verificando compatibilidad de contenedores Docker (NAS ARM64)..." -ForegroundColor White
$dockerFiles = $allFiles | Where-Object { $_.Name -like "*docker-compose*.yml" }

foreach ($dFile in $dockerFiles) {
    $relPath = $dFile.FullName.Replace($TargetDir, "").TrimStart("\")
    $content = Get-Content -Path $dFile.FullName -Raw -Encoding utf8
    
    if ($content -match 'platform:\s*linux/amd64') {
        Write-TestWarn "Docker ARM64: $relPath" "Emulación forzada linux/amd64 detectada. Afectará el rendimiento del NAS."
    } else {
        Write-TestResult "Docker Arch: $relPath" $true
    }
}

# 6. AutoText v14: auditoría estricta de catálogos .md, tests Python y checks React opcionales
Write-Host ""
Write-Host "[6/6] Validando AutoText v14 (catálogos .md, tests Python y app React)..." -ForegroundColor White

$auditScript = Join-Path $TargetDir "audit_catalogs_md.py"
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ((Test-Path $auditScript) -and $pythonCmd) {
    Push-Location $TargetDir
    try {
        $null = & python $auditScript --strict --summary-json
        Write-TestResult "audit_catalogs_md.py --strict" ($LASTEXITCODE -eq 0) "Exit code: $LASTEXITCODE"
    } finally {
        Pop-Location
    }
} else {
    Write-TestWarn "audit_catalogs_md.py omitido" "Script o intérprete python no disponible"
}

$testsDir = Join-Path $TargetDir "tests"
if ((Test-Path $testsDir) -and $pythonCmd) {
    Push-Location $TargetDir
    try {
        $null = & python -m unittest discover -s tests -p "test_*.py"
        Write-TestResult "Python unittest (tests/)" ($LASTEXITCODE -eq 0) "Exit code: $LASTEXITCODE"
    } finally {
        Pop-Location
    }
} else {
    Write-TestWarn "tests Python omitidos" "Carpeta tests/ o intérprete python no disponible"
}

$appDir = Join-Path $TargetDir "app"
$localNodeModules = Join-Path $appDir "node_modules"
if (Test-Path $localNodeModules) {
    Push-Location $appDir
    try {
        $null = & npm run typecheck
        Write-TestResult "React typecheck (tsc --noEmit)" ($LASTEXITCODE -eq 0) "Exit code: $LASTEXITCODE"
        $null = & npm test
        Write-TestResult "React unit tests (vitest run)" ($LASTEXITCODE -eq 0) "Exit code: $LASTEXITCODE"
    } finally {
        Pop-Location
    }
} else {
    Write-Host "  [INFO] app\node_modules ausente (STRAT-01 SMB): se omiten typecheck/vitest; ejecutarlos en SSD local." -ForegroundColor DarkGray
}

# Resumen Final
Write-Host ""
Write-Host "===========================================================" -ForegroundColor Cyan
if ($errorsFound -eq 0) {
    Write-Host "  RESULTADO: GAUNTLET SUPERADO [0 Errores | $warningsFound Advertencias]" -ForegroundColor Green
    Write-Host "===========================================================" -ForegroundColor Cyan
    exit 0
} else {
    Write-Host "  RESULTADO: GAUNTLET FALLIDO [$errorsFound Errores | $warningsFound Advertencias]" -ForegroundColor Red
    Write-Host "  Corrige los fallos antes de reportar la tarea o hacer commit." -ForegroundColor Red
    Write-Host "===========================================================" -ForegroundColor Cyan
    exit 1
}
