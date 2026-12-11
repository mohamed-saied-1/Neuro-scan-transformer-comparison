[CmdletBinding()]
param(
    [string]$ProjectRoot = (Join-Path $env:USERPROFILE 'Downloads\NEURO-SCAN-streamlit-app\Transformer-Comparison'),
    [string]$OutputRoot = '',
    [string]$NotebookPath = '',
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$MaxFileBytes = 50MB

function Write-Section([string]$Message) {
    Write-Host "`n=== $Message ===" -ForegroundColor Cyan
}

function Test-SensitivePath([string]$RelativePath) {
    $segments = $RelativePath -split '[\\/]'
    $blockedSegments = @(
        '.git', '.venv', 'venv', 'env', 'ENV', 'node_modules', '__pycache__',
        '.pytest_cache', '.mypy_cache', '.ruff_cache', '.ipynb_checkpoints',
        '.idea', '.vscode', 'wandb', 'mlruns', '.cache', 'cache', 'tmp', 'temp'
    )
    foreach ($segment in $segments) {
        if ($blockedSegments -contains $segment) { return $true }
        if ($segment -ieq 'raw' -and $RelativePath -match '(^|[\\/])data[\\/]raw([\\/]|$)') { return $true }
    }

    $leaf = [System.IO.Path]::GetFileName($RelativePath)
    if ($leaf -match '^\.env($|\.)' -and $leaf -ne '.env.example') { return $true }
    if ($leaf -match '(^|[-_.])(secret|secrets|credential|credentials)([-_.]|$)' -and $leaf -ne 'secrets.example.toml') { return $true }
    if ($leaf -match '\.(pem|key|p12|pfx|sqlite|sqlite3|db|log|tmp)$') { return $true }
    if ($leaf -in @('secrets.toml', 'service-account.json', 'id_rsa', 'id_ed25519')) { return $true }
    return $false
}

function Copy-FilteredTree {
    param(
        [Parameter(Mandatory=$true)][string]$Source,
        [Parameter(Mandatory=$true)][string]$Destination,
        [Parameter(Mandatory=$true)][string]$RelativeBase
    )

    if (-not (Test-Path -LiteralPath $Source)) { return }
    $files = Get-ChildItem -LiteralPath $Source -File -Recurse -Force -ErrorAction SilentlyContinue
    foreach ($file in $files) {
        $relativeWithin = $file.FullName.Substring($Source.TrimEnd('\').Length).TrimStart('\')
        $relative = if ($RelativeBase) { Join-Path $RelativeBase $relativeWithin } else { $relativeWithin }
        $relative = $relative -replace '\\', '/'

        if (Test-SensitivePath $relative) {
            $script:SkippedSensitive.Add($relative)
            continue
        }
        if ($file.Length -gt $MaxFileBytes) {
            $script:SkippedLarge.Add("$relative ($([math]::Round($file.Length / 1MB, 1)) MB)")
            continue
        }

        $target = Join-Path $Destination $relative
        $targetDir = Split-Path -Parent $target
        if (-not (Test-Path -LiteralPath $targetDir)) {
            New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
        }
        Copy-Item -LiteralPath $file.FullName -Destination $target -Force
        $script:CopiedFiles.Add($target)
    }
}

if (-not (Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project folder not found: $ProjectRoot`nPass -ProjectRoot with the actual Transformer-Comparison folder path."
}
$ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $parent = Split-Path -Parent $ProjectRoot
    $OutputRoot = Join-Path $parent 'NEURO-SCAN-Public-Repo'
}

$outputFullPath = [System.IO.Path]::GetFullPath($OutputRoot)
$projectPrefix = $ProjectRoot.TrimEnd('\') + '\'
if ($outputFullPath.Equals($ProjectRoot, [System.StringComparison]::OrdinalIgnoreCase) -or
    $outputFullPath.StartsWith($projectPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'OutputRoot must be a separate folder outside ProjectRoot. This prevents the release folder from copying itself.'
}

if (Test-Path -LiteralPath $OutputRoot) {
    if (-not $Force) {
        throw "Output folder already exists: $OutputRoot`nMove/delete it, choose another -OutputRoot, or use -Force to replace it."
    }
    Remove-Item -LiteralPath $OutputRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null

$script:CopiedFiles = [System.Collections.Generic.List[string]]::new()
$script:SkippedSensitive = [System.Collections.Generic.List[string]]::new()
$script:SkippedLarge = [System.Collections.Generic.List[string]]::new()

Write-Section 'Copying application source'
$rootFiles = @(
    'app.py', 'requirements.txt', 'pyproject.toml', 'runtime.txt', 'Dockerfile',
    'Makefile', 'packages.txt', '.python-version'
)
foreach ($name in $rootFiles) {
    $sourceFile = Join-Path $ProjectRoot $name
    if (Test-Path -LiteralPath $sourceFile -PathType Leaf) {
        $item = Get-Item -LiteralPath $sourceFile
        if ($item.Length -le $MaxFileBytes -and -not (Test-SensitivePath $name)) {
            Copy-Item -LiteralPath $sourceFile -Destination (Join-Path $OutputRoot $name) -Force
            $script:CopiedFiles.Add((Join-Path $OutputRoot $name))
        } else {
            $script:SkippedLarge.Add($name)
        }
    }
}

# Include other top-level Python modules and notebooks, when present.
Get-ChildItem -LiteralPath $ProjectRoot -File -Filter '*.py' -ErrorAction SilentlyContinue | ForEach-Object {
    if (-not (Test-SensitivePath $_.Name) -and $_.Length -le $MaxFileBytes) {
        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $OutputRoot $_.Name) -Force
        $script:CopiedFiles.Add((Join-Path $OutputRoot $_.Name))
    }
}
Get-ChildItem -LiteralPath $ProjectRoot -File -Filter 'NLP_Transformer_Comparison*.ipynb' -ErrorAction SilentlyContinue | ForEach-Object {
    $notebookDir = Join-Path $OutputRoot 'notebooks'
    New-Item -ItemType Directory -Path $notebookDir -Force | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $notebookDir $_.Name) -Force
    $script:CopiedFiles.Add((Join-Path $notebookDir $_.Name))
}

$folders = @('src', 'assets', '.streamlit', 'tools', 'artifacts', 'data', 'notebooks', 'tests', 'scripts')
foreach ($folder in $folders) {
    $sourceFolder = Join-Path $ProjectRoot $folder
    if (Test-Path -LiteralPath $sourceFolder -PathType Container) {
        Copy-FilteredTree -Source $sourceFolder -Destination $OutputRoot -RelativeBase $folder
    }
}

if (-not [string]::IsNullOrWhiteSpace($NotebookPath)) {
    if (-not (Test-Path -LiteralPath $NotebookPath -PathType Leaf)) {
        throw "NotebookPath not found: $NotebookPath"
    }
    $notebookDir = Join-Path $OutputRoot 'notebooks'
    New-Item -ItemType Directory -Path $notebookDir -Force | Out-Null
    $notebookName = Split-Path -Leaf $NotebookPath
    Copy-Item -LiteralPath $NotebookPath -Destination (Join-Path $notebookDir $notebookName) -Force
    $script:CopiedFiles.Add((Join-Path $notebookDir $notebookName))
}

Write-Section 'Adding GitHub documentation, images, and automation'
$kitItems = @(
    'README.md', '.gitignore', '.gitattributes', '.pre-commit-config.yaml',
    'requirements-dev.txt', 'CONTRIBUTING.md', 'SECURITY.md', 'docs',
    '.github', '.githooks', 'tools\Install-RepoHooks.ps1'
)
foreach ($relativeItem in $kitItems) {
    $sourceItem = Join-Path $PSScriptRoot $relativeItem
    if (-not (Test-Path -LiteralPath $sourceItem)) { continue }
    $destinationItem = Join-Path $OutputRoot $relativeItem
    $destinationParent = Split-Path -Parent $destinationItem
    if (-not (Test-Path -LiteralPath $destinationParent)) {
        New-Item -ItemType Directory -Path $destinationParent -Force | Out-Null
    }
    Copy-Item -LiteralPath $sourceItem -Destination $destinationItem -Recurse -Force
}

# Keep a copy of this preparation script for future maintainers.
$toolsDir = Join-Path $OutputRoot 'tools'
New-Item -ItemType Directory -Path $toolsDir -Force | Out-Null
Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $toolsDir 'Prepare-GitHubRelease.ps1') -Force

Write-Section 'Checking required files'
$required = @(
    'app.py', 'requirements.txt', 'src',
    'artifacts/scratch_transformer.pth',
    'artifacts/scratch_vocab.json',
    'artifacts/experiment_results.json',
    'artifacts/comparison_results.csv',
    'artifacts/bert_tiny/config.json'
)
$missing = @()
foreach ($item in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $OutputRoot $item))) { $missing += $item }
}
if ($missing.Count -gt 0) {
    Write-Host 'WARNING: Some expected project files were not found:' -ForegroundColor Yellow
    $missing | ForEach-Object { Write-Host "  - $_" -ForegroundColor Yellow }
    Write-Host 'The app may not start or some dashboard panels may be unavailable until these files are added.' -ForegroundColor Yellow
} else {
    Write-Host 'Core app and model artifact checks passed.' -ForegroundColor Green
}

$manifestPath = Join-Path $OutputRoot 'PUBLISH_MANIFEST.csv'
Get-ChildItem -LiteralPath $OutputRoot -File -Recurse -Force |
    Where-Object { $_.FullName -ne $manifestPath -and $_.FullName -notmatch '[\\/]\.git[\\/]' } |
    ForEach-Object {
        [PSCustomObject]@{
            Path = $_.FullName.Substring($OutputRoot.TrimEnd('\').Length).TrimStart('\') -replace '\\', '/'
            SizeMB = [math]::Round($_.Length / 1MB, 3)
        }
    } | Export-Csv -LiteralPath $manifestPath -NoTypeInformation -Encoding UTF8

$reportPath = Join-Path $OutputRoot 'PUBLISH_REPORT.txt'
$report = [System.Collections.Generic.List[string]]::new()
$report.Add('NEURO//SCAN GitHub release preparation report')
$report.Add("Created: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
$report.Add("Source folder: $(Split-Path -Leaf $ProjectRoot)")
$report.Add("Output folder: $(Split-Path -Leaf $OutputRoot)")
$report.Add("Files copied from application: $($CopiedFiles.Count)")
$report.Add("Maximum individual file size: $([math]::Round($MaxFileBytes / 1MB)) MB")
$report.Add('')
$report.Add('Files skipped because they looked sensitive or were local-only:')
if ($SkippedSensitive.Count) { $SkippedSensitive | ForEach-Object { $report.Add("  - $_") } } else { $report.Add('  (none)') }
$report.Add('')
$report.Add('Files skipped because they exceeded the GitHub-friendly size limit:')
if ($SkippedLarge.Count) { $SkippedLarge | ForEach-Object { $report.Add("  - $_") } } else { $report.Add('  (none)') }
$report.Add('')
$report.Add('Review notebooks, CSV contents, and generated outputs before publishing; this script filters filenames and folders but does not redact text inside files.')
$report.Add('')
$report.Add('Missing expected files:')
if ($missing.Count) { $missing | ForEach-Object { $report.Add("  - $_") } } else { $report.Add('  (none)') }
$report | Set-Content -LiteralPath $reportPath -Encoding UTF8

Write-Section 'Preparing the local Git repository'
$gitCommand = Get-Command git -ErrorAction SilentlyContinue
if ($gitCommand) {
    git -C $OutputRoot init -b main | Out-Null
    if ($LASTEXITCODE -ne 0) {
        git -C $OutputRoot init | Out-Null
        git -C $OutputRoot branch -M main | Out-Null
    }
    git -C $OutputRoot config core.hooksPath .githooks
    Write-Host 'Initialized a local Git repository on branch main.' -ForegroundColor Green
} else {
    Write-Host 'Git was not found in PATH. Install Git for Windows, then add this folder in GitHub Desktop.' -ForegroundColor Yellow
}

Write-Section 'Finished'
Write-Host "Prepared folder: $OutputRoot" -ForegroundColor Green
Write-Host "Review: $(Join-Path $OutputRoot 'PUBLISH_REPORT.txt')" -ForegroundColor Green
Write-Host "Manifest: $manifestPath" -ForegroundColor Green
Write-Host 'Next: open GitHub Desktop > File > Add Local Repository, select the prepared folder, review files, commit, then Publish repository as Public.' -ForegroundColor Cyan
