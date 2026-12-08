# Build a main character as a bare, realistic body with MPFB (MakeHuman for Blender, CC0 assets) and export a GLB for the game.
#   ~/Applications/Blender.app/Contents/MacOS/Blender -b --python make_body.py -- thea ../../public/play/assets/bare/thea.glb
#   (who: thea or mikon, from docs/model-sheets.md)
# The MPFB extension must be installed and enabled, with the MakeHuman system assets and Skins 01 in its data folder.
# Each gets the game-engine skeleton (its bones are renamed in the game), and shape keys for blinking and talking made
# from MakeHuman's own expression units, carried over to the eyelashes and brows, named as the game's faces expect.
# The body is then thinned where nobody looks closely (the trunk and legs, mostly under clothes), keeping the face and
# hands at full detail, so body and clothes fit the 35k-triangle budget (docs/budgets.md).
import bpy, sys, os, math
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHO = args[0] if args else "thea"
out = args[1] if len(args) > 1 else "/tmp/%s.glb" % WHO
mpfb = sys.modules.get("bl_ext.user_default.mpfb")
if mpfb is None:
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.faceservice import FaceService
from bl_ext.user_default.mpfb.services.exportservice import ExportService
import mathutils
from mathutils.bvhtree import BVHTree

DATA = "/Users/karnikasehgal/Library/Application Support/Blender/5.4/extensions/.user/user_default/mpfb/data"
UNITS = os.path.join(os.path.dirname(sys.modules["bl_ext.user_default.mpfb"].__file__), "data/targets/expression/units/caucasian")
def asset(*p): return os.path.join(DATA, *p)

# Each character from its model sheet (docs/model-sheets.md): build, face, skin, hair, eyes, height.
CAST = {
    # Thea: a young woman of about 23, petite, slim and shapely. The approved build, with its weak points fixed: the eyes
    # smaller and less wide open (a softer lid), a skin without the heavy eye makeup, a bust that is round, not conical.
    "thea": dict(height=1.60, prefix="thea_", thin=.28,
        phenotype={"gender": 0.0, "age": 0.5, "muscle": 0.42, "weight": 0.38, "proportions": 1.0, "height": 0.35, "cupsize": 0.6, "firmness": 0.75,
                   "race": {"caucasian": 0.9, "asian": 0.05, "african": 0.05}},
        targets=[("measure-waist-circ-decr", .45), ("stomach-pregnant-decr", 1.0), ("hip-scale-horiz-incr", .12), ("measure-shoulder-dist-decr", .15),
            ("l-eye-scale-incr", .12), ("r-eye-scale-incr", .12), ("neck-scale-horiz-decr", .2),
            # a soft, young face: an oval head, a narrower chin, fuller lips with the corners lifted, a small neat nose, high cheekbones
            ("head-oval", .4), ("head-age-decr", .3), ("chin-width-decr", .3), ("mouth-upperlip-volume-incr", .35), ("mouth-lowerlip-volume-incr", .3),
            ("mouth-angles-up", .25), ("mouth-cupidsbow-incr", .3), ("nose-scale-horiz-decr", .2), ("nose-point-up", .2), ("nose-volume-decr", .2),
            ("l-cheek-bones-incr", .2), ("r-cheek-bones-incr", .2),
            # the lids a little more open than MakeHuman's (lowered, with the game resting them a fifth shut too, she looked asleep)
            ("l-eye-height1-incr", .2), ("r-eye-height1-incr", .2),
            # (she is only ever seen dressed: no nipples to show through a fitted bodice) and a rounder, softer bust
            ("nipple-point-decr", 1.0), ("nipple-size-decr", .6), ("breast-point-decr", 1.0), ("breast-trans-down", .2), ("breast-dist-incr", .15),
            ("breast-volume-vert-down", .25)],
        # clear pale skin with soft natural makeup, as the pin (the ginger skin's freckles read as dark spots in the game's light)
        skin="skins/toigo_light_skin_with_natural_makeup/young_lightskinned_female_diffuse4.png",
        # hair as the pin (641481540722610931) wears it: near-black brown, drawn back off the face into a knot at the back
        # of the head (MPFB's braid, coiled up; see "chignon" below). (The auburn bob sat like a helmet and hid her brow.)
        eyes="brownlight", eyebrows="eyebrow002", eyelashes="eyelashes02", hair="braid01", chignon=True,
        hair_rgb=(.032, .018, .011), hair_gain=1.25, brow_rgb=(.035, .02, .012), lash_rgb=(.02, .012, .008)),
    # Mikon: a stocky, pear-shaped man of about 40, 1.68 m: short legs, a round belly, broad soft shoulders, big hands;
    # olive, weathered skin with two days of dark stubble; short black curls thinning on top; thick black brows.
    "mikon": dict(height=1.68, prefix="mikon_",
        # (the sheet's values, then pushed until the built body meets the sheet's landmarks, which matter more: built at
        # weight .8 he measured 91 cm round the chest, 88 the belly, 100 the hips and his knee 55 cm up, against 112,
        # 112, 110 and 46)
        phenotype={"gender": 1.0, "age": 0.615, "muscle": 0.5, "weight": 1.0, "proportions": 0.25, "height": 0.3,
                   "race": {"caucasian": 0.8, "asian": 0.05, "african": 0.15}},
        targets=[("stomach-pregnant-incr", 1.0), ("measure-upperleg-height-decr", 1.0), ("measure-lowerleg-height-decr", .8),
            ("measure-shoulder-dist-incr", .2), ("measure-neck-circ-incr", .3), ("head-round", .4), ("nose-volume-incr", .5),
            ("nose-scale-horiz-incr", .3), ("l-eye-scale-incr", .2), ("r-eye-scale-incr", .2), ("l-hand-scale-incr", .15), ("r-hand-scale-incr", .15),
            ("measure-hips-circ-incr", .3), ("measure-bust-circ-incr", .5), ("measure-waist-circ-incr", .6), ("torso-scale-horiz-incr", .15),
            ("l-upperleg-fat-incr", .4), ("r-upperleg-fat-incr", .4), ("l-upperarm-fat-incr", .4), ("r-upperarm-fat-incr", .4)],
        skin="skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png",
        eyes="brown", eyebrows="eyebrow009", eyelashes="eyelashes01", hair="short02",
        hair_rgb=(.0103, .0074, .0060), hair_gain=1.0, brow_rgb=(.012, .008, .006), lash_rgb=(.01, .007, .005)),
}
C = CAST[WHO]

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
info = HumanService._create_default_human_info_dict()
info["phenotype"] = C["phenotype"]
info["targets"] = [{"target": t, "value": v} for t, v in C["targets"]]
info["rig"] = "game_engine"
info["eyes"] = "low-poly/low-poly.mhclo"
info["eyebrows"] = "%s/%s.mhclo" % (C["eyebrows"], C["eyebrows"])
info["eyelashes"] = "%s/%s.mhclo" % (C["eyelashes"], C["eyelashes"])
info["teeth"] = "teeth_base/teeth_base.mhclo"
info["tongue"] = "tongue01/tongue01.mhclo"
info["hair"] = "%s/%s.mhclo" % (C["hair"], C["hair"])
info["skin_material_type"] = "NONE"
settings = HumanService.get_default_deserialization_settings()
settings.update({"subdiv_levels": 0, "load_clothes": False})
body = HumanService.deserialize_from_dict(info, settings)
rig = body.parent
print("BODY", body.name, "RIG", rig and rig.name, [c.name for c in rig.children])

# fold the body's shape into the mesh, then add the face's moving shapes on top
TargetService.bake_targets(body)
unit = {}
for n in ["eye-left-closure", "eye-right-closure", "mouth-open", "mouth-retraction", "mouth-pursing", "mouth-protusion", "mouth-compression",
          "mouth-corner-puller", "eyebrows-left-inner-up", "eyebrows-right-inner-up", "mouth-depression"]:
    unit[n] = TargetService.load_target(body, os.path.join(UNITS, n + ".target.gz"), weight=0.0, name="u_" + n)
# each game shape is a mix of units; made under a borrowed ARKit/viseme name so MPFB carries it to the lashes and brows
MIX = {
    "eyeBlinkLeft": ("AK_09_EyeBlinkLeft", {"eye-left-closure": 1}),
    "eyeBlinkRight": ("AK_10_EyeBlinkRight", {"eye-right-closure": 1}),
    "jawOpen": ("AK_25_JawOpen", {"mouth-open": .8}),
    "browInnerUp": ("AK_03_BrowInnerUp", {"eyebrows-left-inner-up": .8, "eyebrows-right-inner-up": .8}),
    "mouthSmileLeft": ("AK_44_MouthSmileLeft", {"mouth-corner-puller": .45}),
    "mouthSmileRight": ("AK_45_MouthSmileRight", {"mouth-corner-puller": .45}),
    "aa_02": ("AA_VI_10_aa", {"mouth-open": .55}),
    "ey_eh_uh_04": ("AA_VI_11_E", {"mouth-open": .25, "mouth-retraction": .5}),
    "ow_08": ("AA_VI_13_O", {"mouth-open": .35, "mouth-pursing": .55}),
    "y_iy_ih_ix_06": ("AA_VI_12_I", {"mouth-open": .12, "mouth-retraction": .6}),
    "w_uw_07": ("AA_VI_14_U", {"mouth-pursing": .7, "mouth-protusion": .3}),
    "p_b_m_21": ("AA_VI_01_PP", {"mouth-compression": .6}),
    "s_z_15": ("AA_VI_07_SS", {"mouth-retraction": .4, "mouth-open": .06}),
    "f_v_18": ("AA_VI_02_FF", {"mouth-depression": .4, "mouth-open": .08}),
}
for tmp, (final, mix) in MIX.items():
    for k in body.data.shape_keys.key_blocks: k.value = 0  # (each mix from the units alone, never from the mixes made before it)
    for n, v in mix.items(): unit[n].value = v
    body.shape_key_add(name=tmp, from_mix=True).value = 0
for k in body.data.shape_keys.key_blocks: k.value = 0
for k in list(unit.values()): body.shape_key_remove(k)
FaceService.interpolate_targets(body)
ExportService.bake_modifiers_remove_helpers(body, bake_masks=False, remove_helpers=True, also_proxy=False)
meshes = [c for c in rig.children if c.type == "MESH"]
for m in meshes:
    if m.data.shape_keys:
        for kb in m.data.shape_keys.key_blocks:
            if kb.name in MIX: kb.name = MIX[kb.name][0]
            kb.value = 0
    for mod in list(m.modifiers):
        if mod.type != "ARMATURE": m.modifiers.remove(mod)
    print("MESH", m.name, len(m.data.vertices), len(m.data.polygons), m.data.shape_keys and [k.name for k in m.data.shape_keys.key_blocks])

hair = next(m for m in meshes if C["hair"] in m.name)
eyes_z0 = sum((m.matrix_world @ v.co).z for m in meshes if "low-poly" in m.name for v in m.data.vertices) / max(1, sum(len(m.data.vertices) for m in meshes if "low-poly" in m.name))
eyes = next(m for m in meshes if "low-poly" in m.name)
if hair.data.shape_keys: hair.shape_key_clear()
dg = bpy.context.evaluated_depsgraph_get(); bm_body = body.evaluated_get(dg)
bvh = BVHTree.FromObject(bm_body, dg)
inv = hair.matrix_world.inverted()
def ss(e0, e1, x): t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

if C["hair"] == "bob02":  # (bob01's fringe sits clear of her eyes already; the sweep tore it)
    # The bob's long side fringe hangs over her right eye: sweep it aside to the temple, swinging each strand about the
    # parting (the lower, the further), then keep every strand just clear of the skin.
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
    re = [v for v in ev if v.x < 0]; eye = sum(re, mathutils.Vector()) / len(re)  # her right eye (Blender: -x is her right, -y her front)
    front = min(v.y for v in ev)
    pivot = mathutils.Vector((eye.x + .045, eye.y, eye.z + .085))  # the parting, above the inner corner of the eye
    SWEEP = .42  # radians, for a strand that reaches the eye
    moved = 0
    for v in hair.data.vertices:
        p = hair.matrix_world @ v.co
        # how much of this is fringe: in front of the face, below the parting, on her right (soft edges, so nothing tears)
        w = ss(front + .07, front + .02, p.y) * ss(pivot.z + .02, pivot.z - .02, p.z) * ss(pivot.x + .06, pivot.x + .01, p.x)
        if w <= 0: continue
        d = p - pivot; drop = min(1.0, max(0.0, -d.z / .085)); a = SWEEP * w * drop * drop * (3 - 2 * drop)
        c, s_ = np.cos(a), np.sin(a)
        q = mathutils.Vector((pivot.x + d.x * c + d.z * s_, p.y, pivot.z - d.x * s_ + d.z * c))
        # and laid back against the head (swung out, it stood off the temple like a wing)
        hit = bvh.find_nearest(q)
        if hit[0] is not None:
            gap = (q - hit[0]).dot(hit[1]); lim = .006 + (1 - w) * .03
            if gap > lim: q = q - hit[1] * (gap - lim)
        v.co = inv @ q; moved += 1
    print("FRINGE", moved, "eye", tuple(round(x, 3) for x in eye))
if C.get("chignon"):
    # The braid that hangs down her back, coiled into a knot against the back of the head (a Greek chignon). Each braid
    # vertex keeps its place across the braid (how far it sits from the braid's middle line) and is carried along a
    # spiral that winds inward and stands a little out from the skull, then is tied to the head bone alone.
    hv = [hair.matrix_world @ v.co for v in hair.data.vertices]
    hc = rig.matrix_world @ rig.data.bones["head"].head_local
    knot_z = eyes_z0 - .01; nape_z = knot_z - .045
    braid = [i for i, p in enumerate(hv) if p.z < nape_z + .015 and p.y > hc.y]
    zb = sorted(hv[i].z for i in braid); z_top = nape_z + .015; z_bot = zb[0]
    print("CHIGNON braid verts", len(braid), "of", len(hv), "from z", round(z_top, 3), "to", round(z_bot, 3))
    # the braid's middle line, in slices down its length
    NB = 40; bins = [[] for _ in range(NB)]
    for i in braid: bins[min(NB - 1, int((z_top - hv[i].z) / (z_top - z_bot + 1e-6) * NB))].append(hv[i])
    mid = []
    for b in bins: mid.append(sum(b, mathutils.Vector()) / len(b) if b else None)
    for k in range(NB):  # (empty slices take a neighbour's)
        if mid[k] is None: mid[k] = next(m for m in mid[k:] + mid[::-1] if m is not None)
    seg = [0.0]
    for k in range(1, NB): seg.append(seg[-1] + (mid[k] - mid[k - 1]).length)
    L = seg[-1] + 1e-6
    back = max(p.y for p in hv if abs(p.z - knot_z) < .02 and abs(p.x) < .03)
    K = mathutils.Vector((0, back + .004, knot_z))
    R0, R1, BULGE, SQ = .03, .007, .02, .6
    th0 = -math.pi / 2; turn = L / ((R0 + R1) / 2)
    hg = hair.vertex_groups.get("head") or hair.vertex_groups.new(name="head")
    for i in braid:
        p = hv[i]; f = (z_top - p.z) / (z_top - z_bot + 1e-6) * (NB - 1); k = min(NB - 2, int(f)); t = f - k
        c = mid[k].lerp(mid[k + 1], t); u = (seg[k] + (seg[k + 1] - seg[k]) * t) / L   # 0 at the nape, 1 at the tip
        w = ss(nape_z + .015, nape_z - .01, p.z)  # (eased in just below the nape, so the cap and the knot join)
        th = th0 + turn * u; R = R0 + (R1 - R0) * u
        rad = mathutils.Vector((math.cos(th), 0, math.sin(th)))
        q = K + rad * R + mathutils.Vector((0, BULGE * math.sin(math.pi * min(1, u * 1.6)) * .8 + .006, 0))
        d = p - c
        q = q + rad * (d.y * SQ) + mathutils.Vector((d.x * SQ * .6, abs(d.x) * SQ * .5, 0))  # across the braid: thickness outward, width into the bun
        hair.data.vertices[i].co = inv @ p.lerp(q, w)
        if w > 0:
            v = hair.data.vertices[i]
            for e in list(v.groups):
                gname = hair.vertex_groups[e.group].name
                if gname != "head": hair.vertex_groups[e.group].add([i], e.weight * (1 - w), "REPLACE")
            hg.add([i], w + (1 - w) * next((e.weight for e in v.groups if e.group == hg.index), 0), "REPLACE")
    # and nothing over the face: every strand in front of the ears and below the hairline is drawn up and back to it
    # (the braid's own fringe fell across her forehead to the eyes), then laid on the skull
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]; ez = sum(p.z for p in ev) / len(ev)
    drawn = 0; bset = set(braid)
    for i, v in enumerate(hair.data.vertices):
        p = hair.matrix_world @ v.co
        if i in bset and p.z < nape_z: continue
        hl = ez + .058 - 6 * p.x * p.x  # the hairline: high at the middle of the brow, lower at the temples
        w = ss(hc.y - .005, hc.y - .03, p.y)  # (in front of the ears only)
        if w <= 0 or p.z >= hl: continue
        q = mathutils.Vector((p.x * (1 - .25 * w), p.y, hl - (hl - p.z) * .12))
        q = p.lerp(q, w)
        hit = bvh.find_nearest(q)
        if hit[0] is not None: q = hit[0] + hit[1] * .005
        v.co = inv @ q; drawn += 1
    print("DRAWN BACK", drawn)
    print("CHIGNON knot at", tuple(round(x, 3) for x in K), "braid length", round(L, 3), "turns", round(turn / (2 * math.pi), 2))
for v in hair.data.vertices:  # clear of the skin by a few millimetres
    p = hair.matrix_world @ v.co; hit = bvh.find_nearest(p)
    if hit[0] is None: continue
    loc, nrm = hit[0], hit[1]; gap = (p - loc).dot(nrm)
    if gap < .004: v.co = inv @ (p + nrm * (.004 - gap))

# Volume: a second layer of the same strands lifted off the first and waved, so the bob has the soft, wavy depth of
# the sheet's (one cap of cards read as a helmet). It shares the cap's texture, weights and alpha.
if C.get("hair_layer"):
    import bmesh
    lay = hair.copy(); lay.data = hair.data.copy(); bpy.context.scene.collection.objects.link(lay)
    bm = bmesh.new(); bm.from_mesh(lay.data); bm.normal_update(); hc = rig.matrix_world @ rig.data.bones["head"].head_local + mathutils.Vector((0, 0, .06))
    for v in bm.verts:
        p = lay.matrix_world @ v.co; d = p - hc; a = math.atan2(d.x, -d.y)
        lift = C["hair_layer"] * (1 + .6 * math.sin(p.z * 95 + a * 5)) * ss(eyes_z0 - .02, eyes_z0 + .05, p.z) ** .5
        odir = mathutils.Vector((d.x, d.y, max(0, d.z) * .6)).normalized()
        v.co = lay.matrix_world.inverted() @ (p + odir * lift + mathutils.Vector((0, 0, -.004 * math.sin(a * 9))))
    bm.to_mesh(lay.data); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); lay.select_set(True); hair.select_set(True); bpy.context.view_layer.objects.active = hair
    bpy.ops.object.join()

# ---------- textures ----------
def image(path): return bpy.data.images.load(path, check_existing=True)
def pixels(img):
    w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); return px.reshape(h, w, 4)
def new_image(name, px):
    h, w = px.shape[:2]; img = bpy.data.images.new(name, w, h, alpha=True); img.pixels.foreach_set(px.astype(np.float32).ravel()); img.pack(); return img
def recolor(img, rgb, gain=1.0):
    # keep the strands' light and shade (and alpha), replace their colour
    px = pixels(img).reshape(-1, 4).copy()
    lum = px[:, :3] @ np.array([.2126, .7152, .0722], dtype=np.float32); a = px[:, 3] > .3
    mean = lum[a].mean() if a.any() else .2
    s = np.clip(lum / mean, .25, 2.2) * gain
    px[:, :3] = np.clip(np.outer(s, np.array(rgb, dtype=np.float32)), 0, 1)
    return new_image(img.name + "_dyed", px.reshape(img.size[1], img.size[0], 4))
def raster(obj, weight, size):
    # a mask in the mesh's texture space: each face filled with its corners' weights (weight(world position) -> 0..1)
    me = obj.data; uvl = me.uv_layers.active.data; M = np.zeros((size, size), dtype=np.float32)
    W = [weight(obj.matrix_world @ v.co) for v in me.vertices]
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        ws = [W[me.loops[l].vertex_index] for l in t.loops]
        if max(ws) <= 0: continue
        P = np.array([uvl[l].uv[:] for l in t.loops]) * (size - 1)
        x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(0, x0), min(size, x1 + 1)), np.arange(max(0, y0), min(size, y1 + 1)))
        if xs.size == 0: continue
        (ax, ay), (bx, by), (cx, cy) = P; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den; l1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den; l2 = 1 - l0 - l1
        inside = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
        val = l0 * ws[0] + l1 * ws[1] + l2 * ws[2]
        sub = M[ys[inside], xs[inside]]; M[ys[inside], xs[inside]] = np.maximum(sub, val[inside])
    return M  # (row 0 is the bottom of the image, as Blender stores it)
def blur(M, r):
    k = np.exp(-np.arange(-2 * r, 2 * r + 1) ** 2 / (2 * r * r)); k /= k.sum()
    M = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 0, M)
    return np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 1, M)

# body landmarks for the painted details (Blender axes: -y is the front, z up), from the bones and the eyes
bw = lambda n: rig.matrix_world @ rig.data.bones[n].head_local
skin_img = image(asset(C["skin"]))
if WHO == "mikon":
    px = pixels(skin_img)[:, :, :4].copy(); S = px.shape[0]
    # olive, warmer and darker than the pale skin painted: each channel scaled so the skin's average lands on a weathered
    # olive (linear), keeping all the painted light, shade and pores
    sk = px[:, :, :3].reshape(-1, 3); lum = sk @ np.array([.2126, .7152, .0722]); mid = (lum > np.percentile(lum, 30)) & (lum < np.percentile(lum, 90))
    mean = sk[mid].mean(0); OLIVE = np.array([.47, .315, .19])
    px[:, :, :3] = np.clip(px[:, :, :3] * (OLIVE / mean), 0, 1)
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]; eye = sum(ev, mathutils.Vector()) / len(ev)
    head = bw("head"); front = min(v.y for v in ev)
    bodyv = [body.matrix_world @ v.co for v in body.data.vertices]
    face = [p for p in bodyv if abs(p.x) < .03 and p.z < eye.z and p.z > eye.z - .16 and p.y < front + .02]
    nose_tip = min(face, key=lambda p: p.y); chin = min((p for p in bodyv if abs(p.x) < .01 and p.y < nose_tip.y + .06 and p.z > eye.z - .2 and p.z < nose_tip.z - .04), key=lambda p: p.z)  # (the point of the chin, not the throat)
    mouth_z = nose_tip.z - (nose_tip.z - chin.z) * .42; ear_y = head.y + .005
    print("FACE eye", tuple(round(x, 3) for x in eye), "nose", tuple(round(x, 3) for x in nose_tip), "chin", tuple(round(x, 3) for x in chin), "mouth z", round(mouth_z, 3))
    def stubble(p):
        # two days of beard: the jaw, chin, upper lip and the top of the throat; not the lips, not the cheeks above the bone
        if p.y > ear_y: return 0.0
        # (its upper edge slants from under the nose down to the jaw corner, and fades over a few centimetres)
        edge = nose_tip.z - .012 - abs(p.x) * .45
        w = ss(edge + .012, edge - .02, p.z) * ss(ear_y, ear_y - .03, p.y)
        w = max(w, ss(chin.z - .07, chin.z - .03, p.z) * ss(chin.z + .01, chin.z - .01, p.z) * ss(head.y + .02, head.y - .03, p.y))  # under the jaw
        lips = ((p.x / .027) ** 2 + ((p.z - mouth_z) / .0105) ** 2)
        w *= ss(.75, 1.25, lips)
        return float(max(0.0, min(1.0, w)))
    M = blur(raster(body, stubble, S), 7)
    rng = np.random.default_rng(7); grain = rng.random((S, S)).astype(np.float32); grain = .55 + .45 * (grain > .45)
    d = (M * grain)[:, :, None]
    px[:, :, :3] = px[:, :, :3] * (1 - .5 * d) + np.array([.02, .022, .026]) * .5 * d
    # weathered by the market: the face and the forearms a little darker and redder
    def sun(p):
        face_w = .8 * ss(head.y + .04, head.y - .02, p.y) * ss(eye.z - .34, eye.z - .24, p.z) * ss(.12, .08, abs(p.x))
        if face_w > 0: return face_w
        hand = bw("hand_l") if p.x > 0 else bw("hand_r"); elbow = bw("lowerarm_l") if p.x > 0 else bw("lowerarm_r")
        a = elbow - hand; t = (p - hand).dot(a) / a.length_squared
        return .9 * ss(.95, .6, t) * ss(-.6, -.2, t) if (p - (hand + a * max(0, min(1, t)))).length < .08 else 0.0
    T = blur(raster(body, sun, S), 10)[:, :, None]
    px[:, :, :3] *= 1 - T * np.array([.12, .17, .22])
    skin_img = new_image("mikon_skin", px)
    if os.environ.get("DUMP"): skin_img.filepath_raw = os.environ["DUMP"]; skin_img.file_format = "PNG"; skin_img.save()
    del px, M, T, grain, d

# plain materials the glTF exporter carries over exactly: an image, a roughness
def material(name, img, rough=.6, alpha=False, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = spec
    return m
hair_img = recolor(image(asset("hair", C["hair"], C["hair"] + "_diffuse.png")), C["hair_rgb"], C["hair_gain"])
if WHO == "mikon":
    # short black curls, thinning on top: the crown of the hair cap let through to the scalp
    crown = bw("head") + mathutils.Vector((0, .01, .17))
    hp = pixels(hair_img).copy(); H = hp.shape[0]
    top = max((hair.matrix_world @ v.co).z for v in hair.data.vertices)
    thin_crown = lambda p: float(ss(top - .07, top - .015, p.z) * ss(.075, .03, abs(p.x)) * ss(.09, .02, abs(p.y - crown.y)))
    Mh = blur(raster(hair, thin_crown, H), 4)
    # and the cap's long sideburns trimmed at the top of the ear (they hung over his cheeks as dark sheets)
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]; ez = sum(p.z for p in ev) / len(ev)
    trim = lambda p: float(ss(ez + .005, ez - .02, p.z) * ss(bw("head").y + .04, bw("head").y, p.y))
    Mt = blur(raster(hair, trim, H), 3); hp[:, :, 3] *= 1 - Mt
    rng = np.random.default_rng(3); hp[:, :, 3] *= 1 - .8 * Mh * (.6 + .4 * rng.random((H, H)))
    hair_img = new_image("mikon_hair", hp)
eye_img = image(asset("eyes/materials/%s_eye.png" % C["eyes"]))
if WHO == "mikon":
    # warm dark brown eyes (the stock "brown" iris is nearly red): the iris's own pattern, recoloured
    ep = pixels(eye_img).copy(); rgb = ep[:, :, :3]; mx = rgb.max(2); mn = rgb.min(2); sat = (mx - mn) / (mx + 1e-4)
    iris = (sat > .45)[:, :, None]; lum = (rgb @ np.array([.2126, .7152, .0722]))[:, :, None]
    ep[:, :, :3] = np.where(iris, np.clip(lum * np.array([2.1, 1.25, .7]), 0, 1), rgb)
    eye_img = new_image("mikon_eyes", ep)
mats = {
    "body": material("skin_body", skin_img, .5),
    "eyes": material("eyes", eye_img, .15),
    "eyebrows": material("brows", recolor(image(asset("eyebrows", C["eyebrows"], C["eyebrows"] + ".png")), C["brow_rgb"]), .7, True),
    "eyelashes": material("lashes", recolor(image(asset("eyelashes", C["eyelashes"], C["eyelashes"] + ".png")), C["lash_rgb"]), .7, True),
    "teeth": material("teeth", image(asset("teeth/teeth_base/teeth.png")), .3),
    "tongue": material("tongue", image(asset("tongue/tongue01/tongue01_diffuse.png")), .4),
    # (hair that is not glossy: soft, with only a low sheen)
    "hair": material("hair", hair_img, .62, True, .35),
}
for m in meshes:
    n = m.name.lower()
    key = "body" if m == body else next((k for k, t in [("hair", C["hair"]), ("eyebrows", "eyebrow"), ("eyelashes", "eyelash"), ("eyes", "low-poly"), ("teeth", "teeth"), ("tongue", "tongue")] if t in n), None)
    print("MAT", m.name, key)
    if key:
        m.data.materials.clear(); m.data.materials.append(mats[key])
    m.name = C["prefix"] + (key or m.name)

# ---------- fewer triangles where nobody looks closely ----------
# The trunk, arms and legs are thinned by collapsing edges (the shape, the texture seams and the skin weights kept);
# the head, neck and hands are kept whole, so the face moves as built and the fingers stay round. The face's shape keys
# are then carried onto the thinned mesh from the original: each new vertex takes them from the point it sits on.
def thin(obj, passes):
    # passes: [(keep(vertex, {bone: weight}) -> 0..1, ratio for what is not kept), ...], applied in turn
    ref = obj.copy(); ref.data = obj.data.copy(); bpy.context.scene.collection.objects.link(ref)
    keys = ref.data.shape_keys; names = [k.name for k in keys.key_blocks] if keys else []
    rest = np.array([v.co[:] for v in ref.data.vertices])
    K = {n: np.array([d.co[:] for d in keys.key_blocks[n].data]) for n in names[1:]}
    obj.shape_key_clear()
    for keep, ratio in passes:
        g = obj.vertex_groups.new(name="keep_detail")
        gi = {vg.index: vg.name for vg in obj.vertex_groups}
        kw = []
        for v in obj.data.vertices:
            w = keep(obj.matrix_world @ v.co, {gi.get(e.group, ""): e.weight for e in v.groups}); kw.append(w)
            g.add([v.index], min(1.0, w), "REPLACE")
        # (the kept part keeps its faces and the decimator takes all of the cut from the rest: so ask for the rest's ratio
        # of the rest, plus all of the kept part, or it collapses the rest to almost nothing)
        obj.data.calc_loop_triangles()
        P = sum(1 for t in obj.data.loop_triangles if max(kw[i] for i in t.vertices) > .5); U = len(obj.data.loop_triangles) - P
        d = obj.modifiers.new("thin", "DECIMATE"); d.decimate_type = "COLLAPSE"; d.ratio = (P + ratio * U) / (P + U)
        print("THIN keep", P, "thin", U, "ratio", round(d.ratio, 3))
        if P: d.vertex_group = g.name; d.invert_vertex_group = True; d.vertex_group_factor = 1.0
        bpy.context.view_layer.objects.active = obj; bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
        mods = [m for m in obj.modifiers if m.name != "thin"]
        for m in mods: m.show_viewport = False
        bpy.ops.object.modifier_apply(modifier="thin")
        for m in mods: m.show_viewport = True
        obj.vertex_groups.remove(obj.vertex_groups["keep_detail"])
    if names:
        ref.data.calc_loop_triangles(); tri = np.array([t.vertices[:] for t in ref.data.loop_triangles], dtype=int)
        tb = BVHTree.FromPolygons([tuple(r) for r in rest], [tuple(t) for t in tri])
        obj.shape_key_add(name=names[0])
        new = [obj.shape_key_add(name=n, from_mix=False) for n in names[1:]]
        U = mathutils.Vector((1, 0, 0)), mathutils.Vector((0, 1, 0)), mathutils.Vector((0, 0, 1))
        for i, v in enumerate(obj.data.vertices):
            loc, nrm, fi, dist = tb.find_nearest(v.co)
            a, b, c = tri[fi]; A, B, Cc = (mathutils.Vector(rest[j]) for j in (a, b, c))
            bary = mathutils.geometry.barycentric_transform(loc, A, B, Cc, *U)
            for kb, n in zip(new, names[1:]):
                off = (K[n][a] - rest[a]) * bary[0] + (K[n][b] - rest[b]) * bary[1] + (K[n][c] - rest[c]) * bary[2]
                kb.data[i].co = v.co + mathutils.Vector(off)
        for kb in new: kb.value = 0
    bpy.data.objects.remove(ref, do_unlink=True)
body.data.calc_loop_triangles(); t0 = len(body.data.loop_triangles)
hy = bw("head").y; eyes_c = [eyes.matrix_world @ v.co for v in eyes.data.vertices]; eye_z = sum(p.z for p in eyes_c) / len(eyes_c)
FING = ("thumb_", "index_", "middle_", "ring_", "pinky_")
face = lambda p, g: g.get("head", 0) * ss(hy + .03, hy - .01, p.y)  # (the face from the ears forward; the back of the skull is under the hair)
core = lambda p, g: face(p, g) * ss(.13, .09, ((p.x / 1.6) ** 2 + ((p.z - eye_z + .035) / 1.0) ** 2) ** .5 * 1.6)  # eyes, nose, mouth
fingers = lambda g: sum(x for n, x in g.items() if n.startswith(FING))
arms = lambda g: sum(x for n, x in g.items() if n.startswith(("upperarm_", "lowerarm_", "hand_")))
thin(body, [
    # the trunk and legs (under the clothes) to a third; the face, hands and arms kept for now
    (lambda p, g: min(1, 1.5 * max(face(p, g), fingers(g), arms(g))), float(os.environ.get("THIN", C.get("thin", .35)))),
    # then the face round the features, the palms and the arms a little, the features and fingertips kept whole
    (lambda p, g: min(1, 1.5 * core(p, g)), .55)])
body.data.calc_loop_triangles(); print("THIN body", t0, "->", len(body.data.loop_triangles), "triangles")
teeth = next(m for m in meshes if "teeth" in m.name)  # (the stock teeth are 7,000 triangles, for a mouth seen only when it opens)
thin(teeth, [(lambda p, g: 0, .1)])
if C.get("hair_keep", 1) < 1: thin(hair, [(lambda p, g: 0, C["hair_keep"])])  # (within the budget; the strands keep their texture)

# to the exact height in metres
bpy.context.view_layer.update()
zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]; z0 = min(zs)
k = C["height"] / (max(zs) - z0)  # (shorter legs leave the feet off the ground: stood back on it)
print("SCALE", k, "ground", round(z0, 4))
bpy.ops.object.select_all(action="DESELECT")
for o in [rig] + meshes: o.select_set(True)
bpy.context.view_layer.objects.active = rig
rig.scale = (k, k, k); rig.location.z -= z0 * k
bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
tris = 0
for m in meshes: m.data.calc_loop_triangles(); tris += len(m.data.loop_triangles); print("TRIS", m.name, len(m.data.loop_triangles))
print("TRIS total", tris)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for m in meshes: m.select_set(True)
bpy.context.view_layer.objects.active = rig
# ready for the web as it is written (no packing step): each texture at the size it is seen at (the skin at 2048, the
# hair at 1024, the eyes and mouth smaller), WebP; the face's shapes stored sparse (only the vertices each one moves)
SIZE = {"skin_body": 2048, "hair": 1024, "eyes": 512, "brows": 256, "lashes": 256, "teeth": 256, "tongue": 128}
for mt in bpy.data.materials:
    if mt.name not in SIZE or not mt.node_tree: continue
    for nd in mt.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image and max(nd.image.size) > SIZE[mt.name]:
            img = nd.image.copy(); img.scale(SIZE[mt.name], SIZE[mt.name]); img.pack(); nd.image = img
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_skins=True, export_morph=True, export_morph_normal=False,
                          export_animations=False, export_yup=True, export_apply=False, export_image_format="WEBP", export_image_quality=86,
                          export_try_sparse_sk=True)
print("EXPORTED", out, os.path.getsize(out))
