"""Prepares MobileGrave.blend for export: moves the stained glass (faces lit in the emissive map) out of the body into the
object "Mobile Grave Glass" and writes the textures the mod embeds. The .blend itself is not changed.
usage: blender --background MobileGrave.blend --python split_and_pack.py -- <temp .blend> <assets dir>"""
import bpy, bmesh, os, shutil, sys
import numpy as np
tmp, assets = sys.argv[sys.argv.index("--") + 1:]
here = os.path.dirname(bpy.data.filepath)


def pixels(name):
    img = bpy.data.images.load(os.path.join(here, name + ".png")); img.colorspace_settings.name = "Non-Color"
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


em = pixels("MobileGrave_Emissive")[..., :3].max(-1); h, w = em.shape
body = bpy.data.objects["Mobile Grave Body"]
glass = body.copy(); glass.data = body.data.copy(); glass.name = "Mobile Grave Glass"; bpy.context.scene.collection.objects.link(glass)
for ob, keep in ((body, False), (glass, True)):
    bm = bmesh.new(); bm.from_mesh(ob.data); uv = bm.loops.layers.uv.active; drop = []
    for f in bm.faces:
        c = sum((l[uv].uv for l in f.loops), start=f.loops[0][uv].uv * 0) / len(f.loops); s = []
        for l in f.loops:
            for t in (.15, .4, .65):
                p = c.lerp(l[uv].uv, t); s.append(em[min(h - 1, int(p.y * h)), min(w - 1, int(p.x * w))])
        if (float(np.mean(s)) > .05) != keep: drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context="FACES"); bm.to_mesh(ob.data); print(ob.name, "faces", len(ob.data.polygons)); bm.free()
# Unity's _MetallicGlossMap: R metallic, A smoothness
ms = pixels("MobileGrave_MetalSmooth"); out = np.zeros_like(ms); out[..., :3] = ms[..., :1]; out[..., 3] = ms[..., 1]
img = bpy.data.images.new("MobileGraveMetallicGloss", w, h, alpha=True); img.colorspace_settings.name = "Non-Color"; img.alpha_mode = "CHANNEL_PACKED"
img.pixels.foreach_set(out.ravel()); img.filepath_raw = os.path.join(assets, "MobileGraveMetallicGloss.png"); img.file_format = "PNG"; img.save()
for a, b in (("BaseColor", "Albedo"), ("Normal", "Normal"), ("Emissive", "Emission")):
    shutil.copyfile(os.path.join(here, f"MobileGrave_{a}.png"), os.path.join(assets, f"MobileGrave{b}.png"))
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
