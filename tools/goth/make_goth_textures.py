"""Build the four packed 1024px Gothic Mobile Grave textures from body_r6 UVs."""
import bpy
import math
import os
import sys
import numpy as np

SIZE = 1024
SEED = 260619
GUTTER = 6
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float32) / 255.0
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def smooth_noise(rng, gy, gx):
    """Bilinearly interpolated seeded value noise, no external image modules."""
    grid = rng.random((gy + 1, gx + 1), dtype=np.float32)
    yy = np.linspace(0, gy, SIZE, endpoint=False, dtype=np.float32)
    xx = np.linspace(0, gx, SIZE, endpoint=False, dtype=np.float32)
    yi = np.minimum(yy.astype(np.int32), gy - 1)
    xi = np.minimum(xx.astype(np.int32), gx - 1)
    fy, fx = yy - yi, xx - xi
    a = grid[yi[:, None], xi[None, :]]
    b = grid[yi[:, None], (xi + 1)[None, :]]
    c = grid[(yi + 1)[:, None], xi[None, :]]
    d = grid[(yi + 1)[:, None], (xi + 1)[None, :]]
    return ((a * (1-fx)[None, :] + b * fx[None, :]) * (1-fy)[:, None] +
            (c * (1-fx)[None, :] + d * fx[None, :]) * fy[:, None])


def raster_zones(obj):
    """Rasterize triangulated mesh UVs; closest surface to its outward plane wins."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    zone_attr = mesh.attributes.get("zone")
    if not zone_attr:
        raise RuntimeError("MobileGrave_Body has no 'zone' face attribute")
    wm = obj.matrix_world
    verts = np.array([wm @ v.co for v in mesh.vertices], dtype=np.float32)
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    zdata = [np.full((SIZE, SIZE), np.inf, np.float32) for _ in range(4)]
    posdata = [np.zeros((SIZE, SIZE, 3), np.float32) for _ in range(4)]
    normaldata = [np.zeros((SIZE, SIZE, 3), np.float32) for _ in range(4)]
    axisdata = [np.full((SIZE, SIZE), -1, np.int8) for _ in range(4)]

    for tri in mesh.loop_triangles:
        zi = zone_attr.data[tri.polygon_index].value
        if zi < 0 or zi > 3:
            continue
        uvs = np.array([uv[li].uv[:] for li in tri.loops], dtype=np.float32) * SIZE
        p = verts[np.array(tri.vertices)]
        e0, e1 = uvs[1] - uvs[0], uvs[2] - uvs[0]
        den = e0[0] * e1[1] - e1[0] * e0[1]
        if abs(den) < 1e-8:
            continue
        x0 = max(0, int(math.floor(float(uvs[:, 0].min()))))
        x1 = min(SIZE, int(math.ceil(float(uvs[:, 0].max()))))
        y0 = max(0, int(math.floor(float(uvs[:, 1].min()))))
        y1 = min(SIZE, int(math.ceil(float(uvs[:, 1].max()))))
        if x1 <= x0 or y1 <= y0:
            continue
        xx, yy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) + .5,
                             np.arange(y0, y1, dtype=np.float32) + .5)
        a = ((xx - uvs[0, 0]) * e1[1] - (yy - uvs[0, 1]) * e1[0]) / den
        b = (e0[0] * (yy - uvs[0, 1]) - e0[1] * (xx - uvs[0, 0])) / den
        c = 1.0 - a - b
        inside = (a >= -1e-5) & (b >= -1e-5) & (c >= -1e-5)
        if not inside.any():
            continue
        face = mesh.polygons[tri.polygon_index]
        n = np.array(wm.to_3x3() @ face.normal, dtype=np.float32)
        n /= max(float(np.linalg.norm(n)), 1e-8)
        # The left two atlas charts are the front and right-facing side. Keep
        # only their outward faces; the mirrored left side must not compete.
        u_mid, v_mid = float(uvs[:, 0].mean()), float(uvs[:, 1].mean())
        front_chart = u_mid < 704 and v_mid < 518
        side_chart = u_mid < 704 and v_mid >= 518
        axis = int(np.argmax(np.abs(n)))
        if zi < 3 and front_chart:
            if n[1] > -.70:
                continue
            axis = 1
            depth = (c * p[0, 1] + a * p[1, 1] + b * p[2, 1]) + .390
        elif zi < 3 and side_chart:
            if n[0] < .70:
                continue
            axis = 0
            depth = .362 - (c * p[0, 0] + a * p[1, 0] + b * p[2, 0])
        else:
            plane = hi[axis] if n[axis] > 0 else lo[axis]
            plane_coord = c * p[0, axis] + a * p[1, axis] + b * p[2, axis]
            depth = (plane - plane_coord
                     if n[axis] > 0 else
                     plane_coord - plane)
            depth = np.maximum(depth, 0.0)
        sl = np.s_[y0:y1, x0:x1]
        old = zdata[zi][sl]
        take = inside & (depth < old)
        if not take.any():
            continue
        old[take] = depth[take]
        pp = posdata[zi][sl]
        for ch in range(3):
            val = c * p[0, ch] + a * p[1, ch] + b * p[2, ch]
            pp[..., ch][take] = val[take]
        # The atlas is a linear projection of the two facade axes. Derive
        # these coordinates from the pixel center to avoid interpolation drift.
        if zi < 3 and front_chart:
            pp[..., 0][take] = ((xx - 8.0) / 860.0 - .403)[take]
            pp[..., 2][take] = ((yy - 8.0) / 860.0 - .181)[take]
        elif zi < 3 and side_chart:
            pp[..., 1][take] = ((xx - 8.0) / 860.0 - .390)[take]
            pp[..., 2][take] = ((yy - 518.0) / 860.0 - .181)[take]
        nn = normaldata[zi][sl]
        nn[take] = n
        axisdata[zi][sl][take] = axis
    masks = [np.isfinite(d) for d in zdata]
    return masks, zdata, posdata, normaldata, axisdata


def gutter(arr, source_mask, occupied, steps=GUTTER):
    """Copy edge texels outward into free atlas pixels to prevent filtered seams."""
    filled = source_mask.copy()
    for _ in range(steps):
        src, old = arr.copy(), filled.copy()
        add = np.zeros_like(filled)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sy0, sy1 = max(0, -dy), min(SIZE, SIZE-dy)
                sx0, sx1 = max(0, -dx), min(SIZE, SIZE-dx)
                ty0, ty1 = max(0, dy), min(SIZE, SIZE+dy)
                tx0, tx1 = max(0, dx), min(SIZE, SIZE+dx)
                cand = old[sy0:sy1, sx0:sx1] & ~filled[ty0:ty1, tx0:tx1] & ~occupied[ty0:ty1, tx0:tx1]
                if cand.any():
                    view = arr[ty0:ty1, tx0:tx1]
                    view[cand] = src[sy0:sy1, sx0:sx1][cand]
                    add[ty0:ty1, tx0:tx1] |= cand
        filled |= add
    return filled


def save_png(name, pixels, color=False, alpha=True):
    img = bpy.data.images.new(name, width=SIZE, height=SIZE, alpha=alpha, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if color else "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    if pixels.shape[-1] == 3:
        rgba = np.concatenate((pixels, np.full((SIZE, SIZE, 1), 255, np.float32)), axis=2)
    else:
        rgba = pixels
    rgba = np.clip(rgba.astype(np.float32), 0, 255) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    obj = bpy.data.objects.get("MobileGrave_Body")
    if obj is None or obj.type != "MESH":
        raise RuntimeError("body_r6.blend is missing MobileGrave_Body")
    masks, depths, positions, normals, axes = raster_zones(obj)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    facade_scope = (xx < 704) & (((yy >= 8) & (yy < 518)) | ((yy >= 518) & (yy < 1018)))
    # One depth test across stone, iron and glass. The rasterizer has already
    # rejected the inward/left faces and measured depth from the proper wall.
    all_depths = np.stack([np.where(masks[z] & facade_scope, depths[z], np.inf) for z in range(3)])
    nearest = np.argmin(all_depths, axis=0)
    has_surface = np.isfinite(all_depths.min(axis=0))
    for z in range(3):
        masks[z] &= ~facade_scope | (has_surface & (nearest == z))
    occupied = np.logical_or.reduce(masks)
    rng = np.random.default_rng(SEED)
    fine = rng.normal(0, 1.0, (SIZE, SIZE)).astype(np.float32)
    stain = smooth_noise(rng, 28, 22) - .5
    broad = smooth_noise(rng, 12, 14) - .5
    hnoise = smooth_noise(rng, 80, 80) - .5

    albedo = np.zeros((SIZE, SIZE, 3), np.float32)
    metallic = np.zeros((SIZE, SIZE), np.float32)
    smoothness = np.full((SIZE, SIZE), 0.12 * 255, np.float32)
    height = np.zeros((SIZE, SIZE), np.float32)

    # Neutral, nonblack atlas backing for unused texels within the documented charts.
    front_chart = (xx >= 8) & (xx <= 690) & (yy >= 8) & (yy <= 510)
    side_chart = (xx >= 8) & (xx <= 690) & (yy >= 518) & (yy <= 1018)
    right_iron = (xx >= 704) & (xx <= 1016) & (((yy >= 8) & (yy <= 320)) | ((yy >= 648) & (yy <= 960)))
    right_stone = (xx >= 704) & (xx <= 1016) & (yy >= 328) & (yy <= 640)
    stone_back = front_chart | side_chart | right_stone
    iron_back = right_iron
    back_stone = np.stack((36 + 3*stain, 38 + 3*stain, 43 + 3*stain), axis=2)
    back_iron = np.stack((29 + 2*hnoise, 30 + 2*hnoise, 35 + 2*hnoise), axis=2)
    albedo[stone_back] = back_stone[stone_back]
    albedo[iron_back] = back_iron[iron_back]
    smoothness[stone_back] = 46
    smoothness[iron_back] = 112
    metallic[iron_back] = 196

    # Old, dark stone. Mottling and subtle vertical rain marks stay restrained.
    stone = masks[0]
    stone_var = 2.2 * fine + 8.0 * stain + 3.2 * broad
    stone_rgb = np.stack((36 + stone_var, 38 + stone_var, 43 + stone_var), axis=2)
    p = positions[0]
    dep, ax = depths[0], axes[0]
    front = stone & (yy < 510) & (xx < 690) & (ax == 1)
    side = stone & (yy >= 518) & (yy < 1018) & (xx < 690) & (ax == 0)
    facade = front | side
    horizontal = np.zeros((SIZE, SIZE), bool)
    vertical = np.zeros((SIZE, SIZE), bool)
    row = np.floor((p[..., 2] + .181) / .070 + 1e-5)
    zphase = np.mod(p[..., 2] + .181, .070)
    recessed = facade & (dep > .025)
    proud = facade & ~recessed
    # Every course shares the atlas/world z grid; piers receive one joint per
    # three courses, which leaves three or four visible joints over their height.
    horizontal |= recessed & (zphase < .003)
    horizontal |= proud & (np.mod(row, 3) == 0) & (zphase < .003)
    for active, tangent, minimum in ((front, p[..., 0], .403), (side, p[..., 1], .390)):
        mortar_x = np.mod(tangent + minimum + np.mod(row, 2) * .0725, .145)
        vertical |= active & recessed & (mortar_x < .003)
    joints = stone & facade & (horizontal | vertical)
    # Mortar is 35% darker than its local stone and recessed in the normal map.
    stone_rgb[joints] *= .65
    height[stone] += .012 * hnoise[stone]
    height[joints] -= .055
    smoothness[stone] = (0.12 + 0.13 * np.clip(stain[stone] + .5, 0, 1)) * 255

    # Wrought iron with fine hammer scale and a few nearly black-brown rust blooms.
    iron = masks[1]
    iron_var = 2.0 * fine + 5.2 * hnoise + 4.0 * stain
    iron_rgb = np.stack((29 + iron_var, 30 + iron_var, 35 + iron_var), axis=2)
    rust_coarse = smooth_noise(rng, 44, 37)
    rust_fine = smooth_noise(rng, 130, 170)
    rust_amount = np.clip((rust_coarse - .86) / .14, 0, 1) * np.clip((rust_fine - .42) / .36, 0, 1)
    rust_amount *= iron
    rust_color = np.array([46, 28, 22], np.float32)
    iron_rgb = iron_rgb * (1 - .72 * rust_amount[..., None]) + rust_color * (.72 * rust_amount[..., None])
    albedo[iron] = iron_rgb[iron]
    metallic[iron] = 196 + 12 * (hnoise[iron] + .5)
    smoothness[iron] = 91 + 33 * (hnoise[iron] + .5)
    height[iron] += .018 * hnoise[iron] + .012 * fine[iron]

    # Stone assignment is delayed until wear is composed below.
    albedo[stone] = stone_rgb[stone]
    metallic[stone] = 0

    # Zone 3 is the utility/top atlas: even hammered black iron, with no rust decals.
    game = masks[3]
    game_var = 1.0 * fine + 2.8 * hnoise
    game_rgb = np.stack((29 + game_var, 30 + game_var, 35 + game_var), axis=2)
    albedo[game] = game_rgb[game]
    metallic[game] = 196 + 12 * (hnoise[game] + .5)
    smoothness[game] = 96 + 22 * (hnoise[game] + .5)
    height[game] += .014 * hnoise[game]

    # Glass coverage and depth come only from zone-2 mesh triangles and their UVs.
    glass = masks[2]
    gp = positions[2]
    gd = depths[2]
    gaxis = axes[2]
    fx, fy, fz = gp[..., 0], gp[..., 1], gp[..., 2]
    is_front = glass & (gaxis == 1)
    is_side = glass & (gaxis == 0)
    u = np.where(is_front, fx, fy)
    inward = np.zeros((SIZE, SIZE), np.float32)
    rose = is_front & (((fx + .0205) ** 2 + (fz - .165) ** 2) < .074 ** 2)
    rose_glow = np.clip(1 - np.sqrt((fx + .0205) ** 2 + (fz - .165) ** 2) / .074, 0, 1) ** .72
    inward = np.maximum(inward, rose_glow * is_front)

    def pane_glow(center, half_width, zlo, zhi):
        zcenter = (zlo + zhi) * .5
        half_height = (zhi - zlo) * .5
        radius = np.sqrt(((u - center) / half_width) ** 2 + ((fz - zcenter) / half_height) ** 2)
        return np.clip(1 - radius, 0, 1) ** .72

    # Exact Gothic openings from the brief; the rasterized mesh clips each glow
    # to its pane silhouette while this radial falloff stays left/right symmetric.
    for center in (-.267, .226):
        inward = np.maximum(inward, pane_glow(center, .045, -.095, .228) * is_front)
    for center in (-.1132, -.0205, .0722):
        inward = np.maximum(inward, pane_glow(center, .0347, -.095, .030) * is_front)
    for center in (-.224, -.117, .131, .238):
        inward = np.maximum(inward, pane_glow(center, .0395, -.095, .158) * is_side)
    for center in (-.1705, .1845):
        r = np.sqrt((u - center) ** 2 + (fz - .215) ** 2)
        inward = np.maximum(inward, np.clip(1 - r / .038, 0, 1) ** .72 * is_side)
    glass_red = np.stack((58 + 64 * inward, 10 + 10 * inward, 18 + 16 * inward), axis=2)

    def frac(v):
        return v - np.floor(v)
    pitch = .025
    d1 = np.minimum(frac((u + fz) / pitch + .5), 1 - frac((u + fz) / pitch + .5))
    d2 = np.minimum(frac((u - fz) / pitch + .5), 1 - frac((u - fz) / pitch + .5))
    lead = glass & (np.minimum(d1, d2) < .046) & ~rose
    # The rose has no lead grid; its cut facets vary only slightly in darkness.
    angle = np.arctan2(fz - .165, fx + .0205)
    sector = (np.floor((angle + math.pi) * (12.0 / (2 * math.pi))).astype(np.int32) % 12)
    rose_delta = np.array([-3, 1, -1, 3, 0, -2, 2, 1, -1, 2, 0, -2], np.float32)[sector]
    glass_red[rose] += rose_delta[rose, None]
    glass_red[lead] = np.array([25, 26, 30], np.float32)
    albedo[glass] = glass_red[glass]
    metallic[glass] = 0
    smoothness[glass] = 191
    height[glass] += .012 * hnoise[glass]
    height[lead] -= .035

    # Depth shading uses the same winning wall surface used for visibility.
    depth = np.full((SIZE, SIZE), np.inf, np.float32)
    facade_normal = np.zeros((SIZE, SIZE, 3), np.float32)
    facade_axis = np.full((SIZE, SIZE), -1, np.int8)
    facade_u = np.zeros((SIZE, SIZE), np.float32)
    for z in (0, 1, 2):
        take = masks[z]
        depth[take] = depths[z][take]
        facade_normal[take] = normals[z][take]
        facade_axis[take] = axes[z][take]
        front_hit = take & (axes[z] == 1)
        side_hit = take & (axes[z] == 0)
        facade_u[front_hit] = positions[z][..., 0][front_hit]
        facade_u[side_hit] = positions[z][..., 1][side_hit]
    visible = np.isfinite(depth)
    safe_d = np.where(visible, depth, 0.0)
    # Atmospheric pocketing at max 45%; nearest outer planes remain fully legible.
    shade = 1.0 - .45 * np.clip((safe_d - .008) / .095, 0, 1)
    shade = np.where(visible, shade, 1.0)
    facade_zone = visible & (masks[0] | masks[1])
    albedo[facade_zone] *= shade[facade_zone, None]

    # Depth steps identify exposed moulding edges. A smooth, seeded wear field
    # makes 1-3 px runs instead of a dotted contour; sloped bevel faces are excluded.
    edge_strength = np.zeros((SIZE, SIZE), np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        sy0, sy1 = max(0, -dy), min(SIZE, SIZE-dy)
        sx0, sx1 = max(0, -dx), min(SIZE, SIZE-dx)
        ty0, ty1 = max(0, dy), min(SIZE, SIZE+dy)
        tx0, tx1 = max(0, dx), min(SIZE, SIZE+dx)
        a = safe_d[ty0:ty1, tx0:tx1]
        b = safe_d[sy0:sy1, sx0:sx1]
        both = visible[ty0:ty1, tx0:tx1] & visible[sy0:sy1, sx0:sx1]
        edge_strength[ty0:ty1, tx0:tx1] = np.maximum(edge_strength[ty0:ty1, tx0:tx1], np.where(both, b-a, 0))
    core = facade_zone & (edge_strength > .0017)
    edge_band = core.copy()
    frontier = core.copy()
    for _ in range(2):
        grown = frontier.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sy0, sy1 = max(0, -dy), min(SIZE, SIZE-dy)
                sx0, sx1 = max(0, -dx), min(SIZE, SIZE-dx)
                ty0, ty1 = max(0, dy), min(SIZE, SIZE+dy)
                tx0, tx1 = max(0, dx), min(SIZE, SIZE+dx)
                grown[ty0:ty1, tx0:tx1] |= frontier[sy0:sy1, sx0:sx1]
        frontier = grown & facade_zone
        edge_band |= frontier
    flat_surface = (((facade_axis == 1) & (np.abs(facade_normal[..., 1]) > .97)) |
                    ((facade_axis == 0) & (np.abs(facade_normal[..., 0]) > .97)))
    wear_patch = smooth_noise(rng, 48, 48)
    # Leave the chamfered outer corner edges of the piers clean; the broad
    # front-facing pier planes still receive the same broken edge wear.
    worn = edge_band & facade_zone & flat_surface & (np.abs(facade_u) < .315) & (wear_patch > .36)
    wear_blend = .42 + .24 * np.clip((wear_patch - .36) / .64, 0, 1)
    albedo[worn] = (albedo[worn] * (1 - wear_blend[worn, None]) +
                    np.array([106, 108, 114], np.float32) * wear_blend[worn, None])

    # Emission is only the dim blood-red glass, never the lead came or other zones.
    emission = np.zeros((SIZE, SIZE, 3), np.float32)
    glass_glow = np.clip(inward, 0, 1) * glass * (~lead)
    emission[..., 0] = 110 * glass_glow
    emission[..., 1] = 14 * glass_glow
    emission[..., 2] = 24 * glass_glow

    # Surface-only normal detail: masonry joints, hammer texture, grain and lead seams.
    gy, gx = np.gradient(height)
    nx = np.clip(-gx * 4.2 + .035 * (fine + hnoise), -.38, .38)
    ny = np.clip(-gy * 4.2 + .035 * (np.roll(fine, 1, axis=0) - fine), -.38, .38)
    nz = np.sqrt(np.maximum(1 - nx * nx - ny * ny, .72))
    normal = np.stack((128 + 127 * nx, 128 + 127 * ny, 128 + 127 * nz), axis=2)
    normal[~occupied] = np.array([128, 128, 255], np.float32)

    # Copy each atlas island's boundary six texels into unused gutters on all maps.
    rgb = np.clip(np.rint(albedo), 0, 255).astype(np.float32)
    nmap = np.clip(np.rint(normal), 0, 255).astype(np.float32)
    mask = np.stack((metallic, np.zeros_like(metallic), np.zeros_like(metallic), smoothness), axis=2)
    emap = np.clip(np.rint(emission), 0, 255).astype(np.float32)
    for zi, active in enumerate(masks):
        if not active.any():
            continue
        pad = gutter(rgb, active, occupied)
        # Other charts stay intact; the same pale/metal/glass edge is extended at seams.
        rgb[pad & ~occupied] = rgb[pad & ~occupied]
        npad = gutter(nmap, active, occupied)
        nmap[npad & ~occupied] = nmap[npad & ~occupied]
        mpad = gutter(mask, active, occupied)
        mask[mpad & ~occupied] = mask[mpad & ~occupied]
        epad = gutter(emap, active, occupied)
        emap[epad & ~occupied] = emap[epad & ~occupied]

    # These three overlapping utility atlas slots are deliberately constant,
    # including texels without mesh coverage, so unrelated UVs cannot leak in.
    right_col = (xx >= 704) & (xx <= 1016)
    bands = (
        (right_col & (yy >= 8) & (yy <= 320), [29, 30, 35], 204, 112),
        (right_col & (yy >= 328) & (yy <= 640), [36, 38, 43], 0, 46),
        (right_col & (yy >= 648) & (yy <= 960), [29, 30, 35], 204, 105),
    )
    for band, color, metal, smooth in bands:
        rgb[band] = np.asarray(color, np.float32)
        nmap[band] = np.array([128, 128, 255], np.float32)
        mask[band, 0] = metal
        mask[band, 1:3] = 0
        mask[band, 3] = smooth
        emap[band] = 0

    # Albedo and emission must be RGB; packed mask is RGBA with alpha independent of RGB.
    save_png("goth_body_albedo.png", rgb, color=True, alpha=False)
    save_png("goth_body_normal.png", nmap, color=False, alpha=False)
    save_png("goth_body_mask.png", mask, color=False, alpha=True)
    save_png("goth_body_emission.png", emap, color=True, alpha=False)
    print("created 1024x1024 goth textures in", OUT)


main()
