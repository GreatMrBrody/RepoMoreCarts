"""Do not change. blender --background body_r6.blend --python apply_textures.py -- <texture dir> <out.blend>
Mimics Unity Standard: albedo, normal (OpenGL), mask R=metallic A=smoothness, emission."""
import bpy, os, sys
d,out=(os.path.abspath(a) for a in sys.argv[sys.argv.index("--")+1:][:2])
m=bpy.data.objects["MobileGrave_Body"].data.materials[0]; m.use_nodes=True
nt=m.node_tree; bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
def tex(name,color):
    im=bpy.data.images.load(os.path.join(d,name)); im.alpha_mode="CHANNEL_PACKED"
    im.colorspace_settings.name="sRGB" if color else "Non-Color"; im.pack()
    n=nt.nodes.new("ShaderNodeTexImage"); n.image=im; return n
a=tex("goth_body_albedo.png",True); nt.links.new(a.outputs["Color"],bs.inputs["Base Color"])
n=tex("goth_body_normal.png",False); nm=nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map="UVMap"
nt.links.new(n.outputs["Color"],nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
k=tex("goth_body_mask.png",False); sp=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(k.outputs["Color"],sp.inputs["Color"])
nt.links.new(sp.outputs["Red"],bs.inputs["Metallic"])
inv=nt.nodes.new("ShaderNodeMath"); inv.operation="SUBTRACT"; inv.inputs[0].default_value=1
nt.links.new(k.outputs["Alpha"],inv.inputs[1]); nt.links.new(inv.outputs[0],bs.inputs["Roughness"])
e=tex("goth_body_emission.png",True); nt.links.new(e.outputs["Color"],bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value=1
bpy.ops.wm.save_as_mainfile(filepath=out); print("textured",out)
