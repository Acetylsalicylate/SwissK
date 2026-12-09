#Requires -Version 5.1
param([switch]$NonInteractive)

$ErrorActionPreference = 'Stop'
$ProjectRoot = $PSScriptRoot
$config = Get-Content -LiteralPath (Join-Path $ProjectRoot 'apps.json') -Raw -Encoding UTF8 |
    ConvertFrom-Json
$apps = @($config.PSObject.Properties)
if ($config -isnot [pscustomobject] -or $apps.Count -eq 0) {
    throw 'apps.json must contain application entries.'
}
$buildScript = Join-Path $ProjectRoot 'build.ps1'
$failed = @()
for ($index = 0; $index -lt $apps.Count; $index++) {
    $name = $apps[$index].Name
    & $buildScript -App $name
    if ($LASTEXITCODE -ne 0) {
        $failed += $name
        if (-not $NonInteractive -and $index -lt $apps.Count - 1) {
            Write-Host 'Continue building the remaining applications? [y/n] ' -NoNewline
            $answer = Read-Host
            if ("$answer".Trim() -ne 'y') {
                break
            }
        }
    }
}

if ($failed.Count) {
    Write-Warning "Failed applications - $($failed -join ', ')"
    exit 1
}
