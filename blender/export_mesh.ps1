# Exports the meshes of both carts into assets/*.bcmesh (then run `dotnet build`).
#   TallCart.blend -> TallCartBody.bcmesh
#   longCart.blend -> LongCartBody.bcmesh (body) + LongCartCables.bcmesh (the cables on the sides are stretched too)
#   bigBoiiCart.blend -> BigBoiiCartBody.bcmesh + BigBoiiCartCables.bcmesh, its material -> BigBoiiCartShiny.material
# Save the .blend files in Blender first: the script reads the files on disk.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
# Blender: env BLENDER, else the default install path below
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Data\Blender\blender.exe' }
$scene = "$here\cart_medium_scene.json"
$exports = @(
    @('TallCart.blend', 'Item Cart Medium/Cart Mesh', 'TallCartBody.bcmesh'),
    @('longCart.blend', 'Item Cart Medium/Cart Mesh', 'LongCartBody.bcmesh'),
    @('longCart.blend', 'Item Cart Medium/Cart Mesh/GameObject (1)', 'LongCartCables.bcmesh'),
    @('bigBoiiCart.blend', 'Item Cart Medium/Cart Mesh', 'BigBoiiCartBody.bcmesh'),
    @('bigBoiiCart.blend', 'Item Cart Medium/Cart Mesh/GameObject (1)', 'BigBoiiCartCables.bcmesh')
)
foreach ($e in $exports) {
    & $blender --background "$here\$($e[0])" --python "$here\export_cart_mesh.py" -- `
        $e[1] $scene "/$($e[1])" "$here\..\assets\$($e[2])" 2>&1 | Select-String 'exported|Error|Traceback|found'
}
# MOBILE GRAVE: the gothic body (tools/goth/build_goth.py) and the game's handle, both in mobileGrave.blend
$small = "$here\..\..\GameAssets\CartSmall\scene.json"
& $blender --background "$here\mobileGrave.blend" --python "$here\export_cart_mesh.py" -- `
    'MobileGrave_Body' $small '/Item Cart Small/Cart Mesh' "$here\..\assets\MobileGraveBody.bcmesh" 2>&1 | Select-String 'exported|Error|Traceback|found'
& $blender --background "$here\mobileGrave.blend" --python "$here\export_cart_mesh.py" -- `
    'Item Cart Small/Cart Mesh' $small '/Item Cart Small/Cart Mesh' "$here\..\assets\MobileGraveHandle.bcmesh" --pocket-handle 2>&1 | Select-String 'exported|Error|Traceback|found'
# SHINY BIG BOII: surface (Metallic, Roughness) of the material in bigBoiiCart.blend
& $blender --background "$here\bigBoiiCart.blend" --python "$here\export_material.py" -- `
    'Item Cart Medium/Cart Mesh' "$here\..\assets\BigBoiiCartShiny.material" 2>&1 | Select-String 'exported|Error|Traceback'
