#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$resolvedRoot = [IO.Path]::GetFullPath($RepoRoot)
$problems = [Collections.Generic.List[string]]::new()

function Add-Problem {
    param([string]$Message)
    $problems.Add($Message)
}

function Normalize-Rel {
    param([string]$Path)
    $Path.Replace('\', '/').TrimStart('./')
}

$manifestPath = Join-Path $resolvedRoot 'manifest.psd1'
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "Missing manifest.psd1 at $manifestPath"
}
$manifest = Import-PowerShellDataFile -LiteralPath $manifestPath

$seenRepos = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$seenHomes = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach ($entry in @($manifest.Files)) {
    $repoRel = Normalize-Rel ([string]$entry.Repository)
    $homeRel = Normalize-Rel ([string]$entry.Home)
    if (-not $seenRepos.Add($repoRel)) {
        Add-Problem "manifest.psd1: duplicate Repository entry '$repoRel'. Remove the duplicate."
    }
    if (-not $seenHomes.Add($homeRel)) {
        Add-Problem "manifest.psd1: duplicate Home entry '$homeRel'. Map each home target once."
    }
    $full = Join-Path $resolvedRoot $repoRel
    if (-not (Test-Path -LiteralPath $full -PathType Leaf)) {
        Add-Problem "manifest.psd1: missing file '$repoRel'. Create the file or remove the manifest entry."
    }
}

$binDir = Join-Path $resolvedRoot 'scripts/bin'
if (Test-Path -LiteralPath $binDir -PathType Container) {
    $binFiles = @(Get-ChildItem -LiteralPath $binDir -File | Sort-Object Name)
    foreach ($file in $binFiles) {
        $rel = "scripts/bin/$($file.Name)"
        if (-not $seenRepos.Contains($rel)) {
            Add-Problem "scripts/bin/$($file.Name): not listed in manifest.psd1. Add it to Files in manifest.psd1 or delete the unused helper."
        }
    }

    $pyStems = [Collections.Generic.List[string]]::new()
    foreach ($file in $binFiles) {
        if ($file.Extension -eq '.py') {
            $stem = [IO.Path]::GetFileNameWithoutExtension($file.Name)
            $pyStems.Add($stem)
            $cmdPath = Join-Path $binDir "$stem.cmd"
            if (-not (Test-Path -LiteralPath $cmdPath -PathType Leaf)) {
                Add-Problem "scripts/bin/$($file.Name): missing fallback wrapper scripts/bin/$stem.cmd. Add the .cmd wrapper and list it in manifest.psd1."
            }
        }
    }

    $buildShimsPath = Join-Path $resolvedRoot 'scripts/build-shims.ps1'
    if (Test-Path -LiteralPath $buildShimsPath -PathType Leaf) {
        $buildText = Get-Content -LiteralPath $buildShimsPath -Raw
        $pyToolsMatch = [regex]::Match($buildText, '\$pyTools\s*=\s*@\(([^)]*)\)')
        if (-not $pyToolsMatch.Success) {
            Add-Problem 'scripts/build-shims.ps1: could not find $pyTools array.'
        } else {
            $shimTools = @(
                [regex]::Matches($pyToolsMatch.Groups[1].Value, "'([^']+)'") |
                    ForEach-Object { $_.Groups[1].Value }
            )
            $expectedShimTools = @($pyStems | Where-Object { $_ -ne 'ps-run' })
            foreach ($stem in $expectedShimTools) {
                if ($shimTools -notcontains $stem) {
                    Add-Problem "scripts/bin/$stem.py: missing from `$pyTools in scripts/build-shims.ps1. Add '$stem' to `$pyTools so a native .exe shim is built."
                }
            }
            foreach ($tool in $shimTools) {
                if ($expectedShimTools -notcontains $tool) {
                    Add-Problem "scripts/build-shims.ps1: `$pyTools lists '$tool' but scripts/bin/$tool.py does not exist. Remove '$tool' or add the script."
                }
            }
        }
    }
    if ($pyStems -contains 'ps-run' -and -not (Test-Path -LiteralPath (Join-Path $resolvedRoot 'scripts/shims/ps-run.rs') -PathType Leaf)) {
        Add-Problem 'scripts/bin/ps-run.py: missing dedicated native shim scripts/shims/ps-run.rs.'
    }
}

$hooksPath = Join-Path $resolvedRoot 'config/antigravity/hooks.json'
$hookSourcePath = Join-Path $resolvedRoot 'scripts/shims/agy-hook.rs'
if ((Test-Path -LiteralPath $hooksPath -PathType Leaf) -and (Test-Path -LiteralPath $hookSourcePath -PathType Leaf)) {
    $hooks = Get-Content -LiteralPath $hooksPath -Raw | ConvertFrom-Json -AsHashtable
    $spec = $hooks['antigravity-speedup']
    if (-not ($spec -is [hashtable]) -or -not $spec['enabled']) {
        Add-Problem 'config/antigravity/hooks.json: antigravity-speedup must exist and have enabled=true.'
    } else {
        $hookSrc = Get-Content -LiteralPath $hookSourcePath -Raw
        $preEntries = @($spec['PreToolUse'])
        foreach ($entry in $preEntries) {
            $matcher = [string]$entry['matcher']
            foreach ($tool in ($matcher -split '\|' | Where-Object { $_ })) {
                if ($hookSrc -notmatch ('"' + [regex]::Escape($tool) + '"')) {
                    Add-Problem "config/antigravity/hooks.json: PreToolUse matcher tool '$tool' is not handled in scripts/shims/agy-hook.rs."
                }
            }
            foreach ($h in @($entry['hooks'])) {
                if ([string]$h['command'] -ne '{{AGY_HOOK_EXE}}') {
                    Add-Problem "config/antigravity/hooks.json: PreToolUse hook command must be '{{AGY_HOOK_EXE}}'."
                }
            }
        }
        foreach ($h in @($spec['SessionStart'])) {
            if ([string]$h['command'] -ne '{{AGY_HOOK_EXE}}') {
                Add-Problem "config/antigravity/hooks.json: SessionStart hook command must be '{{AGY_HOOK_EXE}}'."
            }
        }
        foreach ($entry in @($spec['PostToolUse'])) {
            foreach ($h in @($entry['hooks'])) {
                if ([string]$h['command'] -ne '{{AGY_HOOK_EXE}}') {
                    Add-Problem "config/antigravity/hooks.json: PostToolUse hook command must be '{{AGY_HOOK_EXE}}'."
                }
            }
        }
    }
}

$claudePtr = Join-Path $resolvedRoot 'CLAUDE.md'
if (Test-Path -LiteralPath $claudePtr -PathType Leaf) {
    $ptrText = (Get-Content -LiteralPath $claudePtr -Raw).Trim()
    if ($ptrText -match '^@(.+)$') {
        $target = Join-Path $resolvedRoot $Matches[1].Trim()
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
            Add-Problem "CLAUDE.md: target '$($Matches[1].Trim())' does not exist."
        }
    }
}

foreach ($docRel in @('AGENTS.md', 'README.md', 'README.ko.md')) {
    $docPath = Join-Path $resolvedRoot $docRel
    if (-not (Test-Path -LiteralPath $docPath -PathType Leaf)) { continue }
    $docText = Get-Content -LiteralPath $docPath -Raw
    foreach ($m in [regex]::Matches($docText, '\]\(([^)\s]+)\)')) {
        $rawTarget = $m.Groups[1].Value
        if ($rawTarget -match '^(https?://|mailto:|#)') { continue }
        $cleanTarget = ($rawTarget -split '#', 2)[0]
        if (-not $cleanTarget) { continue }
        $resolvedTarget = Join-Path (Split-Path -Parent $docPath) $cleanTarget
        if (-not (Test-Path -LiteralPath $resolvedTarget)) {
            Add-Problem "${docRel}: broken relative link '$rawTarget'. Fix or remove the link."
        }
    }
}

foreach ($refDoc in @('AGENTS.md', '.github/workflows/quality.yml')) {
    $refPath = Join-Path $resolvedRoot $refDoc
    if (-not (Test-Path -LiteralPath $refPath -PathType Leaf)) { continue }
    $refText = Get-Content -LiteralPath $refPath -Raw
    foreach ($m in [regex]::Matches($refText, '\./(scripts/[A-Za-z0-9._/-]+\.(?:ps1|sh|py))')) {
        $scriptRel = $m.Groups[1].Value
        if (-not (Test-Path -LiteralPath (Join-Path $resolvedRoot $scriptRel) -PathType Leaf)) {
            Add-Problem "${refDoc}: references missing script './$scriptRel'."
        }
    }
}

if ($problems.Count -gt 0) {
    $problems | ForEach-Object { Write-Host "[FAIL] $_" }
    exit 1
}

Write-Host "[OK] Repository invariants passed ($($seenRepos.Count) managed files, docs links, shims, and hooks verified)"
exit 0
