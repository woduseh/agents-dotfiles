#requires -Version 7.0
<#
.SYNOPSIS
Compile and install native Windows .exe shims and the Antigravity hook using rustc.
.EXAMPLE
pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims
#>
[CmdletBinding()]
param(
    [string]$OutDir = (Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)) 'bin'),
    [switch]$InstallHooks,
    [string]$HomePath = [Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$rustc = Get-Command rustc -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $rustc) {
    throw 'rustc not found on PATH. Install Rust or rely on the .cmd wrappers synced by sync.ps1.'
}

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$shimsDir = Join-Path $PSScriptRoot 'shims'
$sources = @{
    pyShim  = Join-Path $shimsDir 'py-shim.rs'
    psRun   = Join-Path $shimsDir 'ps-run.rs'
    py3Shim = Join-Path $shimsDir 'python3-shim.rs'
    agyHook = Join-Path $shimsDir 'agy-hook.rs'
}
foreach ($entry in $sources.GetEnumerator()) {
    if (-not (Test-Path -LiteralPath $entry.Value -PathType Leaf)) {
        throw "Missing shim source: $($entry.Value)"
    }
}

$resolvedOut = [IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Path $resolvedOut -Force | Out-Null

foreach ($stale in @(Get-ChildItem -LiteralPath $resolvedOut -Filter '*.exe.old' -File -ErrorAction SilentlyContinue)) {
    Remove-Item -LiteralPath $stale.FullName -Force -ErrorAction SilentlyContinue
}

function Install-Binary {
    param([string]$Source, [string]$Destination)
    $stage = "$Destination.new"
    Copy-Item -LiteralPath $Source -Destination $stage -Force
    try {
        [IO.File]::Move($stage, $Destination, $true)
    } catch {
        $old = "$Destination.old"
        if (Test-Path -LiteralPath $old) {
            Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue
        }
        [IO.File]::Move($Destination, $old)
        [IO.File]::Move($stage, $Destination)
    }
}

$tempDir = Join-Path ([IO.Path]::GetTempPath()) "agents-dotfiles-shims-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

try {
    $rustFlags = @('--edition', '2021', '-O', '-C', 'debuginfo=0', '-C', 'strip=symbols')
    if ($IsWindows) {
        $rustFlags += @('-C', 'link-arg=/DEBUG:NONE')
    }

    $pyShimExe = Join-Path $tempDir 'py-shim.exe'
    $psRunExe = Join-Path $tempDir 'ps-run.exe'
    $py3ShimExe = Join-Path $tempDir 'python3.exe'
    $agyHookExe = Join-Path $tempDir 'agy-hook.exe'

    foreach ($job in @(
        @{ Src = $sources.pyShim; Out = $pyShimExe }
        @{ Src = $sources.psRun; Out = $psRunExe }
        @{ Src = $sources.py3Shim; Out = $py3ShimExe }
        @{ Src = $sources.agyHook; Out = $agyHookExe }
    )) {
        & $rustc.Source @rustFlags $job.Src -o $job.Out
        if ($LASTEXITCODE -ne 0) {
            throw "rustc failed compiling $($job.Src) (exit $LASTEXITCODE)"
        }
    }

    Install-Binary $psRunExe (Join-Path $resolvedOut 'ps-run.exe')
    Install-Binary $py3ShimExe (Join-Path $resolvedOut 'python3.exe')
    Install-Binary $agyHookExe (Join-Path $resolvedOut 'agy-hook.exe')

    $pyTools = @('fast-search', 'fast-find', 'repo-map', 'wt-init', 'gh-ship', 'uimori-oracle-sql')
    foreach ($tool in $pyTools) {
        Install-Binary $pyShimExe (Join-Path $resolvedOut "$tool.exe")
    }

    Write-Host "[OK] Installed agy-hook.exe, python3.exe, ps-run.exe, and $($pyTools.Count) Python .exe shims into $resolvedOut"

    if ($InstallHooks) {
        $templatePath = Join-Path $repoRoot 'config/antigravity/hooks.json'
        if (-not (Test-Path -LiteralPath $templatePath -PathType Leaf)) {
            throw "Missing hook template: $templatePath"
        }
        $installedHookExe = [IO.Path]::GetFullPath((Join-Path $resolvedOut 'agy-hook.exe'))
        $escapedExe = ($installedHookExe | ConvertTo-Json).Trim('"')
        $rendered = (Get-Content -LiteralPath $templatePath -Raw).Replace('{{AGY_HOOK_EXE}}', $escapedExe)
        $templateObj = $rendered | ConvertFrom-Json -AsHashtable

        $resolvedHome = [IO.Path]::GetFullPath($HomePath)
        $hooksDest = Join-Path $resolvedHome '.gemini/config/hooks.json'
        New-Item -ItemType Directory -Path (Split-Path -Parent $hooksDest) -Force | Out-Null

        $merged = [ordered]@{}
        if (Test-Path -LiteralPath $hooksDest -PathType Leaf) {
            $existing = Get-Content -LiteralPath $hooksDest -Raw | ConvertFrom-Json -AsHashtable
            foreach ($k in $existing.Keys) {
                $merged[$k] = $existing[$k]
            }
        }
        foreach ($k in $templateObj.Keys) {
            $merged[$k] = $templateObj[$k]
        }

        $jsonOut = ($merged | ConvertTo-Json -Depth 10) + "`n"
        [IO.File]::WriteAllText($hooksDest, $jsonOut, [Text.UTF8Encoding]::new($false))
        Write-Host "[OK] Updated Antigravity hook config at $hooksDest -> $installedHookExe"
    }
} finally {
    if (Test-Path -LiteralPath $tempDir) {
        Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
exit 0
