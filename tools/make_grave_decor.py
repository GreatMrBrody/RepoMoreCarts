"""Add the MOBILE GRAVE Halloween decorations to an already open Blender scene.

Run with: blender --background CartSmall.blend --python make_grave_decor.py -- <texture folder> <output blend>
Blender 5.3, background-safe API only; the cart itself is left untouched.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

COLLECTION_NAME = "Grave Decor"
Z0 = 0.403
ATLAS_SIZE = 512


def px_rect_to_uv(rect, size=ATLAS_SIZE, inset=3):
    """Convert a top-left-origin pixel rectangle to inset Blender UV bounds."""
    x0, y0, x1, y1 = rect
    x0 += inset; y0 += inset; x1 -= inset; y1 -= inset
    return (x0/size, 1-y1/size, x1/size, 1-y0/size)


def args():
    tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(tail) != 2:
        raise RuntimeError("Expected <texture folder> <output .blend> after --")
    return os.path.abspath(tail[0]), os.path.abspath(tail[1])


def material(name, image_path, alpha=False, emission=False):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (0.25, 0.24, 0.23, 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    img = bpy.data.images.load(image_path, check_existing=True)
    img.pack()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "DITHERED"
    if emission:
        links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.0
    return mat


def mesh_obj(name, verts, faces, coll, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), uv_for_face=None, projection=False):
    me = bpy.data.meshes.new(name + "Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        rect = uv_for_face(poly.index) if uv_for_face else uv_rect
        u0, v0, u1, v1 = rect
        # Per-face projection follows the dominant normal, avoiding zero-area UVs.
        coords = [me.vertices[me.loops[li].vertex_index].co for li in poly.loop_indices]
        normal = poly.normal
        axis = max(range(3), key=lambda i: abs(normal[i])) if projection else 1
        dims = [i for i in range(3) if i != axis]
        # broad front/back maps x/z; edges map their longer visible dimensions.
        if axis == 1: dims = [0, 2]
        lo = [min(v[i] for v in coords) for i in dims]
        hi = [max(v[i] for v in coords) for i in dims]
        span = [max(hi[i]-lo[i], 1e-7) for i in range(2)]
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u=(co[dims[0]]-lo[0])/span[0]
            v=(co[dims[1]]-lo[1])/span[1]
            if projection and axis == 1 and normal.y > 0: u=1.0-u
            uv.data[li].uv = (u0 + u*(u1-u0), v0 + v*(v1-v0))
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def box_mesh(name, center, dims, coll, mat, bevel=0.003):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(center) + Vector((v.co.x*dims[0], v.co.y*dims[1], v.co.z*dims[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES')
    verts = [tuple(v.co) for v in bm.verts]
    index = {v: i for i, v in enumerate(bm.verts)}
    faces = [[index[v] for v in f.verts] for f in bm.faces]
    bm.free()
    return mesh_obj(name, verts, faces, coll, mat, uv_rect=px_rect_to_uv((0,0,384,512)))


def headstone(coll, mat):
    # Shallow, factory-integrated relief contained by the cart's front wall.
    # The shoulders and arch match the silhouette baked into the front atlas.
    xmid, xleft, xright = -.0205, -.350, .309
    shoulder, zbase, radius = .270, -.115, .140
    yfront, yback = -.402, -.390
    outline=[(xleft,zbase),(xright,zbase),(xright,shoulder),(xmid+radius,shoulder)]
    for i in range(1,17):
        a=math.pi*i/16
        outline.append((xmid+radius*math.cos(a),shoulder+radius*math.sin(a)))
    outline.append((xleft,shoulder))
    n=len(outline); verts=[]
    verts += [(x,yfront,z) for x,z in outline]
    verts += [(x,yback,z) for x,z in outline]
    faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    for i in range(n): faces.append((i,(i+1)%n,(i+1)%n+n,i+n))
    me=bpy.data.meshes.new("GraveDecor_HeadstoneMesh")
    me.from_pydata(verts,[],faces); me.update()
    obj=bpy.data.objects.new("GraveDecor_Headstone",me); coll.objects.link(obj); me.materials.append(mat)
    uv=me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        # Front uses the large engraved tile; back and perimeter use plain stone.
        rect=px_rect_to_uv((0,0,384,512)) if p.index == 0 else px_rect_to_uv((384,64,512,256))
        u0,v0,u1,v1=rect
        coords=[me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices]
        ax=max(range(3),key=lambda q:abs(p.normal[q]))
        dims=[0,2] if ax==1 else ([1,2] if ax==0 else [0,1])
        lo=[min(c[q] for c in coords) for q in dims]; hi=[max(c[q] for c in coords) for q in dims]
        sp=[max(hi[j]-lo[j],1e-7) for j in range(2)]
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co
            u=(c[dims[0]]-lo[0])/sp[0]; v=(c[dims[1]]-lo[1])/sp[1]
            uv.data[li].uv=(u0+u*(u1-u0),v0+v*(v1-v0))
    bevel = obj.modifiers.new("GraveDecor_StoneBevel", "BEVEL")
    bevel.width = 0.003
    bevel.segments = 1
    bevel.limit_method = 'ANGLE'
    return obj


def lathe(name, x, y, zbase, radius, height, coll, mat, sides=10, drip=False):
    # Low-poly cylinder with a slightly irregular drip silhouette near its top.
    verts, faces = [], []
    levels = [(0.0, 1.0), (0.10, 1.0), (0.72, 1.0), (0.84, 1.02), (1.0, 0.94)]
    if drip:
        levels = [(0.0, 1.0), (.08, 1.0), (.72, 1.0), (.83, 1.0), (.93, .95), (1.0, .90)]
    for j, (t, scale) in enumerate(levels):
        for i in range(sides):
            a = 2*math.pi*i/sides
            drop = 0.0
            if drip and j == 3:
                drop = 0.014 if i % 3 == 0 else 0.0
            verts.append((x + radius*scale*math.cos(a), y + radius*scale*math.sin(a), zbase + height*t-drop))
    for j in range(len(levels)-1):
        for i in range(sides):
            a=j*sides+i; b=j*sides+(i+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.append(tuple(range((len(levels)-1)*sides, len(levels)*sides)))
    faces.append(tuple(reversed(range(sides))))
    return mesh_obj(name, verts, faces, coll, mat, uv_rect=px_rect_to_uv((384,256,512,512)), projection=True)


def flame(name, x, y, z, coll, mat):
    # Closed, pointed low-poly flame: 0.03 high and about 0.014 wide.
    n=8; verts=[]
    for zoff, r, xo in ((0,.006,0),(.011,.007,.001),(.024,.004,.002)):
        for i in range(n):
            a=2*math.pi*i/n
            verts.append((x+xo+r*math.cos(a),y+r*math.sin(a),z+zoff))
    tip=len(verts); verts.append((x+.003,y,z+.030))
    faces=[]
    for j in range(2):
        for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    for i in range(n): faces.append((2*n+i,2*n+(i+1)%n,tip))
    faces.append(tuple(reversed(range(n))))
    return mesh_obj(name,verts,faces,coll,mat)


def combine_objects(name, parts, coll, mat, uv_rect=(0.0,0.0,1.0,1.0), part_uv_rects=None):
    verts=[]; faces=[]; face_rects=[]
    for part_index, ob in enumerate(parts):
        off=len(verts)
        verts.extend(tuple(v.co) for v in ob.data.vertices)
        faces.extend(tuple(off+i for i in p.vertices) for p in ob.data.polygons)
        face_rects.extend([part_uv_rects[part_index] if part_uv_rects else uv_rect] * len(ob.data.polygons))
    for ob in parts:
        bpy.data.objects.remove(ob, do_unlink=True)
    return mesh_obj(name,verts,faces,coll,mat,uv_for_face=lambda i: face_rects[i])


def triangles(obj):
    return sum(max(0, len(p.vertices)-2) for p in obj.data.polygons)


def main():
    texdir, output = args()
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    atlas = material("GraveDecor_Atlas", os.path.join(texdir,"grave_decor_atlas.png"))
    webmat = material("GraveDecor_Cobweb", os.path.join(texdir,"grave_cobweb.png"), alpha=True)
    wax = atlas
    flame_mat = bpy.data.materials.new("GraveDecor_Flame")
    flame_mat.diffuse_color=(1.0,.22,.025,1); flame_mat.use_nodes=True
    bsdf=flame_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(1,.35,.04,1)
    bsdf.inputs["Emission Color"].default_value=(1,.28,.025,1)
    bsdf.inputs["Emission Strength"].default_value=1.5

    coll=bpy.data.collections.new(COLLECTION_NAME)
    bpy.context.scene.collection.children.link(coll)
    stone=headstone(coll,atlas)
    candles=[]
    wicks=[]
    candle_specs=((.326,-.354,.075),(.346,-.367,.110),(.305,-.371,.045))
    for x,y,h in candle_specs:
        candles.append(lathe("GraveDecor_Candles",x,y,Z0,.016,h,coll,wax,10,True))
        # A visible charcoal wick, mapped only to the dark atlas tile.
        wicks.append(lathe("GraveDecor_Candles",x,y,Z0+h-.006,.0025,.010,coll,wax,6,False))
    candle_parts=candles+wicks
    candle_uvs=[px_rect_to_uv((384,256,512,512))]*len(candles)+[px_rect_to_uv((384,0,448,64))]*len(wicks)
    candles=[combine_objects("GraveDecor_Candles",candle_parts,coll,wax,part_uv_rects=candle_uvs)]
    flames=[flame("FlameA",.326,-.354,Z0+.075,coll,flame_mat),
            flame("FlameB",.346,-.367,Z0+.110,coll,flame_mat),
            flame("FlameC",.305,-.371,Z0+.045,coll,flame_mat)]
    flames=[combine_objects("GraveDecor_Flames",flames,coll,flame_mat)]
    # Separate dark wicks in the candles object (same atlas/material, near-black atlas fallback).
    # The tiny charcoal pins are geometry and share the candle material.
    # Two-sided web tucked between the panel edge and left cart frame,
    # entirely beneath the rim and outside the engraved field.
    webverts=[(-.349,-.397,.255),(-.349,-.397,.135),(-.367,-.391,.135),(-.367,-.391,.255),
              (-.349,-.396,.255),(-.349,-.396,.135),(-.367,-.390,.135),(-.367,-.390,.255)]
    webfaces=[(0,1,2,3),(7,6,5,4)]
    web=mesh_obj("GraveDecor_Cobweb",webverts,webfaces,coll,webmat)
    # Transparent texture UV uses whole square; avoid smoothing and preserve cutout appearance.
    anchor=bpy.data.objects.new("GraveDecor_LightAnchor",None); coll.objects.link(anchor)
    anchor.location=(.326,-.36,.56)
    objects=[stone]+candles+flames+[web,anchor]
    for ob in objects:
        ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
    # The anchor's location is intentional and is not an applied mesh transform.
    anchor.location=(.326,-.36,.56)
    for ob in objects:
        if ob.type=='MESH':
            corners=[ob.matrix_world @ Vector(c) for c in ob.bound_box]
            mins=[min(v[i] for v in corners) for i in range(3)]
            maxs=[max(v[i] for v in corners) for i in range(3)]
            print("{}: {} triangles; bounds {}".format(ob.name,triangles(ob),tuple((round(mins[i],4),round(maxs[i],4)) for i in range(3))))
    bpy.ops.wm.save_as_mainfile(filepath=output)


if __name__ == "__main__":
    main()
