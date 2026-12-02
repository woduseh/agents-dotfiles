#requires -Version 7.0
<#
.SYNOPSIS
Compile and install native Windows .exe shims for ~/bin CLI tools using rustc.
.EXAMPLE
pwsh -NoProfile -File ./scripts/build-shims.ps1
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/shim-test
#>
[CmdletBinding()]
param(
    [string]$OutDir = (Join-Path ([Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)) 'bin')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$rustc = Get-Command rustc -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $rustc) {
    throw 'rustc not found on PATH. Install Rust or rely on the .cmd wrappers synced by sync.ps1.'
}

$shimsDir = Join-Path $PSScriptRoot 'shims'
$pyShimSrc = Join-Path $shimsDir 'py-shim.rs'
$psRunSrc = Join-Path $shimsDir 'ps-run.rs'
foreach ($src in @($pyShimSrc, $psRunSrc)) {
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) {
        throw "Missing shim source: $src"
    }
}

$resolvedOut = [IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Path $resolvedOut -Force | Out-Null

$tempDir = Join-Path ([IO.Path]::GetTempPath()) "agents-dotfiles-shims-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null

try {
    $pyShimExe = Join-Path $tempDir 'py-shim.exe'
    $psRunExe = Join-Path $tempDir 'ps-run.exe'

    & $rustc.Source -C opt-level=s -C strip=symbols $pyShimSrc -o $pyShimExe
    if ($LASTEXITCODE -ne 0) { throw "rustc failed compiling py-shim.rs (exit $LASTEXITCODE)" }

    & $rustc.Source -C opt-level=s -C strip=symbols $psRunSrc -o $psRunExe
    if ($LASTEXITCODE -ne 0) { throw "rustc failed compiling ps-run.rs (exit $LASTEXITCODE)" }

    Copy-Item -LiteralPath $psRunExe -Destination (Join-Path $resolvedOut 'ps-run.exe') -Force
    $pyTools = @('fast-search', 'fast-find', 'repo-map', 'wt-init', 'gh-ship', 'uimori-oracle-sql')
    foreach ($tool in $pyTools) {
        Copy-Item -LiteralPath $pyShimExe -Destination (Join-Path $resolvedOut "$tool.exe") -Force
    }

    Write-Host "[OK] Installed ps-run.exe and $($pyTools.Count) Python .exe shims into $resolvedOut"
} finally {
    if (Test-Path -LiteralPath $tempDir) {
        Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
exit 0
