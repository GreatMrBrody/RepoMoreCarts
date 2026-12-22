# MobileGrave.blend -> ../../assets/MobileGrave*.bcmesh + textures. Then: dotnet build -c Release
param([string]$Blender = 'C:\Data\Blender\blender.exe')
$here = $PSScriptRoot
$assets = (Resolve-Path "$here\..\..\assets").Path
$tmp = Join-Path $env:TEMP 'MobileGrave-export.blend'
& $Blender --background "$here\MobileGrave.blend" --python-exit-code 1 --python "$here\split_and_pack.py" -- $tmp $assets
if ($LASTEXITCODE -ne 0) { throw 'split_and_pack failed' }
foreach ($p in @(
    @('Mobile Grave Body',  '/Item Cart Small/Cart Mesh', 'MobileGraveBody'),
    @('Mobile Grave Glass', '/Item Cart Small/Cart Mesh', 'MobileGraveGlass'),
    @('Mobile Grave Lid L', '/root', 'MobileGraveLidL'),
    @('Mobile Grave Lid R', '/root', 'MobileGraveLidR'))) {
    & $Blender --background $tmp --python-exit-code 1 --python "$here\..\export_cart_mesh.py" -- $p[0] "$here\scene.json" $p[1] "$assets\$($p[2]).bcmesh"
    if ($LASTEXITCODE -ne 0) { throw "export of $($p[0]) failed" }
}
Remove-Item $tmp
