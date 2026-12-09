#Requires -Version 5.1
param(
    [Parameter(Mandatory)]
    [string]$App
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = $PSScriptRoot
Push-Location -LiteralPath $ProjectRoot
try {
    $config = Get-Content -LiteralPath (Join-Path $ProjectRoot 'apps.json') -Raw -Encoding UTF8 |
        ConvertFrom-Json
    if ($config -isnot [pscustomobject]) {
        throw 'apps.json must contain application entries.'
    }
    $entry = $config.PSObject.Properties[$App]
    if ($null -eq $entry) {
        $names = $config.PSObject.Properties.Name -join ', '
        throw "Unknown application '$App'. Available applications: $names."
    }
    if ($entry.Value.build -isnot [string] -or [string]::IsNullOrWhiteSpace($entry.Value.build)) {
        throw "Invalid build command for $($entry.Name) in apps.json."
    }

    $Python = Join-Path $ProjectRoot '.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
        $Python = 'python'
    }

    Write-Host "Building $($entry.Name)..."
    $global:LASTEXITCODE = 0
    & ([scriptblock]::Create($entry.Value.build))
    $buildExitCode = $global:LASTEXITCODE
    if ($buildExitCode -ne 0) {
        Write-Warning "$($entry.Name) failed. Command exited with code $buildExitCode."
    }
}
catch {
    Write-Warning "$App failed. $($_.Exception.Message)"
    $buildExitCode = 1
}
finally {
    Pop-Location
}

exit $buildExitCode
