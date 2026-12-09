#Requires -Version 5.1
$ErrorActionPreference = 'Stop'
$ProjectRoot = $PSScriptRoot
$config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'build.json') -Raw -Encoding UTF8 |
    ConvertFrom-Json
if ($config -isnot [pscustomobject] -or @($config.PSObject.Properties).Count -eq 0) {
    throw 'build.json must map application names to build commands.'
}
foreach ($app in $config.PSObject.Properties) {
    if ($app.Value -isnot [string] -or [string]::IsNullOrWhiteSpace($app.Value)) {
        throw "Invalid build command for $($app.Name) in build.json."
    }
}

$Python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    $Python = 'python'
}

$failed = @()
foreach ($app in $config.PSObject.Properties) {
    Push-Location -LiteralPath $PSScriptRoot
    try {
        Write-Host "Building $($app.Name)..."
        $global:LASTEXITCODE = 0
        & ([scriptblock]::Create($app.Value))
        if ($global:LASTEXITCODE -ne 0) {
            throw "Command exited with code $global:LASTEXITCODE."
        }
    }
    catch {
        Write-Warning "$($app.Name) failed. $($_.Exception.Message)"
        $failed += $app.Name
    }
    finally {
        Pop-Location
    }
}

if ($failed.Count) {
    Write-Warning "Failed applications - $($failed -join ', ')"
    exit 1
}
