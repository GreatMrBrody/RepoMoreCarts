# Exports the meshes of both carts into assets/*.bcmesh (then run `dotnet build`).
#   trim\tall_body.blend -> TallCartBody.bcmesh
#   trim\long_body.blend -> LongCartBody.bcmesh (body), longCart.blend + LongCartCables.bcmesh (the cables on the sides are stretched too)
#   trim\big_body.blend -> BigBoiiCartBody.bcmesh, bigBoiiCart.blend -> BigBoiiCartCables.bcmesh, its material -> BigBoiiCartShiny.material
# Save the .blend files in Blender first: the script reads the files on disk.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
# Blender: env BLENDER, else the default install path below
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Data\Blender\blender.exe' }
$scene = "$here\cart_medium_scene.json"
$exports = @(
    @('trim\tall_body.blend', 'Item Cart Medium/Cart Mesh', 'TallCartBody.bcmesh'),
    @('trim\long_body.blend', 'Item Cart Medium/Cart Mesh', 'LongCartBody.bcmesh'),
    @('longCart.blend', 'Item Cart Medium/Cart Mesh/GameObject (1)', 'LongCartCables.bcmesh'),
    @('trim\big_body.blend', 'Item Cart Medium/Cart Mesh', 'BigBoiiCartBody.bcmesh'),
    @('bigBoiiCart.blend', 'Item Cart Medium/Cart Mesh/GameObject (1)', 'BigBoiiCartCables.bcmesh'),
    # extra parts of LONG, TALL and BIG BOII (made by trim\build_trim.py from trim\*_body.blend)
    @('trim\long_trim.blend', 'Cart_Trim', 'LongCartTrim.bcmesh'),
    @('trim\tall_trim.blend', 'Cart_Trim', 'TallCartTrim.bcmesh'),
    @('trim\big_trim.blend', 'Cart_Trim_1', 'BigBoiiDollar1.bcmesh'),
    @('trim\big_trim.blend', 'Cart_Trim_2', 'BigBoiiDollar2.bcmesh'),
    @('trim\big_trim.blend', 'Cart_Trim_3', 'BigBoiiDollar3.bcmesh')
)
foreach ($e in $exports) {
    & $blender --background "$here\$($e[0])" --python "$here\export_cart_mesh.py" -- `
        $e[1] $scene $(if ($e[1] -like 'Cart_Trim*') { '/Item Cart Medium/Cart Mesh' } else { "/$($e[1])" }) "$here\..\assets\$($e[2])" 2>&1 | Select-String 'exported|Error|Traceback|found'
}
# MOBILE GRAVE: own model with its textures
& "$here\mobileGrave\export.ps1" -Blender $blender
# SHINY BIG BOII: surface (Metallic, Roughness) of the material in bigBoiiCart.blend
& $blender --background "$here\bigBoiiCart.blend" --python "$here\export_material.py" -- `
    'Item Cart Medium/Cart Mesh' "$here\..\assets\BigBoiiCartShiny.material" 2>&1 | Select-String 'exported|Error|Traceback'
