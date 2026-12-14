#requires -Version 7.0
[CmdletBinding()]
param(
    [string]$RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$manifestPath = Join-Path $RepoRoot 'manifest.json'
$skillsRoot = Join-Path $RepoRoot 'skills'
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf) -or -not (Test-Path -LiteralPath $skillsRoot -PathType Container)) {
    Write-Host "[FAIL] manifest.json or skills/ not found under $RepoRoot"
    exit 1
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$activeSkills = if ($manifest.PSObject.Properties['skills']) { @($manifest.skills) } else { @() }
$removedSkills = if ($manifest.PSObject.Properties['removedSkills']) { @($manifest.removedSkills) } else { @() }
$problems = New-Object System.Collections.Generic.List[string]

$skillDirs = @(Get-ChildItem -LiteralPath $skillsRoot -Directory | Sort-Object Name)
foreach ($dir in $skillDirs) {
    $skillFile = Join-Path $dir.FullName 'SKILL.md'
    if (-not (Test-Path -LiteralPath $skillFile -PathType Leaf)) {
        $problems.Add("$($dir.Name): missing SKILL.md")
        continue
    }

    $text = Get-Content -LiteralPath $skillFile -Raw
    if ($text -notmatch '(?s)\A---\r?\n(.*?)\r?\n---\r?\n') {
        $problems.Add("$($dir.Name): no YAML frontmatter")
        continue
    }
    $frontmatter = $Matches[1]

    if ($frontmatter -match '(?m)^name:\s*"?([^"\r\n]*)"?\s*$') {
        $name = $Matches[1].Trim()
        if ($name -ne $dir.Name) { $problems.Add("$($dir.Name): name '$name' does not match directory") }
        if ($name -notmatch '^[a-z0-9-]{1,64}$') { $problems.Add("$($dir.Name): name must be 1-64 lowercase letters, digits, or hyphens") }
        if ($name -match 'anthropic|claude') { $problems.Add("$($dir.Name): name contains a reserved word") }
    } else {
        $problems.Add("$($dir.Name): missing name")
    }

    if ($frontmatter -match '(?m)^description:\s*"?(.*?)"?\s*$') {
        $description = $Matches[1].Trim()
        if ($description.Length -eq 0) { $problems.Add("$($dir.Name): empty description") }
        if ($description.Length -gt 1024) { $problems.Add("$($dir.Name): description longer than 1024 characters") }
        if ($description -match '<[^>]+>') { $problems.Add("$($dir.Name): description contains XML tags") }
    } else {
        $problems.Add("$($dir.Name): missing description")
    }

    $lineCount = ($text -split "`n").Count
    if ($lineCount -gt 500) { $problems.Add("$($dir.Name): SKILL.md has $lineCount lines (limit 500)") }

    $markdownFiles = @(Get-Item -LiteralPath $skillFile) + @(Get-ChildItem -LiteralPath $dir.FullName -Recurse -File -Filter '*.md' | Where-Object { $_.FullName -ne $skillFile })
    foreach ($file in $markdownFiles) {
        $content = Get-Content -LiteralPath $file.FullName -Raw
        foreach ($match in [regex]::Matches($content, '\]\(([^)]+\.md)\)')) {
            $target = Join-Path $file.DirectoryName $match.Groups[1].Value
            if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
                $problems.Add("$($dir.Name): broken link '$($match.Groups[1].Value)' in $($file.Name)")
            }
        }
    }

    if (-not (Test-Path -LiteralPath (Join-Path $dir.FullName 'agents/openai.yaml') -PathType Leaf)) {
        $problems.Add("$($dir.Name): missing agents/openai.yaml")
    }

    if ($activeSkills -cnotcontains $dir.Name -and $removedSkills -cnotcontains $dir.Name) {
        $problems.Add("$($dir.Name): not listed in manifest.json")
    }
}

foreach ($listed in $activeSkills) {
    if (-not (Test-Path -LiteralPath (Join-Path $skillsRoot $listed) -PathType Container)) {
        $problems.Add("manifest lists '$listed' but skills/$listed does not exist")
    }
}

foreach ($listed in $removedSkills) {
    if ($listed -notmatch '^[a-z0-9-]{1,64}$') { $problems.Add("Invalid removed skill name: $listed") }
    if ($activeSkills -ccontains $listed) { $problems.Add("Skill is both installed and removed: $listed") }
}

$routingFile = Join-Path $RepoRoot 'evals/routing-cases.json'
if (Test-Path -LiteralPath $routingFile -PathType Leaf) {
    $routingText = Get-Content -LiteralPath $routingFile -Raw
    $expectedSkills = @(
        [regex]::Matches($routingText, '"expect":[ \t]*"([^"]*)"') | ForEach-Object { $_.Groups[1].Value }
    ) | Sort-Object -Unique
    $routedSkills = @(
        $expectedSkills
        [regex]::Matches($routingText, '"exclude":[ \t]*\[([^\]\r\n]*)\]') | ForEach-Object {
            [regex]::Matches($_.Groups[1].Value, '"([^"]*)"') | ForEach-Object { $_.Groups[1].Value }
        }
    ) | Sort-Object -Unique
    foreach ($routed in $routedSkills) {
        if ($activeSkills -cnotcontains $routed) { $problems.Add("evals/routing-cases.json: unknown skill '$routed'") }
    }
    foreach ($listed in $activeSkills) {
        if ($expectedSkills -cnotcontains $listed) { $problems.Add("evals/routing-cases.json: active skill '$listed' has no positive expect case") }
    }
} else {
    $problems.Add('evals/routing-cases.json not found')
}

$instructionFile = Join-Path $RepoRoot 'evals/instruction-cases.json'
if (Test-Path -LiteralPath $instructionFile -PathType Leaf) {
    $instructionText = Get-Content -LiteralPath $instructionFile -Raw
    foreach ($listed in $removedSkills) {
        if ($listed -match '^[a-z0-9-]{1,64}$' -and $instructionText -cmatch "(?<![a-z0-9-])$([regex]::Escape($listed))(?![a-z0-9-])") {
            $problems.Add("evals/instruction-cases.json: references removed skill '$listed'")
        }
    }
}

if ($problems.Count -gt 0) {
    $problems | ForEach-Object { Write-Host "[FAIL] $_" }
    exit 1
}

Write-Host "[OK] $($skillDirs.Count) skills passed"
exit 0
