# Sew a main character's clothes from the flat panels of their model sheet (docs/model-sheets.md), drop them on the
# body, and bind them to its skeleton: a studio cloth pass in one Blender run.
#
#   Blender -b --python sew.py -- <who> <body.glb> <pose.json> <out.blend> [preview-prefix] [--dry]
#     who        thea or mikon (the garments, sizes, pins and fabric settings below come from the sheet)
#     body.glb   the bare body (make_body.py)
#     pose.json  the seated pose, as the game plays it: bone matrices at rest and seated, read from the look-dev page
#     --dry      build and place the panels and pins, render the preview, but don't simulate
#
# How a garment is made. Each panel is cut at the sheet's size and wrapped round the body as it would be held up before
# dressing: the panels already joined along their sewn seams, as a loose tube (or a sheet over the head), every edge
# the length it has in the flat cloth, so the simulation starts from the true pattern. The pinned points (brooches,
# belt, crown) are then carried to their places on the body over the first second, and the cloth falls under gravity
# against the body, the floor and the layer beneath it. Frames, one bake per garment:
#      1-30   the pins are carried to the body;  30-110  it settles standing (the standing garment is taken at 110)
#   115-165   the body sits down, as the game's seated clip has it;  165-240  it settles seated (taken at 240)
# Then each garment is cleaned up (pushed clear of the skin, smoothed a little, thinned to the triangle budget), takes
# its skin weights from the nearest point of the body's surface (the hem hung more from the pelvis than the legs), and
# the seated one is carried back to the rest pose through those weights, so both bind to the same skeleton.
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("stand=")]
DRY = "--dry" in argv; argv = [a for a in argv if a != "--dry"]
# --reuse name=file.pc2: a garment already baked (its every frame, written by an earlier run) is played back from the
# file as a collider instead of being simulated again
REUSE = {}
while "--reuse" in argv:
    i = argv.index("--reuse"); n, f = argv[i + 1].split("=", 1); REUSE[n] = f; del argv[i:i + 2]
# --keep name=earlier_sim.blend: keep a garment as an earlier run settled it (standing and seated), not simulated again
KEEP = {}
while "--keep" in argv:
    i = argv.index("--keep"); n, f = argv[i + 1].split("=", 1); KEEP[n] = f; del argv[i:i + 2]
# --pin: Thea in the cut of the costumes-board pin 641481540722610931 (thea_pin below) instead of the model sheet's
# --stand-only: settle standing and stop (no sitting down), for a first look at the shape
PIN = "--pin" in argv; STAND_ONLY = "--stand-only" in argv; argv = [a for a in argv if a not in ("--pin", "--stand-only")]
# PREVIEW_Q=1: a coarse, quick simulation (bigger cloth squares, fewer steps), to judge the shape before a full bake
PQ = os.environ.get("PREVIEW_Q") == "1"
WHO, SRC, POSE, OUT = argv[:4]
PREVIEW = argv[4] if len(argv) > 4 else None
F_PLACE, F_STAND, F_SIT0, F_SIT1, F_END = 30, 110, 115, 165, 240
if STAND_ONLY: F_END = F_STAND
F_VEIL = 40  # (the veil starts once the gown under it has come in to the body)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(sc.objects):
    if o.type == "MESH" and o.parent is None: bpy.data.objects.remove(o)  # (an importer helper shape)
arm = next(o for o in sc.objects if o.type == "ARMATURE")
body = next(o for o in sc.objects if o.type == "MESH" and o.name.endswith("_body"))
hair = next((o for o in sc.objects if o.type == "MESH" and o.name.endswith("_hair")), None)
for o in [o for o in sc.objects if o.type == "MESH" and o not in (body, hair)]: bpy.data.objects.remove(o)
if body.data.shape_keys: body.shape_key_clear()
if hair and hair.data.shape_keys: hair.shape_key_clear()
def ss(e0, e1, x): t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def W(n): return arm.matrix_world @ arm.data.bones[n].head_local
def T(n): return arm.matrix_world @ arm.data.bones[n].tail_local
log = lambda *a: print("SEW", *a, flush=True)

# ---------- the seated pose, from the game ----------
# The look-dev page gave each bone's world matrix (three.js, y up) at rest and seated. The change from one to the other,
# turned into Blender's axes (z up), is put on each pose bone, parents first.
pose = json.load(open(POSE))
MH = {"Bip01_Pelvis": "pelvis", "Bip01_Spine": "spine_01", "Bip01_Spine1": "spine_02", "Bip01_Spine2": "spine_03", "Bip01_Neck": "neck_01", "Bip01_Head": "head"}
for s, S in (("l", "L"), ("r", "R")):
    MH.update({f"Bip01_{S}_Clavicle": f"clavicle_{s}", f"Bip01_{S}_UpperArm": f"upperarm_{s}", f"Bip01_{S}_Forearm": f"lowerarm_{s}", f"Bip01_{S}_Hand": f"hand_{s}",
               f"Bip01_{S}_Thigh": f"thigh_{s}", f"Bip01_{S}_Calf": f"calf_{s}", f"Bip01_{S}_Foot": f"foot_{s}", f"Bip01_{S}_Toe0": f"ball_{s}"})
    for f in ("thumb", "index", "middle", "ring", "pinky"):
        for i in (1, 2, 3): MH[f"DEF-{f.capitalize()}{i}{S}"] = f"{f}_0{i}_{s}"
CONV = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # three (x, y up, z front) -> Blender (x, -z, y)
SITKEY = next(k for k in pose["poses"] if k.startswith("sittable")) if any(k.startswith("sittable") for k in pose["poses"]) else next(iter(pose["poses"]))
def m4(a): return Matrix([a[0:4], a[4:8], a[8:12], a[12:16]]).transposed()  # (three stores matrices column by column)
# The standing garment settles with the body as the game most often shows it standing (its idle, arms down), not in
# the rest pose with the arms out: a sleeve that settled hanging under an arm held out stood off like a cape once the
# arm came down. --stand <clip:t> names that pose (from the same file); without it the rest pose is used.
STANDKEY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("stand=")), None)
def deltas(key):
    D = {}
    for tn, rest in pose["rest"].items():
        bn = MH.get(tn, tn)
        if bn in arm.data.bones: D[bn] = CONV @ (m4(pose["poses"][key][tn]) @ m4(rest).inverted()) @ CONV.inverted()
    return D
DELTA = deltas(SITKEY); STAND = deltas(STANDKEY) if STANDKEY else {}
for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
def order(b): return [b] + [x for c in b.children for x in order(c)]
BONES = [x for r in arm.data.bones if r.parent is None for x in order(r)]
def set_pose(t, A=None, B=None):
    # from pose A (None: rest) to pose B (None: seated) by t: each bone's change slerped (parents first, so each child is
    # set in its parent's new frame)
    B = DELTA if B is None else B
    for b in BONES:
        pb = arm.pose.bones[b.name]
        if b.name not in B: continue
        la, ra, _ = (A[b.name] if A and b.name in A else Matrix.Identity(4)).decompose(); lb, rb, _ = B[b.name].decompose()
        Dt = Matrix.Translation(la.lerp(lb, t)) @ ra.slerp(rb, t).to_matrix().to_4x4()
        pb.matrix = arm.matrix_world.inverted() @ Dt @ arm.matrix_world @ b.matrix_local
        bpy.context.view_layer.update()
set_pose(0)
arm.animation_data_create(); arm.animation_data.action = bpy.data.actions.new("sit")
def key_pose(frame, t, A=None, B=None):
    set_pose(t, A, B)
    for pb in arm.pose.bones:
        pb.keyframe_insert("location", frame=frame); pb.keyframe_insert("rotation_quaternion", frame=frame)
for k in range(7): key_pose(F_SIT0 + (F_SIT1 - F_SIT0) * k / 6, ss(0, 1, k / 6), STAND or None)  # (eased in and out)
key_pose(1, 0)
if STAND:  # (the arms brought down once the pins are on: frames 34 to 64)
    for k in range(7): key_pose(34 + 30 * k / 6, ss(0, 1, k / 6), None, STAND)
    log("standing pose", STANDKEY)
sc.frame_set(1)
log("pose", SITKEY, "pelvis seated", tuple(round(x, 3) for x in (CONV @ m4(pose["poses"][SITKEY]["Bip01_Pelvis"]) @ CONV.inverted()).translation))

# ---------- the body as a collider, and the floor ----------
dg = bpy.context.evaluated_depsgraph_get()
BODY_BVH = BVHTree.FromObject(body.evaluated_get(dg), dg)
def collider(src, ratio, outer, inner, friction):
    o = src.copy(); o.data = src.data.copy(); o.name = src.name + "_col"; sc.collection.objects.link(o)
    for m in list(o.modifiers):
        if m.type != "ARMATURE": o.modifiers.remove(m)
    am = o.modifiers[0]; am.show_viewport = False
    d = o.modifiers.new("dec", "DECIMATE"); d.ratio = ratio
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="dec"); am.show_viewport = True
    o.modifiers.new("col", "COLLISION"); o.collision.thickness_outer = outer; o.collision.thickness_inner = inner; o.collision.cloth_friction = friction
    o.hide_render = True
    return o
body_col = collider(body, .6, .004, .006, 5)
hair_col = collider(hair, 1, .004, .002, 3) if hair else None
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); floor = bpy.context.object; floor.name = "floor"
floor.modifiers.new("col", "COLLISION"); floor.collision.thickness_outer = .004; floor.collision.cloth_friction = 20; floor.hide_render = True
# (the floor rises into place over the first frames: a hem cut to pool on the floor starts below it, and is set down)
floor.location.z = -.2; floor.keyframe_insert("location", frame=1); floor.location.z = 0; floor.keyframe_insert("location", frame=26)

# ---------- measuring the body ----------
CY = W("spine_02").y
def contour(z, n=180, x0=0.0):
    # the torso's outline at height z: rays from inside out meet the torso before any arm
    pts = []
    for k in range(n):
        a = k / n * math.tau; d = Vector((math.cos(a), math.sin(a), 0))
        hit = BODY_BVH.ray_cast(Vector((x0, CY, z)), d, .6)
        pts.append(hit[0] if hit[0] is not None else Vector((x0, CY, z)) + d * .12)
    return pts
def perimeter(pts): return sum((pts[i] - pts[i - 1]).length for i in range(len(pts)))
def surface_above(p, up, reach=.1):
    # the body's outer surface over a point inside it, looking down along -up (the top of the shoulder, the top of the arm)
    hit = BODY_BVH.ray_cast(p + up * reach, -up, reach * 2)
    return hit[0] if hit[0] is not None else p
def nearest_body(p):
    loc, nrm, fi, d = BODY_BVH.find_nearest(p); return loc, nrm
def front_profile():
    # how far the front stands out at each height, at the breasts' line: the bust point and the fold under it
    prof = []
    for k in range(60):
        z = W("spine_02").z + k * .006
        ys = [BODY_BVH.ray_cast(Vector((x, CY, z)), Vector((0, -1, 0)), .5)[0] for x in (-.085, -.07, .07, .085)]
        prof.append((z, min(p.y for p in ys if p is not None)))
    apex = min(prof, key=lambda t: t[1])
    below = [t for t in prof if apex[0] - .09 < t[0] < apex[0] - .02]  # (the fold under the breast, not the waist below it)
    fold = max(below, key=lambda t: t[1]) if below else apex
    return apex, fold, prof

# ---------- cloth helpers ----------
def grid_object(name, verts, faces, uvs):
    # uvs: per vertex, or per face corner (a list per face), where a seam joins panels cut apart in the flat
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for fi, poly in enumerate(me.polygons):
        for k, li in enumerate(poly.loop_indices):
            uvl.data[li].uv = uvs[fi][k] if isinstance(uvs[fi], list) else uvs[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def weights_from_body(points, bvh_obj=None, bvh=None):
    # each point takes the skin's weights at the nearest point of the body's surface (that triangle's corners, by area)
    me = (bvh_obj or body).data
    bvh = bvh or BODY_BVH
    names = {g.index: g.name for g in body.vertex_groups}
    vw = [{names[e.group]: e.weight for e in v.groups if e.group in names} for v in body.data.vertices]
    me.calc_loop_triangles()
    polys = body.data.polygons
    out = []
    for p in points:
        loc, nrm, fi, d = bvh.find_nearest(p)
        poly = polys[fi]; vs = [body.data.vertices[i].co for i in poly.vertices] if bvh_obj is None else [bvh_obj.data.vertices[i].co for i in poly.vertices]
        ws = [1 / ((loc - v).length + 1e-4) for v in vs]; tot = sum(ws); acc = {}
        for i, w in zip(poly.vertices, ws):
            for k, x in vw[i].items(): acc[k] = acc.get(k, 0) + x * w / tot
        out.append(acc)
    return out
def normalize(acc, keep=4):
    top = sorted(acc.items(), key=lambda kv: -kv[1])[:keep]; t = sum(x for _, x in top) or 1
    return {k: x / t for k, x in top if x / t > .01}
def set_weights(o, W_):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    for n in sorted({k for d in W_ for k in d}): o.vertex_groups.new(name=n)
    for i, d in enumerate(W_):
        for k, x in d.items(): o.vertex_groups[k].add([i], x, "REPLACE")
def cloth_on(o, pinned, goals, fabric, weights=None, start=1):
    # pinned vertices: carried from where they start to their goals (a shape key, keyed in over the first frames), and
    # from there moved by the skeleton (an armature deform before the cloth), so they sit down with the body
    o.shape_key_add(name="start")
    key = o.shape_key_add(name="placed")
    for i, g in goals.items(): key.data[i].co = g
    key.value = 0; key.keyframe_insert("value", frame=start); key.value = 1; key.keyframe_insert("value", frame=start + F_PLACE - 1)
    pin = o.vertex_groups.new(name="pin")
    for i in pinned: pin.add([i], 1.0, "REPLACE")
    if weights:
        for n in sorted({k for d in weights for k in d}):
            if n not in o.vertex_groups: o.vertex_groups.new(name=n)
        for i, d in enumerate(weights):
            for k, x in d.items(): o.vertex_groups[k].add([i], x, "REPLACE")
    o.parent = arm
    am = o.modifiers.new("arm", "ARMATURE"); am.object = arm
    cl = o.modifiers.new("cloth", "CLOTH"); st = cl.settings; cs = cl.collision_settings
    for k, v in fabric.get("settings", {}).items(): setattr(st, k, v)
    for k, v in fabric.get("collision", {}).items(): setattr(cs, k, v)
    st.vertex_group_mass = "pin"; st.pin_stiffness = 1
    cl.point_cache.frame_start = start; cl.point_cache.frame_end = F_END
    return cl
def snapshot(o, frame, name):
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    s = bpy.data.objects.new(name, me); sc.collection.objects.link(s); return s
def bake(objs, label):
    # step the frames once (a bake held in memory); the cloth of every object not in objs is turned off meanwhile
    t0 = time.time()
    for f in range(1, F_END + 1):
        sc.frame_set(f)
        if f % 20 == 0: log(label, "frame", f, "%.0f s" % (time.time() - t0))
    log(label, "baked in %.0f s" % (time.time() - t0))

# ---------- after the simulation ----------
def posed_body_bvh(frame):
    sc.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev); me.transform(body.matrix_world)
    tmp = bpy.data.objects.new("posed", me); sc.collection.objects.link(tmp)
    return tmp, BVHTree.FromObject(tmp, bpy.context.evaluated_depsgraph_get())
def clear_of(o, bvh, gap, keep=()):
    # cloth pushed out of the skin, to at least gap in front of it along the skin's normal
    n = 0
    for v in o.data.vertices:
        if v.index in keep: continue
        loc, nrm, fi, d = bvh.find_nearest(v.co)
        if loc is None or d > .05: continue
        s = (v.co - loc).dot(nrm)
        if s < gap: v.co = v.co + nrm * (gap - s); n += 1
    return n
def smooth(o, k=.3, it=2, fixed=()):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for _ in range(it):
        new = {}
        for v in bm.verts:
            if v.index in fixed or v.is_boundary: continue
            nb = [e.other_vert(v).co for e in v.link_edges]
            if nb: new[v] = v.co * (1 - k) + sum(nb, Vector()) / len(nb) * k
        for v, c in new.items(): v.co = c
    bm.to_mesh(o.data); bm.free()
def thin_cloth(o, ratio):
    if ratio >= 1: return
    d = o.modifiers.new("thin", "DECIMATE"); d.ratio = ratio; d.use_symmetry = False
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="thin")
def bind(o, posed_obj=None, posed_bvh=None, hang=None):
    # weights from the nearest skin (posed, for a seated garment), smoothed across the cloth, the hang rule applied
    pts = [v.co.copy() for v in o.data.vertices]
    Wt = weights_from_body(pts, posed_obj, posed_bvh) if posed_obj else weights_from_body(pts)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; bm.free()
    for _ in range(4):
        new = []
        for i, d in enumerate(Wt):
            acc = {k: x * .5 for k, x in d.items()}
            for j in nb[i]:
                for k, x in Wt[j].items(): acc[k] = acc.get(k, 0) + x * .5 / max(1, len(nb[i]))
            new.append(acc)
        Wt = new
    if hang: Wt = [hang(pts[i], d) for i, d in enumerate(Wt)]
    Wt = [normalize(d) for d in Wt]
    set_weights(o, Wt)
    return Wt
def unpose(o, Wt, frame):
    # a garment settled on the seated body, carried back to the rest pose through its own weights (inverse skinning)
    sc.frame_set(frame); bpy.context.view_layer.update()
    S = {pb.name: arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted() for pb in arm.pose.bones}
    for v, d in zip(o.data.vertices, Wt):
        M = Matrix(((0, 0, 0, 0),) * 4)
        for k, x in d.items(): M = M + S[k] * x
        v.co = M.inverted_safe() @ v.co
def finish(o, name, uvscale=None):
    o.name = name; o.data.name = name
    for p in o.data.polygons: p.use_smooth = True
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
    am = o.modifiers.new("Armature", "ARMATURE"); am.object = arm
    mat = bpy.data.materials.new(name); o.data.materials.clear(); o.data.materials.append(mat)
    o.data.calc_loop_triangles(); log("GARMENT", name, len(o.data.vertices), "verts", len(o.data.loop_triangles), "tris")
    return o
def press(o, path, width, depth_fn):
    # cloth under a strap: drawn in to lie just beneath it, fading out over a few centimetres either side
    for v in o.data.vertices:
        best = None
        for a, b in zip(path[:-1], path[1:]):
            ab = b - a; t = max(0, min(1, (v.co - a).dot(ab) / ab.length_squared)); q = a + ab * t; d = (v.co - q).length
            if best is None or d < best[0]: best = (d, q)
        d, q = best
        w = ss(width * 3, width * .6, d)
        if w <= 0: continue
        loc, nrm = nearest_body(v.co); s = (v.co - loc).dot(nrm); want = depth_fn(q)
        if s > want: v.co = v.co - nrm * (s - want) * w

# ---------- Thea: the Ionic chiton, the veil, the straps and belt, the gauntlet sleeves ----------
def thea():
    SHOULDER_TOP = W("clavicle_l").z + .065
    apex, fold, prof = front_profile()
    belt_z = apex[0] - .065  # (the fold under the breast, about 6 cm below the bust point on her build)
    shoulder_pt = surface_above(W("upperarm_l"), Vector((0, 0, 1)), .1).z
    log("landmarks: bust point", round(apex[0], 3), "under the bust", round(belt_z, 3), "shoulder top", round(SHOULDER_TOP, 3))
    E = .025                                   # cloth edge length (m): fine enough for the silk's folds, within the budget
    # each panel 120 x 150 cm: the sheet's 105, cut 15 cm wider so the open sleeves are long enough to hang to the forearm
    # as the approved image shows them (at 105 they made short swags that crumpled on the shoulder)
    PW, PL = 1.20, 1.50
    NU = int(round(PW / E)); NV = int(round(PL / E))
    BELT_ROW = int(round((shoulder_pt - belt_z + .13) / E))  # the shoulder to the belt on her (16 cm on the sheet), plus 13 cm to blouse
    ARMHOLE = int(round(.22 / E))              # side seams open 22 cm from the top
    # the tube it starts as: an ellipse 210 cm round, narrow across (the arms pass out through the armholes above
    # the seams) and deep front to back; the top edge just above the shoulders
    RX = .20; ry = .2
    for _ in range(60):
        P = math.pi * (3 * (RX + ry) - math.sqrt((3 * RX + ry) * (RX + 3 * ry))); ry += (2 * PW - P) / 6.3
    fine = [(RX * math.cos(-a), CY + ry * math.sin(-a)) for a in np.linspace(0, math.tau, 4001)]
    cum = [0.0]
    for i in range(1, len(fine)): cum.append(cum[-1] + math.dist(fine[i], fine[i - 1]))
    cum = np.array(cum) * (2 * PW / cum[-1])
    def ring_at(s):  # a point on the ellipse s metres round from her left side, going by the front
        s %= 2 * PW; i = int(np.searchsorted(cum, s)); i = max(1, min(i, len(cum) - 1)); t = (s - cum[i - 1]) / (cum[i] - cum[i - 1] + 1e-9)
        return fine[i - 1][0] + (fine[i][0] - fine[i - 1][0]) * t, fine[i - 1][1] + (fine[i][1] - fine[i - 1][1]) * t
    z_top = SHOULDER_TOP + .03
    verts, uvs, index = [], [], {}
    # front panel: cloth x from +52.5 (her left seam) to -52.5 (right seam); back panel the other way round. The seam
    # columns are shared below the armholes and separate (two edges) above.
    def vid(panel, i, j):
        if j > ARMHOLE:
            if panel == 1 and i == 0: return vid(0, NU, j)       # back's first column is front's last (right seam)
            if panel == 1 and i == NU: return vid(0, 0, j)       # back's last column is front's first (left seam)
        key = (panel, i, j)
        if key not in index:
            s = panel * PW + i * E
            x, y = ring_at(s)
            if j <= ARMHOLE and i in (0, NU):  # (the two edges of an armhole a few millimetres apart)
                x, y = ring_at(s + (.004 if i == 0 else -.004))
            index[key] = len(verts); verts.append((x, y, z_top - j * E))
            u = (PW / 2 - i * E) if panel == 0 else (-PW / 2 + i * E)  # cloth x, metres from the panel's centre (+ is her left)
            uvs.append((panel * PW + i * E, 1 - j * E / PL))
        return index[key]
    # the neckline cut into the panels before sewing: a deep V in front, to between the breasts, and deeper behind,
    # to the belt, so the back is bare between the crossed straps (as the approved sheet shows it)
    VD = {0: z_top - (apex[0] + .035), 1: z_top - (belt_z + .035)}
    def in_v(panel, i, j):
        u = abs((i + .5) * E - PW / 2); return (j + .5) * E < VD[panel] * (1 - u / .14)
    faces, fuv = [], []
    for panel in (0, 1):
        for j in range(NV):
            for i in range(NU):
                if in_v(panel, i, j): continue
                c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                faces.append(tuple(vid(panel, a, b) for a, b in c)); fuv.append([(panel * PW + a * E, 1 - b * E / PL) for a, b in c])
    used = sorted({v for f in faces for v in f}); remap = {o: n for n, o in enumerate(used)}
    verts = [verts[o] for o in used]; faces = [tuple(remap[v] for v in f) for f in faces]
    for k in list(index):
        if index[k] in remap: index[k] = remap[index[k]]
        else: del index[k]
    ch = grid_object("chiton", verts, faces, fuv)
    # the pins along the top edge, front to back: 14, 22, 30, 38, 46 cm from the neck's centre on each side, at the
    # neck edge, mid-shoulder, shoulder point, upper arm and above the elbow; the cloth between them hangs in swags
    guide = []
    for side in (1, -1):
        s = "l" if side > 0 else "r"
        n0, sh, el = W("neck_01"), W("upperarm_" + s), W("lowerarm_" + s)
        line = [Vector((0, CY, SHOULDER_TOP - .02))]
        for k in range(1, 41): line.append(Vector((side * k / 40 * sh.x, CY + (sh.y - CY) * k / 40, SHOULDER_TOP - .02 + (sh.z - SHOULDER_TOP + .02) * k / 40)))
        for k in range(1, 41): line.append(sh.lerp(el, k / 40))
        surf, along = [], []
        for p in line:
            a = (el - sh).normalized()
            up = Vector((0, 0, 1)) if abs(p.x) <= abs(sh.x) else (Vector((0, 0, 1)) - a * a.z).normalized()
            q = surface_above(p, up, .08)
            if surf: along.append(along[-1] + (q - surf[-1]).length)
            else: along.append(0.0)
            surf.append(q)
        neck_r = max(abs(p.x) for p in contour(W("neck_01").z + .04, 48, 0))
        d0 = next(a for a, q in zip(along, surf) if abs(q.x) >= neck_r + .008)
        guide.append((side, surf, along, d0))
    goals, pinned = {}, set()
    def on_guide(surf, along, d):
        for k in range(1, len(along)):
            if along[k] >= d: t = (d - along[k - 1]) / (along[k] - along[k - 1] + 1e-9); return surf[k - 1].lerp(surf[k], t)
        return surf[-1]
    for side, surf, along, d0 in guide:
        for c in (.14, .22, .30, .38, .46):
            p = on_guide(surf, along, d0 + .85 * (c - .14))  # (15% slack between pins: the little swags of the sleeve)
            loc, nrm = nearest_body(p); g = loc + nrm * .005
            for panel in (0, 1):
                i = int(round((PW / 2 - side * c) / E)) if panel == 0 else int(round((PW / 2 + side * c) / E))
                k = index[(panel, i, 0)]; goals[k] = g; pinned.add(k)
    # the bottom of each V caught to her: in front between the breasts, behind on the spine just above the belt
    for panel, z, d in ((0, apex[0] + .035, Vector((0, 1, 0))), (1, belt_z + .035, Vector((0, -1, 0)))):
        q = BODY_BVH.ray_cast(Vector((0, CY, z)) - d * .4, d, .8)[0]
        k = index.get((panel, NU // 2, int(round(VD[panel] / E))))
        if q is not None and k is not None:
            loc, nrm = nearest_body(q); goals[k] = loc + nrm * .005; pinned.add(k)
            log("neckline", "front" if panel == 0 else "back", "V to", round(z, 3))
    # the belt under the bust: that row of cloth gathered round the body, in pleats as deep as the 210 cm must fold
    # to go round it, every point held
    ring = contour(belt_z, 720)
    L = perimeter(ring); n = 2 * NU; h = L / n; depth = math.sqrt(max(0, E * E - h * h))
    cum_r = [0.0]
    for i in range(1, len(ring) + 1): cum_r.append(cum_r[-1] + (ring[i % len(ring)] - ring[i - 1]).length)
    def ring_pt(s):
        s %= L; i = int(np.searchsorted(cum_r, s)); i = max(1, min(i, len(ring))); t = (s - cum_r[i - 1]) / (cum_r[i] - cum_r[i - 1] + 1e-9)
        return ring[i - 1].lerp(ring[i % len(ring)], t)
    # where the ellipse's s=0 (her left side) falls on the body's outline: the point straight out to her left
    s_left = min(range(len(ring)), key=lambda i: (ring[i] - Vector((1, CY, belt_z))).length)
    s0 = cum_r[s_left]
    for panel in (0, 1):
        for i in range(NU + 1):
            k = index.get((panel, i, BELT_ROW))
            if k is None or k in goals: continue
            m = panel * NU + i
            p = ring_pt(s0 - m * h)  # (round by the front: decreasing angle, as the ellipse was laid out)
            out = (p - Vector((0, CY, belt_z))); out.z = 0; out.normalize()
            goals[k] = p + out * (.003 + (depth if m % 2 else 0)); pinned.add(k)
    # the cross-straps hold the bodice to her: from the belt in front, crossing at the breastbone, over each shoulder
    # just outside the second pin, crossing between the shoulder blades, to the belt behind. Along each strap's line in
    # the flat pattern, a point every few centimetres is caught to the strap's path on the body (the pattern's line is
    # longer than the path, so the silk gathers under the strap, as it does under a real one)
    neck_z = W("neck_01").z
    def ray(o, d):
        hit = BODY_BVH.ray_cast(o, d, .8); return hit[0]
    front = lambda x, z: ray(Vector((x, CY - .4, z)), Vector((0, 1, 0)))
    back = lambda x, z: ray(Vector((x, CY + .4, z)), Vector((0, -1, 0)))
    shoulder = lambda x: ray(Vector((x, W("clavicle_l").y + .005, neck_z + .2)), Vector((0, 0, -1)))
    def resample(ctrl, n):
        d = [0.0]
        for a_, b_ in zip(ctrl[:-1], ctrl[1:]): d.append(d[-1] + (b_ - a_).length)
        out = []
        for k in range(n + 1):
            t = d[-1] * k / n; i = max(1, min(len(d) - 1, int(np.searchsorted(d, t)))); f = (t - d[i - 1]) / (d[i] - d[i - 1] + 1e-9)
            out.append(ctrl[i - 1].lerp(ctrl[i], f))
        return out
    straps = []
    for side in (1, -1):
        fr = [front(-side * .075, belt_z + .005), front(0, belt_z + .065), front(side * .085, apex[0] + .1), shoulder(side * .115)]
        bk = [shoulder(side * .115), back(side * .07, apex[0] + .07), back(0, belt_z + .12), back(-side * .07, belt_z + .005)]
        straps.append(fr + bk[1:])
        for panel, path in ((0, fr), (1, bk[::-1])):
            n = 8; pts = resample(path, n)
            for k, q in enumerate(pts[1:-1], 1):  # (the ends are the belt and the shoulder, held already)
                t = k / n
                u = -side * .075 + (side * .24 + side * .075) * t   # cloth x along the strap's line: from the belt to just outside the 22 cm pin
                srow = BELT_ROW * (1 - t)
                i = int(round((PW / 2 - u) / E)) if panel == 0 else int(round((PW / 2 + u) / E))
                kk = index.get((panel, i, int(round(srow))))
                if kk is None or kk in goals: continue
                loc, nrm = nearest_body(q); goals[kk] = loc + nrm * .006; pinned.add(kk)
    sc["sew_straps"] = [c for path in straps for p_ in path for c in p_[:]]
    log("chiton", len(verts), "verts; belt at", round(belt_z, 3), "round", round(L, 3), "pleat depth", round(depth, 3), "pins", len(pinned), "belt row", BELT_ROW)
    silk = {"settings": dict(quality=8, mass=.30, air_damping=1.5, tension_stiffness=8, compression_stiffness=8, shear_stiffness=5, bending_stiffness=.05,
                             tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
            "collision": dict(collision_quality=3, distance_min=.004, use_self_collision=True, self_distance_min=.004, self_friction=5, friction=8)}
    pw = weights_from_body([goals[k] for k in sorted(goals)]); gw = dict(zip(sorted(goals), pw))
    cloth_on(ch, pinned, goals, silk, [normalize(gw.get(i, {"spine_03": 1.0})) for i in range(len(verts))])
    ch.modifiers.new("col", "COLLISION"); ch.collision.thickness_outer = .003; ch.collision.thickness_inner = .002; ch.collision.cloth_friction = 2

    # the veil: 120 x 270 cm, its first 70 cm (the part drawn over her face in the procession) folded back over the
    # crown; held at the crown and at both temples, everything else falls over the head and down the back to a train
    EV = .03; VW, VL, FOLD = 1.40, 2.90, .70  # (the sheet's 120 x 270, made fuller and longer to pool in a train as the approved image does)
    head = W("head"); top = max(p.z for p in (hair.matrix_world @ v.co for v in hair.data.vertices)) if hair else head.z + .12
    hp = [hair.matrix_world @ v.co for v in hair.data.vertices]
    crown_pt = max(hp, key=lambda p: p.z)
    y_f = crown_pt.y - .01  # the fold, on the top of the head (the wreath goes over it); in front of it, the bob shows
    back_y = max(p.y for p in (body.matrix_world @ v.co for v in body.data.vertices)) + .25  # (clear of the skirt's start)
    z0 = top + .025
    NX = int(round(VW / EV)); NL = int(round(VL / EV))
    def veil_path(d, layer):
        # distance d along the veil from the fold: over the crown, back, down behind her to the floor, then along it
        R = .06 + layer * .015; zt = z0 + layer * .015
        flat = back_y - y_f - R
        if d < flat: return y_f + d, zt
        d -= flat
        if d < R * math.pi / 2: a = d / R; return y_f + flat + R * math.sin(a), zt - R * (1 - math.cos(a))
        d -= R * math.pi / 2
        down = zt - R - .03
        if d < down: return back_y + layer * .015, zt - R - d
        d -= down; return back_y + layer * .015 + d, .03 + layer * .015
    vverts, vuvs, vfaces = [], [], []
    for j in range(NL + 1):
        dd = j * EV
        if dd <= FOLD: y, z = veil_path(FOLD - dd, 1)   # the folded-back part, a layer above, its edge toward the back
        else: y, z = veil_path(dd - FOLD, 0)
        for i in range(NX + 1):
            vverts.append((-VW / 2 + i * EV, y, z)); vuvs.append((i * EV, 1 - dd / VL))
    for j in range(NL):
        for i in range(NX): vfaces.append((j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i))
    ve = grid_object("veil", vverts, vfaces, vuvs)
    fold_row = int(round(FOLD / EV))
    vgoals, vpinned = {}, set()
    hb = BVHTree.FromPolygons([tuple(p) for p in hp], [tuple(f.vertices) for f in hair.data.polygons])
    for i in range(NX + 1):
        x = -VW / 2 + i * EV
        if abs(x) < .045:  # the crown: on the hair, under where the wreath goes
            hit = hb.ray_cast(Vector((x, y_f, top + .2)), Vector((0, 0, -1)), .4)
            z = hit[0].z if hit[0] is not None else top
            k = fold_row * (NX + 1) + i; vgoals[k] = Vector((x, y_f, z + .006)); vpinned.add(k)
    for side in (1, -1):  # the temples: on the side of the bob above the ear, so the veil falls behind the hair, not over the cheeks
        ev_ = [p for p in hp if p.x * side > 0]
        tz = head.z + .08; cand = [p for p in ev_ if abs(p.z - tz) < .012 and abs(p.y - (head.y + .015)) < .015]
        tp = max(cand, key=lambda p: abs(p.x)) if cand else Vector((side * .08, head.y + .015, tz))
        i = int(round((VW / 2 + side * .13) / EV)); k = fold_row * (NX + 1) + i
        out = Vector((tp.x - head.x, 0, 0)).normalized()
        vgoals[k] = tp + out * .006; vpinned.add(k)
    log("veil", len(vverts), "verts; fold at y", round(y_f, 3), "crown z", round(top, 3), "pins", len(vpinned))
    organza = {"settings": dict(quality=8, mass=.10, air_damping=3, tension_stiffness=10, compression_stiffness=10, shear_stiffness=6, bending_stiffness=.06,  # (softer than the sheet's .3: it stood in boxy planes)
                                tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
               "collision": dict(collision_quality=3, distance_min=.004, use_self_collision=True, self_distance_min=.003, self_friction=2, friction=3)}
    cloth_on(ve, vpinned, vgoals, organza, [{"head": 1.0}] * len(vverts), start=31)  # (as soon as the gown is in: more time to settle)
    return {"chiton": ch, "veil": ve, "belt_z": belt_z, "apex": apex[0]}


# ---------- Thea in the pin's cut (costumes board, 641481540722610931) ----------
# Looked at on the pin itself: a sleeveless ivory gown, a V neck held by two wide straps at the neck and shoulder, bare
# arms; a broad gold belt at the high waist; a dusty-blue drape from her left shoulder across the bust to the right hip,
# where it is caught at the belt and falls to the floor in front of the skirt; and from each forearm a long dusty-blue
# panel that hangs to the floor (with the arms out they open like wings; with the arms down they fall at her sides).
def thea_pin():
    E = .04 if PQ else .025
    def fabric(d, q):
        st = dict(d["settings"]); cs = dict(d["collision"])
        if PQ: st["quality"] = 4; cs["collision_quality"] = 2
        return {"settings": st, "collision": cs}
    SHOULDER_TOP = W("clavicle_l").z + .065
    apex, fold, prof = front_profile()
    belt_z = apex[0] - .095  # (the pin's belt is broad, its middle at the high waist, a little under the fold of the bust)
    shoulder_pt = surface_above(W("upperarm_l"), Vector((0, 0, 1)), .1).z
    log("pin cut: bust point", round(apex[0], 3), "belt", round(belt_z, 3), "shoulder top", round(SHOULDER_TOP, 3), "edge", E)

    # --- the ivory gown: a tube 160 cm round, two panels sewn at the sides below the armholes ---
    PW, PL = .80, 1.50
    NU = int(round(PW / E)); NV = int(round(PL / E))
    BELT_ROW = int(round((shoulder_pt - belt_z + .05) / E))   # shoulder to belt, plus 5 cm drawn up through it (more hid the belt)
    ARMHOLE = int(round(.26 / E))
    RX = .19; ry = .2
    for _ in range(60):
        P = math.pi * (3 * (RX + ry) - math.sqrt((3 * RX + ry) * (RX + 3 * ry))); ry += (2 * PW - P) / 6.3
    fine = [(RX * math.cos(-a), CY + ry * math.sin(-a)) for a in np.linspace(0, math.tau, 4001)]
    cum = [0.0]
    for i in range(1, len(fine)): cum.append(cum[-1] + math.dist(fine[i], fine[i - 1]))
    cum = np.array(cum) * (2 * PW / cum[-1])
    def ring_at(s_):
        s_ %= 2 * PW; i = int(np.searchsorted(cum, s_)); i = max(1, min(i, len(cum) - 1)); t = (s_ - cum[i - 1]) / (cum[i] - cum[i - 1] + 1e-9)
        return fine[i - 1][0] + (fine[i][0] - fine[i - 1][0]) * t, fine[i - 1][1] + (fine[i][1] - fine[i - 1][1]) * t
    z_top = SHOULDER_TOP + .03
    verts, index = [], {}
    def vid(panel, i, j):
        if j > ARMHOLE:
            if panel == 1 and i == 0: return vid(0, NU, j)
            if panel == 1 and i == NU: return vid(0, 0, j)
        key = (panel, i, j)
        if key not in index:
            s_ = panel * PW + i * E
            x, y = ring_at(s_ + ((.004 if i == 0 else -.004) if j <= ARMHOLE and i in (0, NU) else 0))
            index[key] = len(verts); verts.append((x, y, z_top - j * E))
        return index[key]
    # the V neck: in front to between the breasts, behind to the shoulder blades
    VD = {0: z_top - (apex[0] + .03), 1: z_top - (apex[0] + .09)}
    def in_v(panel, i, j):
        u = abs((i + .5) * E - PW / 2)
        if u > .28 and (j + .5) * E < ARMHOLE * E * min(1, ((u - .28) / .06) ** .5): return True  # (the armholes cut out past the straps: bare arms, no cap sleeves)
        return (j + .5) * E < VD[panel] * (1 - u / .13)
    faces, fuv = [], []
    for panel in (0, 1):
        for j in range(NV):
            for i in range(NU):
                if in_v(panel, i, j): continue
                c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                faces.append(tuple(vid(panel, a, b) for a, b in c)); fuv.append([(panel * PW + a * E, 1 - b * E / PL) for a, b in c])
    used = sorted({v for f in faces for v in f}); remap = {o: n for n, o in enumerate(used)}
    verts = [verts[o] for o in used]; faces = [tuple(remap[v] for v in f) for f in faces]
    for k in list(index):
        if index[k] in remap: index[k] = remap[index[k]]
        else: del index[k]
    ch = grid_object("chiton", verts, faces, fuv)
    # the straps: the top edge pinned from the neck to just short of the shoulder point (14, 20, 26 cm from the middle),
    # front and back to the same points, so the arms come out bare
    goals, pinned = {}, set()
    neck_r = max(abs(p.x) for p in contour(W("neck_01").z + .04, 48, 0))
    for side in (1, -1):
        s = "l" if side > 0 else "r"; sh = W("upperarm_" + s)
        for c, f in ((.14, 0.0), (.20, .5), (.26, .85)):
            x = side * (neck_r + .01 + f * (abs(sh.x) - neck_r - .03))
            p = surface_above(Vector((x, CY + (sh.y - CY) * f, SHOULDER_TOP - .02)), Vector((0, 0, 1)), .12)
            loc, nrm = nearest_body(p); g = loc + nrm * .005
            for panel in (0, 1):
                i = int(round((PW / 2 - side * c) / E)) if panel == 0 else int(round((PW / 2 + side * c) / E))
                k = index.get((panel, i, 0))
                if k is not None: goals[k] = g; pinned.add(k)
    for panel, z, d in ((0, apex[0] + .03, Vector((0, 1, 0))), (1, apex[0] + .09, Vector((0, -1, 0)))):
        q = BODY_BVH.ray_cast(Vector((0, CY, z)) - d * .4, d, .8)[0]
        k = index.get((panel, NU // 2, int(round(VD[panel] / E))))
        if q is not None and k is not None:
            loc, nrm = nearest_body(q); goals[k] = loc + nrm * .005; pinned.add(k)
    # the belt: that row gathered round the waist in pleats, every point held
    ring = contour(belt_z, 720)
    L = perimeter(ring); n = 2 * NU; h = L / n; depth = math.sqrt(max(0, E * E - h * h))
    cum_r = [0.0]
    for i in range(1, len(ring) + 1): cum_r.append(cum_r[-1] + (ring[i % len(ring)] - ring[i - 1]).length)
    def ring_pt(s_):
        s_ %= L; i = int(np.searchsorted(cum_r, s_)); i = max(1, min(i, len(ring))); t = (s_ - cum_r[i - 1]) / (cum_r[i] - cum_r[i - 1] + 1e-9)
        return ring[i - 1].lerp(ring[i % len(ring)], t)
    s0 = cum_r[min(range(len(ring)), key=lambda i: (ring[i] - Vector((1, CY, belt_z))).length)]
    for panel in (0, 1):
        for i in range(NU + 1):
            k = index.get((panel, i, BELT_ROW))
            if k is None or k in goals: continue
            m = panel * NU + i; p = ring_pt(s0 - m * h)
            out = (p - Vector((0, CY, belt_z))); out.z = 0; out.normalize()
            goals[k] = p + out * (.003 + (depth if m % 2 else 0)); pinned.add(k)
    log("gown", len(verts), "verts; belt round", round(L, 3), "pins", len(pinned), "belt row", BELT_ROW)
    silk = fabric({"settings": dict(quality=8, mass=.30, air_damping=1.5, tension_stiffness=8, compression_stiffness=8, shear_stiffness=5, bending_stiffness=.05,
                                    tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
                   "collision": dict(collision_quality=3, distance_min=.004, use_self_collision=True, self_distance_min=.004, self_friction=5, friction=8)}, 0)
    pw = weights_from_body([goals[k] for k in sorted(goals)]); gw = dict(zip(sorted(goals), pw))
    cloth_on(ch, pinned, goals, silk, [normalize(gw.get(i, {"spine_03": 1.0})) for i in range(len(verts))])
    ch.modifiers.new("col", "COLLISION"); ch.collision.thickness_outer = .003; ch.collision.thickness_inner = .002; ch.collision.cloth_friction = 2

    chiffon = fabric({"settings": dict(quality=8, mass=.12, air_damping=2.5, tension_stiffness=10, compression_stiffness=10, shear_stiffness=6, bending_stiffness=.05,
                                       tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
                      "collision": dict(collision_quality=3, distance_min=.005, use_self_collision=not PQ, self_distance_min=.004, self_friction=3, friction=5)}, 0)
    def front_of(x, z, gap):
        hit = BODY_BVH.ray_cast(Vector((x, CY - .6, z)), Vector((0, 1, 0)), 1.2)[0]
        return (hit.y if hit is not None else CY - .15) - gap

    # --- the blue drape: 80 cm wide, from the left shoulder across the bust to the right hip, then to the floor ---
    DW = .80
    shL = W("upperarm_l"); p0 = surface_above(Vector((shL.x * .62, CY + (shL.y - CY) * .6, SHOULDER_TOP)), Vector((0, 0, 1)), .12)
    hipx = -max(abs(p.x) for p in ring if abs(p.y - CY) < .03) + .03
    p1 = Vector((hipx, front_of(hipx, belt_z - .015, 0), belt_z - .015))
    p2 = Vector((hipx - .02, 0, .03))
    seg1 = (p1 - p0).length; DL = seg1 + (p1.z - p2.z) + .06
    NX = int(round(DW / E)); NL = int(round(DL / E))
    d1 = Vector((p1.x - p0.x, 0, p1.z - p0.z)).normalized(); a1 = Vector((d1.z, 0, -d1.x))
    if a1.x > 0: a1 = -a1
    dv, dverts, duv = [], [], []
    for j in range(NL + 1):
        sj = j * E
        if sj <= seg1: c = p0.lerp(p1, sj / seg1); a = a1
        else: c = Vector((p1.x, 0, p1.z - (sj - seg1))); t = ss(0, .25, sj - seg1); a = a1.lerp(Vector((-1, 0, 0)), t).normalized()
        for i in range(NX + 1):
            w = -DW / 2 + i * E; q = c + a * w
            q.y = CY - .42  # (a flat sheet clear in front of the gown's starting tube; the pins draw it onto her)
            dverts.append(tuple(q)); duv.append((i * E / DW, 1 - sj / DL))
    dfaces = [(j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i) for j in range(NL) for i in range(NX)]
    dr = grid_object("drape", dverts, dfaces, duv)
    dgoals, dpinned = {}, set()
    # gathered at the shoulder into a clasp 9 cm long, front to back, on top of the gown's strap
    for i in range(NX + 1):
        t = i / NX; q = Vector((p0.x, p0.y - .045 + .09 * t, p0.z + .05))
        q = surface_above(q, Vector((0, 0, 1)), .12); loc, nrm = nearest_body(q); dgoals[i] = loc + nrm * .016; dpinned.add(i)
    # caught at the right hip on the belt, gathered into 10 cm
    jh = int(round(seg1 / E))
    for i in range(NX + 1):
        t = i / NX; x = hipx + .05 - .10 * t
        g = Vector((x, front_of(x, belt_z - .015, .018), belt_z - .015)); k = jh * (NX + 1) + i; dgoals[k] = g; dpinned.add(k)
    log("drape", len(dverts), "verts; shoulder", tuple(round(x, 3) for x in p0), "hip", tuple(round(x, 3) for x in p1), "length", round(DL, 2))
    dwt = weights_from_body([dgoals.get(k, Vector(dverts[k])) for k in range(len(dverts))])
    cloth_on(dr, dpinned, dgoals, chiffon, [normalize(w) for w in dwt], start=31)

    # --- the panels from the forearms: 55 cm wide, gathered along the forearm from below the elbow to the wrist ---
    wings = []
    WW, WL = .55, 1.05
    for side in (1, -1):
        s = "l" if side > 0 else "r"; el, wr = W("lowerarm_" + s), W("hand_" + s)
        axis = (wr - el).normalized(); mid = el.lerp(wr, .55)
        NX = int(round(WW / E)); NL = int(round(WL / E))
        wv, wuv = [], []
        for j in range(NL + 1):
            for i in range(NX + 1):
                q = mid + axis * (-WW / 2 + i * E) + Vector((0, .01, -.03 - j * E))
                wv.append(tuple(q)); wuv.append((i * E / WW, 1 - j * E / WL))
        wf = [(j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i) for j in range(NL) for i in range(NX)]
        wg = grid_object("wing_" + s, wv, wf, wuv)
        wgoals, wpinned = {}, set()
        for i in range(NX + 1):
            t = i / NX; p = el.lerp(wr, .12 + .80 * t)
            hit = BODY_BVH.ray_cast(p - Vector((0, 0, .12)), Vector((0, 0, 1)), .24)[0]   # the underside of the forearm (held out at rest)
            g = (hit if hit is not None else p - Vector((0, 0, .03))) - Vector((0, 0, .006))
            wgoals[i] = g; wpinned.add(i)
        wwt = weights_from_body([wgoals.get(k, Vector(wv[k])) for k in range(len(wv))])
        wwt = [normalize({("lowerarm_" + s): 1.0}) if k in wpinned else normalize(w) for k, w in enumerate(wwt)]
        cloth_on(wg, wpinned, wgoals, chiffon, wwt, start=31)
        wings.append(wg)
        log("panel", s, len(wv), "verts from elbow", tuple(round(x, 3) for x in el), "to wrist", tuple(round(x, 3) for x in wr))
    return {"chiton": ch, "drape": dr, "wing_l": wings[0], "wing_r": wings[1], "belt_z": belt_z, "apex": apex[0]}


# ---------- Mikon: the long Doric chiton, belted under the belly, and his one good himation ----------
def mikon():
    # where the belt goes: under the belly, where the front falls back in under its roundest point
    prof = []
    for k in range(70):
        z = W("pelvis").z - .05 + k * .006
        hit = BODY_BVH.ray_cast(Vector((0, CY - .5, z)), Vector((0, 1, 0)), 1.0)[0]
        if hit is not None: prof.append((z, hit.y))
    belly = min(prof, key=lambda t: t[1])
    belt_z = next((z for z, y in sorted(prof, reverse=True) if z < belly[0] and y > belly[1] + .035), belly[0] - .08)
    shoulder_pt = surface_above(W("upperarm_l"), Vector((0, 0, 1)), .1).z
    log("landmarks: belly", round(belly[0], 3), "belt (under it)", round(belt_z, 3), "shoulder", round(shoulder_pt, 3))
    E = .025; PW, PL = 1.00, 1.18                  # the rectangle 200 x 118, as a front and back of 100 each
    NU = int(round(PW / E)); NV = int(round(PL / E))
    BELT_ROW = int(round((shoulder_pt - belt_z + .08) / E))   # shoulder to belt, plus 8 cm pulled up through it to blouse
    ARMHOLE = int(round(.24 / E))
    R = 2 * PW / math.tau                          # the tube starts round (his belly fills an ellipse's narrow sides)
    z_top = W("clavicle_l").z + .095
    verts, index = [], {}
    def vid(panel, i, j):
        if j > ARMHOLE:
            if panel == 1 and i == 0: return vid(0, NU, j)
            if panel == 1 and i == NU: return vid(0, 0, j)
        key = (panel, i, j)
        if key not in index:
            s_ = panel * PW + i * E + ((.004 if i == 0 else -.004) if j <= ARMHOLE and i in (0, NU) else 0)
            a = -s_ / R
            index[key] = len(verts); verts.append((R * math.cos(a), CY + R * math.sin(a), z_top - j * E))
        return index[key]
    # the neckline cut into the panels before sewing: a deep V in front, to between the breasts, and deeper behind,
    # to the belt, so the back is bare between the crossed straps (as the approved sheet shows it)
    VD = {0: z_top - (apex[0] + .035), 1: z_top - (belt_z + .035)}
    def in_v(panel, i, j):
        u = abs((i + .5) * E - PW / 2); return (j + .5) * E < VD[panel] * (1 - u / .14)
    faces, fuv = [], []
    for panel in (0, 1):
        for j in range(NV):
            for i in range(NU):
                if in_v(panel, i, j): continue
                c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                faces.append(tuple(vid(panel, a, b) for a, b in c)); fuv.append([(panel * PW + a * E, 1 - b * E / PL) for a, b in c])
    used = sorted({v for f in faces for v in f}); remap = {o: n for n, o in enumerate(used)}
    verts = [verts[o] for o in used]; faces = [tuple(remap[v] for v in f) for f in faces]
    for k in list(index):
        if index[k] in remap: index[k] = remap[index[k]]
        else: del index[k]
    ch = grid_object("chiton", verts, faces, fuv)
    goals, pinned = {}, set()
    # two pins a shoulder, front edge to back edge, 11 and 17 cm from the neck's centre (neck-shoulder and mid-shoulder)
    neck_r = max(abs(p.x) for p in contour(W("neck_01").z + .03, 48, 0))
    sh_x = abs(W("upperarm_l").x)
    for side in (1, -1):
        for c, x in ((.11, neck_r + .012), (.17, (neck_r + .012 + sh_x) / 2)):
            p = surface_above(Vector((side * x, W("clavicle_l").y, W("clavicle_l").z)), Vector((0, 0, 1)), .12)
            loc, nrm = nearest_body(p); g = loc + nrm * .006
            for panel in (0, 1):
                i = int(round((PW / 2 - side * c) / E)) if panel == 0 else int(round((PW / 2 + side * c) / E))
                k = index[(panel, i, 0)]; goals[k] = g; pinned.add(k)
    # the cord belt under the belly: that row gathered round him, every point held
    ring = contour(belt_z, 720); L = perimeter(ring); n = 2 * NU; h = L / n; depth = math.sqrt(max(0, E * E - h * h))
    cum_r = [0.0]
    for i in range(1, len(ring) + 1): cum_r.append(cum_r[-1] + (ring[i % len(ring)] - ring[i - 1]).length)
    def ring_pt(s_):
        s_ %= L; i = int(np.searchsorted(cum_r, s_)); i = max(1, min(i, len(ring))); t = (s_ - cum_r[i - 1]) / (cum_r[i] - cum_r[i - 1] + 1e-9)
        return ring[i - 1].lerp(ring[i % len(ring)], t)
    s0 = cum_r[min(range(len(ring)), key=lambda i: (ring[i] - Vector((1, CY, belt_z))).length)]
    for panel in (0, 1):
        for i in range(NU + 1):
            k = index.get((panel, i, BELT_ROW))
            if k is None or k in goals: continue
            m = panel * NU + i; p = ring_pt(s0 - m * h); out = (p - Vector((0, CY, belt_z))); out.z = 0; out.normalize()
            goals[k] = p + out * (.003 + (depth if m % 2 else 0)); pinned.add(k)
    log("chiton", len(verts), "verts; belt at", round(belt_z, 3), "round", round(L, 3), "pleat depth", round(depth, 3), "pins", len(pinned), "belt row", BELT_ROW)
    wool_linen = {"settings": dict(quality=8, mass=.70, air_damping=1, tension_stiffness=20, compression_stiffness=20, shear_stiffness=12, bending_stiffness=1.5,
                                   tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
                  "collision": dict(collision_quality=3, distance_min=.004, use_self_collision=True, self_distance_min=.004, self_friction=5, friction=6)}
    pw = weights_from_body([goals[k] for k in sorted(goals)]); gw = dict(zip(sorted(goals), pw))
    cloth_on(ch, pinned, goals, wool_linen, [normalize(gw.get(i, {"spine_03": 1.0})) for i in range(len(verts))])
    ch.modifiers.new("col", "COLLISION"); ch.collision.thickness_outer = .004; ch.collision.thickness_inner = .002; ch.collision.cloth_friction = 10

    # The himation, 260 x 120, folded once along its length (as a man wore his mantle) and laid on him as it is worn:
    # from corner A in front of the left knee, up over the left shoulder, down across the back to the right hip, round
    # under the right arm, across the front of the hips, the end back over the left forearm. Held by three hidden
    # tacks (left shoulder top, left shoulder front, left hip); everything else hangs and settles.
    EH, HW, HL = .03, 1.20, 2.60
    def out_dir(p):
        d = Vector((p.x, p.y - CY, 0)); return d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))
    # (laid on the trunk, not the arms, which stand out to the sides in the rest pose)
    vg = {g.index: g.name for g in body.vertex_groups}
    armw = [sum(e.weight for e in v.groups if vg.get(e.group, "").startswith(("upperarm_", "lowerarm_", "hand_", "thumb_", "index_", "middle_", "ring_", "pinky_"))) for v in body.data.vertices]
    dgv = bpy.context.evaluated_depsgraph_get(); bme = body.evaluated_get(dgv).data
    TRUNK = BVHTree.FromPolygons([body.matrix_world @ v.co for v in bme.vertices], [tuple(p.vertices) for p in bme.polygons if all(armw[i] < .5 for i in p.vertices)])
    def onto(p, n, off):
        hit = TRUNK.ray_cast(p + n * .35, -n, .7); q = hit[0] if hit[0] is not None else p
        return q + n * off
    fr = lambda x, z: onto(Vector((x, CY, z)), Vector((0, -1, 0)), 0); bk = lambda x, z: onto(Vector((x, CY, z)), Vector((0, 1, 0)), 0)
    sd = lambda sx, z: onto(Vector((0, CY, z)), Vector((sx, 0, 0)), 0)
    top = lambda x: BODY_BVH.ray_cast(Vector((x, W("clavicle_l").y, W("head").z + .3)), Vector((0, 0, -1)), 1.0)[0]
    fa = W("lowerarm_l").lerp(W("hand_l"), .45)
    # (the round of the hips taken low, across the tops of the thighs, under the belly and the belt: a first try laid it
    # round the belly, and the wool heaped up there over the cord)
    lo = belt_z - .13
    ctrl = [fr(.10, .52), fr(.11, .95), fr(.12, 1.22), top(.15), bk(.12, 1.22), bk(-.04, 1.0), bk(-.16, lo + .05), sd(-1, lo), fr(-.13, lo), fr(.08, lo),
            sd(1, lo + .02), fa + Vector((0, 0, .06))]
    dl = [0.0]
    for a, b in zip(ctrl[:-1], ctrl[1:]): dl.append(dl[-1] + (b - a).length)
    hang = HL - dl[-1]
    if hang > 0: ctrl.append(fa + Vector((.06, 0, .06 - hang))); dl.append(HL)
    log("himation path", round(dl[-2], 3), "m on him,", round(max(0, hang), 3), "m hanging from the forearm")
    def path(s_):
        s_ = min(max(s_, 0), dl[-1] - 1e-6); i = max(1, int(np.searchsorted(dl, s_))); t = (s_ - dl[i - 1]) / (dl[i] - dl[i - 1] + 1e-9)
        return ctrl[i - 1].lerp(ctrl[i], t), (ctrl[i] - ctrl[i - 1]).normalized()
    NX = int(round(HW / EH)); NL = int(round(HL / EH)); FOLDC = NX // 2
    hv, huv, hf, hinfo = [], [], [], []
    for j in range(NL + 1):
        c, T = path(j * EH); n = out_dir(c)
        if j * EH > dl[-2] if hang > 0 else False: n = Vector((1, 0, 0))  # (the end hanging from the forearm)
        B = T.cross(n).normalized()
        for i in range(NX + 1):
            layer = 0 if i <= FOLDC else 1; w = (i * EH - HW / 4) if layer == 0 else (HW / 4 - (i - FOLDC) * EH)
            # (gathered where it crosses the shoulder and the back: drawn in across its width in folds, every edge
            # still the cloth's own length, so it lies as a bunched mantle rather than a board)
            sj = j * EH; f = 1 - .45 * ss(dl[1], dl[2] + .02, sj) * (1 - ss(dl[4] - .02, dl[5], sj))  # (gathered at the shoulder; round the hips it lies open, or it sets in horizontal tiers)
            depth = EH * math.sqrt(max(0, 1 - f * f)) * (i % 2)
            q = c + B * (w * f); nn = out_dir(q) if sj <= dl[-2] else n
            p = onto(q, nn, .045 + .014 * layer + depth) if sj <= dl[-2] else q + nn * (.03 + .014 * layer)
            hv.append(tuple(p)); huv.append((i * EH, j * EH)); hinfo.append((j * EH, w, layer))
    for j in range(NL):
        for i in range(NX): hf.append((j * (NX + 1) + i, j * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i + 1, (j + 1) * (NX + 1) + i))
    hm = grid_object("himation", hv, hf, huv)
    hgoals, hpinned = {}, set()
    for s_ in (dl[2], dl[3], dl[10]):  # left shoulder front, left shoulder top, left hip
        for k, (sj, w, layer) in enumerate(hinfo):
            if abs(sj - s_) < EH * .6 and abs(w) < EH * 1.6: hgoals[k] = Vector(hv[k]); hpinned.add(k)
    log("himation", len(hv), "verts, tacks", len(hpinned))
    wool = {"settings": dict(quality=8, mass=.95, air_damping=1, tension_stiffness=25, compression_stiffness=25, shear_stiffness=15, bending_stiffness=3.0,
                             tension_damping=5, compression_damping=5, shear_damping=5, bending_damping=.5),
            "collision": dict(collision_quality=3, distance_min=.005, use_self_collision=True, self_distance_min=.005, self_friction=8, friction=10)}
    hwts = weights_from_body([Vector(p) for p in hv])
    cloth_on(hm, hpinned, hgoals, wool, [normalize(w) for w in hwts], start=32)  # (as soon as the chiton is in: heavy wool needs the time to settle)
    return {"chiton": ch, "himation": hm, "belt_z": belt_z, "belly": belly[0]}

def preview(objs, tag, frame):
    sc.frame_set(frame)
    sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
    sc.render.resolution_x, sc.render.resolution_y = 520, 760
    cam = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.lens = 50
    body.color = (.85, .7, .62, 1)
    for o in objs:
        for p_ in o.data.polygons: p_.use_smooth = True
    for o in objs: o.color = (.95, .9, .78, 1) if "chiton" in o.name else (.25, .22, .2, 1) if "himation" in o.name else (.55, .72, .74, 1) if ("drape" in o.name or "wing" in o.name) else (.95, .65, .2, 1)
    if PIN and "belt_z" in G and not any(o.name == "belt_preview" for o in sc.objects):
        # (a plain gold band where the belt goes, for the preview only; the real belt is made in finish_cloth.py)
        ring = contour(G["belt_z"], 96); bm = bmesh.new(); vs = []
        for p in ring:
            o_ = (p - Vector((0, CY, p.z))); o_.z = 0; o_.normalize(); q = p + o_ * .028
            vs.append((bm.verts.new(q - Vector((0, 0, .04))), bm.verts.new(q + Vector((0, 0, .04)))))
        for k in range(len(vs)): a, b = vs[k - 1], vs[k]; bm.faces.new((a[0], b[0], b[1], a[1]))
        me = bpy.data.meshes.new("belt_preview"); bm.to_mesh(me); bm.free(); bo = bpy.data.objects.new("belt_preview", me); sc.collection.objects.link(bo)
        bo.color = (.85, .62, .18, 1)
    for t, pos in (("front", (0, -4.2, .9)), ("side", (4.2, 0, .9)), ("back", (0, 4.2, .9))):
        cam.location = pos; d = Vector((0, 0, .85)) - Vector(pos); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s_%s_%s.png" % (PREVIEW, tag, t); bpy.ops.render.render(write_still=True)

G = (thea_pin if PIN else {"thea": thea, "mikon": mikon}[WHO])()
cloths = [G["chiton"], G["drape"], G["wing_l"], G["wing_r"]] if PIN else [G["chiton"], G["veil"]] if WHO == "thea" else [G["chiton"], G["himation"]]
if DRY:
    if PREVIEW:
        sc.frame_set(F_PLACE)
        for o in cloths: o.modifiers["cloth"].show_viewport = False; o.modifiers["cloth"].show_render = False
        if os.environ.get("DRY_OUTER"): cloths[0].hide_render = True  # (to see the outer layer's start)
        preview(cloths, "dry", F_PLACE)
    log("dry run done"); sys.exit(0)

# one bake per garment, the inner layer first; the outer one starts from the inner one's settled cloth as its collider
for o in cloths[1:]: o.modifiers["cloth"].show_viewport = False
sc.frame_start, sc.frame_end = 1, F_END
def write_pc2(o, path):
    # every frame of a baked garment, in its own space (Blender's point-cache-2 format), for --reuse
    import struct
    n = len(o.data.vertices)
    with open(path, "wb") as f:
        f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, n, 1.0, 1.0, F_END))
        for fr in range(1, F_END + 1):
            sc.frame_set(fr); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            co = np.empty(n * 3, dtype=np.float32); ev.vertices.foreach_get("co", co); f.write(co.tobytes())
for k, o in enumerate(cloths):
    if o.name in REUSE:
        for m in list(o.modifiers):
            if m.type in ("CLOTH", "ARMATURE"): o.modifiers.remove(m)
        o.shape_key_clear()
        mc = o.modifiers.new("cache", "MESH_CACHE"); mc.cache_format = "PC2"; mc.filepath = REUSE[o.name]; mc.frame_start = 1
        bpy.ops.object.select_all(action="DESELECT")
        while o.modifiers[0].name != "cache": bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_move_up(modifier="cache")
        log(o.name, "played back from", REUSE[o.name])
        continue
    if o.name in KEEP: log(o.name, "kept from", KEEP[o.name]); continue
    o.modifiers["cloth"].show_viewport = True
    sc.frame_set(1)
    bake([o], o.name)
    write_pc2(o, OUT.replace(".blend", "") + "." + o.name + ".pc2")
snaps = []
for o in cloths:
    if o.name in KEEP:
        with bpy.data.libraries.load(KEEP[o.name], link=False) as (src, dst): dst.objects = [o.name + "_stand", o.name + "_sit"]
        for x in dst.objects: sc.collection.objects.link(x); snaps.append(x)
        continue
    snaps.append(snapshot(o, F_STAND, o.name + "_stand"))
    if not STAND_ONLY: snaps.append(snapshot(o, F_END, o.name + "_sit"))
if PREVIEW:
    for o in cloths + [body_col, hair_col]:
        if o: o.hide_render = True
    for f, tag in ((F_STAND, "stand"),) + (() if STAND_ONLY else ((F_END, "sit"),)):
        show = [x for x in snaps if x.name.endswith(tag)]
        for x in snaps: x.hide_render = x not in show
        preview(show, tag, f)
# keep what the finishing pass needs: the skeleton and its sitting action, the body, the hair, the settled garments
for o in cloths + [body_col, hair_col, floor]:
    if o: bpy.data.objects.remove(o)
for k, v in G.items():
    if isinstance(v, (int, float)): sc["sew_" + k] = v
sc["sew_standpose"] = 1 if STAND else 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log("saved", OUT)
