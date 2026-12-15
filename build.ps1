# Builds BetterCarts in Release and packs it for Thunderstore into dist\BetterCarts-<version>.zip.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$manifest = Get-Content 'thunderstore\manifest.json' -Raw | ConvertFrom-Json
$version = $manifest.version_number
$csprojVersion = ([xml](Get-Content 'BetterCarts.csproj')).Project.PropertyGroup.Version | Where-Object { $_ } | Select-Object -First 1
$pluginVersion = [regex]::Match((Get-Content 'src\Plugin.cs' -Raw), 'PluginVersion = "([^"]+)"').Groups[1].Value
if ($csprojVersion -ne $version -or $pluginVersion -ne $version) {
    throw "Version mismatch: manifest $version, csproj $csprojVersion, Plugin.cs $pluginVersion"
}

$icon = 'thunderstore\icon.png'
if (-not (Test-Path $icon)) { throw "Missing $icon (PNG, 256x256)" }
Add-Type -AssemblyName System.Drawing
$img = [System.Drawing.Image]::FromFile((Resolve-Path $icon))
try {
    if ($img.Width -ne 256 -or $img.Height -ne 256) { throw "$icon must be 256x256, it is $($img.Width)x$($img.Height)" }
} finally { $img.Dispose() }

dotnet test tests -nologo
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
dotnet build BetterCarts.csproj -c Release -nologo
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }

$stage = 'obj\package'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory $stage | Out-Null
Copy-Item 'bin\Release\BetterCarts.dll', 'thunderstore\manifest.json', 'thunderstore\README.md', 'thunderstore\CHANGELOG.md', $icon $stage

New-Item -ItemType Directory 'dist' -Force | Out-Null
$zip = "dist\BetterCarts-$version.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$stage\*" -DestinationPath $zip
Write-Host "Package: $(Resolve-Path $zip)"
