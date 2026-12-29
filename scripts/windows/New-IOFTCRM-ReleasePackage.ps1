[CmdletBinding()]
param(
    [string]$ProjectRoot = "C:\Users\DELL\Desktop\IOFT-CRM",
    [string]$OutputDirectory = "C:\Users\DELL\Desktop\IOFT-CRM-Releases"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path $ProjectRoot).Path

$FrontendDist = Join-Path $ProjectRoot "frontend\dist"
$WebConfig = Join-Path $ProjectRoot "deployment\windows\web.config"

if (-not (Test-Path $FrontendDist -PathType Container)) {
    throw "Frontend production build is missing: $FrontendDist"
}

if (-not (Test-Path $WebConfig -PathType Leaf)) {
    throw "IIS web.config is missing: $WebConfig"
}

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Stage = Join-Path $env:TEMP "IOFT-CRM-Release-$Timestamp"
$Release = Join-Path $OutputDirectory "IOFT-CRM-$Timestamp.zip"

New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
New-Item -ItemType Directory -Path $Stage -Force | Out-Null

try {
    $RobocopyArgs = @(
        $ProjectRoot,
        $Stage,
        "/E",
        "/R:2",
        "/W:2",
        "/XD",
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        "private_uploads",
        "logs",
        "backups",
        "IOFT-CRM-Releases",
        "/XF",
        ".env",
        ".env.*",
        "*.pyc",
        "*.sqlite",
        "*.sqlite3",
        "*.backup",
        "*.dump",
        "*.log",
        "*.pre-*",
        "*.pem",
        "*.key",
        "*.p12",
        "*.pfx"
    )

    & robocopy.exe @RobocopyArgs | Out-Null

    if ($LASTEXITCODE -ge 8) {
        throw "Release staging failed. Robocopy exit code: $LASTEXITCODE"
    }

    # Copy the approved production environment template.
    $SafeTemplate = Join-Path $ProjectRoot "deployment\windows\.env.production.example"

    Copy-Item $SafeTemplate `
        (Join-Path $Stage "deployment\windows\.env.production.example") `
        -Force

    # Ensure IIS configuration is available directly inside frontend/dist.
    $StagedFrontendDist = Join-Path $Stage "frontend\dist"

    Copy-Item $WebConfig `
        (Join-Path $StagedFrontendDist "web.config") `
        -Force

    # Remove sensitive and temporary files from staging.
    $ForbiddenPatterns = @(
        ".env",
        ".env.*",
        "*.pre-*",
        "*.pyc",
        "*.sqlite*",
        "*.backup",
        "*.dump",
        "*.log",
        "*.pem",
        "*.key",
        "*.p12",
        "*.pfx"
    )

    Get-ChildItem $Stage -File -Recurse -Force |
        Where-Object {
            $File = $_

            $IsForbidden = $false

            foreach ($Pattern in $ForbiddenPatterns) {
                if ($File.Name -like $Pattern) {
                    $IsForbidden = $true
                    break
                }
            }

            $IsApprovedTemplate = (
                $File.FullName -eq (
                    Join-Path $Stage "deployment\windows\.env.production.example"
                )
            )

            $IsForbidden -and -not $IsApprovedTemplate
        } |
        Remove-Item -Force

    # Confirm required production files exist.
    $RequiredFiles = @(
        "frontend\dist\index.html",
        "frontend\dist\web.config",
        "backend\requirements.txt",
        "deployment\windows\PRODUCTION-DEPLOYMENT-RUNBOOK.md",
        "deployment\windows\.env.production.example"
    )

    foreach ($RelativePath in $RequiredFiles) {
        $RequiredPath = Join-Path $Stage $RelativePath

        if (-not (Test-Path $RequiredPath -PathType Leaf)) {
            throw "Required release file missing: $RelativePath"
        }
    }

    Compress-Archive `
        -Path (Join-Path $Stage "*") `
        -DestinationPath $Release `
        -CompressionLevel Optimal

    if (-not (Test-Path $Release -PathType Leaf)) {
        throw "Release ZIP was not created."
    }

    if ((Get-Item $Release).Length -le 0) {
        throw "Release ZIP is empty."
    }

    Write-Host ""
    Write-Host "=========================================="
    Write-Host "IOFT CRM RELEASE PACKAGE CREATED"
    Write-Host "=========================================="
    Write-Host "Release: $Release"
    Write-Host "Size: $((Get-Item $Release).Length) bytes"
    Write-Host "IIS web.config included in frontend/dist."
    Write-Host "Required production files verified."
}
finally {
    if (Test-Path $Stage) {
        Remove-Item $Stage -Recurse -Force -ErrorAction SilentlyContinue
    }
}