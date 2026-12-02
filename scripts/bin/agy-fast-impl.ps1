[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

function Resolve-AgyExe {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe'),
        (Join-Path $env:LOCALAPPDATA 'agy\bin\agy.cmd')
    )
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) {
            return $c
        }
    }
    $cmd = Get-Command agy -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd -and $cmd.Source) {
        return $cmd.Source
    }
    throw 'agy executable not found.'
}

$agy = Resolve-AgyExe
$rawArgs = @($args)

$quietLogs = $false
$filteredArgs = New-Object System.Collections.Generic.List[string]
foreach ($a in $rawArgs) {
    if ([string]$a -eq '--quiet-logs') {
        $quietLogs = $true
    } else {
        $filteredArgs.Add([string]$a)
    }
}

$hasPrint = $false
$hasMode = $false
$hasEffort = $false
$hasTimeout = $false
$hasFormat = $false
$hasDisableSlash = $false
$hasLogFile = $false
$isMetaOnly = $false

$expectValue = $false
$seenPositional = $false

foreach ($a in $filteredArgs) {
    if ($expectValue) {
        $expectValue = $false
        continue
    }
    switch -Regex ($a) {
        '^(-p|--print|--prompt)(=.*)?$' { $hasPrint = $true; break }
        '^--mode$' { $hasMode = $true; $expectValue = $true; break }
        '^--mode=.*$' { $hasMode = $true; break }
        '^--effort$' { $hasEffort = $true; $expectValue = $true; break }
        '^--effort=.*$' { $hasEffort = $true; break }
        '^--print-timeout$' { $hasTimeout = $true; $expectValue = $true; break }
        '^--print-timeout=.*$' { $hasTimeout = $true; break }
        '^--output-format$' { $hasFormat = $true; $expectValue = $true; break }
        '^--output-format=.*$' { $hasFormat = $true; break }
        '^--disable-slash-commands$' { $hasDisableSlash = $true; break }
        '^--log-file$' { $hasLogFile = $true; $expectValue = $true; break }
        '^--log-file=.*$' { $hasLogFile = $true; break }
        '^(--model|--add-dir|--agent|--conversation|-r|--resume|--input-format|--json-schema|--project|--prompt-interactive|-i|--settings)$' { $expectValue = $true; break }
        '^(-h|--help|-v|--version)$' { $isMetaOnly = $true; break }
        '^(mcp|models|conversations|status)$' {
            if (-not $hasPrint -and -not $seenPositional) {
                $isMetaOnly = $true
            }
            $seenPositional = $true
            break
        }
        '^[^-]' { $seenPositional = $true; break }
    }
}

$finalArgs = New-Object System.Collections.Generic.List[string]
if ($hasPrint -and -not $isMetaOnly) {
    if (-not $hasDisableSlash) { $finalArgs.Add('--disable-slash-commands') }
    if (-not $hasMode) { $finalArgs.Add('--mode'); $finalArgs.Add('accept-edits') }
    if (-not $hasEffort) { $finalArgs.Add('--effort'); $finalArgs.Add('low') }
    if (-not $hasTimeout) { $finalArgs.Add('--print-timeout'); $finalArgs.Add('60s') }
    if (-not $hasFormat) { $finalArgs.Add('--output-format'); $finalArgs.Add('stream-json') }
}
if ($quietLogs -and -not $hasLogFile) {
    $finalArgs.Add('--log-file')
    $finalArgs.Add('NUL')
}
foreach ($a in $filteredArgs) {
    $finalArgs.Add($a)
}

& $agy @finalArgs
exit $LASTEXITCODE
