# Finish the garments sew.py settled on the body, and bind them to its skeleton for the game.
#
#   Blender -b <who>_sim.blend --python finish_cloth.py -- <who> <out.glb> [preview-prefix] [--budget 15000] [--poses poses.json]
#
# For each settled garment, standing and seated: pushed clear of the skin (4 mm, the rule make_body.py uses for hair),
# the cloth under a strap drawn in beneath it, smoothed a little, thinned to the triangle budget, then given skin
# weights from the nearest point of the body's surface, smoothed across the cloth: below the hips the cloth hangs more
# from the pelvis than from each leg, so a stride swings the hem instead of splitting it, and nothing below the belt
# follows a hand. A seated garment takes its weights from the body as it sits and is carried back to the rest pose
# through them (so standing and seated garments bind to the same skeleton; the game shows the one that fits the clip).
# The rigid parts are made here too: straps and belt laid on the settled cloth, sheer sleeves cut from the skin.
import bpy, bmesh, sys, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
def flag(n, d=None):
    global argv
    if "--" + n not in argv: return d
    i = argv.index("--" + n); v = argv[i + 1]; del argv[i:i + 2]; return v
budget = int(flag("budget", 15000))
POSES = flag("poses")  # the game's clips, sampled (bone matrices, as capture from the look-dev page): the arms are kept out of the clothes
WHO, OUT = argv[:2]
PREVIEW = argv[2] if len(argv) > 2 else None
sc = bpy.context.scene
F_STAND, F_SIT = 110, 240
arm = next(o for o in sc.objects if o.type == "ARMATURE")
body = next(o for o in sc.objects if o.type == "MESH" and o.name.endswith("_body"))
hair = next((o for o in sc.objects if o.type == "MESH" and o.name.endswith("_hair")), None)
def ss(e0, e1, x): t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def W(n): return arm.matrix_world @ arm.data.bones[n].head_local
log = lambda *a: print("FIN", *a, flush=True)
GROUPS = {g.index: g.name for g in body.vertex_groups}
VW = [{GROUPS[e.group]: e.weight for e in v.groups if e.group in GROUPS} for v in body.data.vertices]
ARMS = ("upperarm_", "lowerarm_", "hand_", "thumb_", "index_", "middle_", "ring_", "pinky_")

def posed_body(frame):
    sc.frame_set(frame); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); me.transform(body.matrix_world)
    o = bpy.data.objects.new("posed_%d" % frame, me); sc.collection.objects.link(o)
    return o, BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
REST, REST_BVH = posed_body(1)
SIT, SIT_BVH = posed_body(F_SIT)
def trunk_bvh(o, with_polys=False):
    # the body without its arms and hands: what cloth pressed by an arm is pressed against
    keep = [p for p in o.data.polygons if all(sum(x for k, x in VW[i].items() if k.startswith(ARMS)) < .5 for i in p.vertices)]
    t = BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(p.vertices) for p in keep])
    return (t, keep) if with_polys else t
TRUNK = {}
def trunk_weights(p, src):
    # the skin's weights at the nearest point of the trunk (for cloth whose nearest skin is an arm it must not follow)
    if src.name not in TRUNK: TRUNK[src.name] = trunk_bvh(src, True)
    tb, polys = TRUNK[src.name]; loc, nrm, fi, d = tb.find_nearest(p); poly = polys[fi]; acc = {}
    ws = [1 / ((loc - src.data.vertices[i].co).length + 1e-4) for i in poly.vertices]; tot = sum(ws)
    for i, w in zip(poly.vertices, ws):
        for k, x in VW[i].items(): acc[k] = acc.get(k, 0) + x * w / tot
    return acc

def skin_weights(p, src, bvh):
    loc, nrm, fi, d = bvh.find_nearest(p)
    poly = src.data.polygons[fi]; acc = {}
    ws = [1 / ((loc - src.data.vertices[i].co).length + 1e-4) for i in poly.vertices]; tot = sum(ws)
    for i, w in zip(poly.vertices, ws):
        for k, x in VW[i].items(): acc[k] = acc.get(k, 0) + x * w / tot
    return acc, d
def normalize(acc, keep=4):
    top = sorted(acc.items(), key=lambda kv: -kv[1])[:keep]; t = sum(x for _, x in top) or 1
    return {k: x / t for k, x in top if x / t > .01}
def neighbours(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; bm.free(); return nb
def clear_of(o, bvh, gap, far=.06):
    n = 0
    for v in o.data.vertices:
        loc, nrm, fi, d = bvh.find_nearest(v.co)
        if loc is None or d > far: continue
        s = (v.co - loc).dot(nrm)
        if s < gap: v.co = v.co + nrm * (gap - s); n += 1
    return n
def smooth(o, k=.3, it=2):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for _ in range(it):
        new = {}
        for v in bm.verts:
            if v.is_boundary: continue
            nb = [e.other_vert(v).co for e in v.link_edges]
            if nb: new[v] = v.co * (1 - k) + sum(nb, Vector()) / len(nb) * k
        for v, c in new.items(): v.co = c
    bm.to_mesh(o.data); bm.free()
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
def thin(o, target, keep_edges=None):
    # (keep_edges: the cut edges (hem, neckline, armholes) are left whole and only the inside of the cloth is thinned:
    # collapsed along a curved edge, the edge became a saw-tooth; a few passes, until it is within the target)
    if keep_edges is None: keep_edges = KEEP_EDGES
    for _ in range(4):
        n = tris(o)
        if n <= target * 1.01: return
        if keep_edges:
            bm = bmesh.new(); bm.from_mesh(o.data); edge = [v.index for v in bm.verts if v.is_boundary]; bm.free()
            g = o.vertex_groups.get("_edge") or o.vertex_groups.new(name="_edge"); g.add(edge, 1.0, "REPLACE")
        d = o.modifiers.new("thin", "DECIMATE"); d.ratio = target / n
        if keep_edges: d.vertex_group = "_edge"; d.invert_vertex_group = True
        bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="thin")
        if keep_edges: o.vertex_groups.remove(o.vertex_groups["_edge"])
        if not keep_edges: return
KEEP_EDGES = False  # (set for Thea's pin cut below; the older garments keep their thinning as it was)
def set_weights(o, Wt):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    for n in sorted({k for d in Wt for k in d}): o.vertex_groups.new(name=n)
    for i, d in enumerate(Wt):
        for k, x in d.items(): o.vertex_groups[k].add([i], x, "REPLACE")
def bind(o, src, bvh, rule, smooth_it=4, stick=None):
    # rule(position, weights from the skin, distance to it) -> weights; then smoothed across the cloth, except where
    # the cloth lies on the skin: there it keeps the skin's own weights, so it moves exactly as the skin does
    Wt, keep = [], []
    for v in o.data.vertices:
        acc, d = skin_weights(v.co, src, bvh); w = rule(v.co, acc, d)
        if w is None: w = rule(v.co, trunk_weights(v.co, src), d) or {"spine_03": 1.0}  # (the nearest skin was an arm's)
        Wt.append(w); keep.append(1 if stick and stick(v.co) else .5 + .5 * ss(.045, .02, d))
    nb = neighbours(o)
    for _ in range(smooth_it):
        new = []
        for i, d in enumerate(Wt):
            acc = {k: x * keep[i] for k, x in d.items()}
            for j in nb[i]:
                for k, x in Wt[j].items(): acc[k] = acc.get(k, 0) + x * (1 - keep[i]) / max(1, len(nb[i]))
            new.append(acc)
        Wt = new
    Wt = [normalize(d) for d in Wt]
    set_weights(o, Wt); return Wt
def unpose(o, Wt, frame=None):
    # inverse skinning: each vertex carried from the seated (or standing) pose back to rest through its own weights
    sc.frame_set(frame or F_SIT); bpy.context.view_layer.update()
    S = {pb.name: arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted() for pb in arm.pose.bones}
    for v, d in zip(o.data.vertices, Wt):
        M = Matrix(((0, 0, 0, 0),) * 4)
        for k, x in d.items(): M = M + S[k] * x
        v.co = M.inverted_safe() @ v.co
    sc.frame_set(1)
def finish(o, name):
    o.name = name; o.data.name = name
    for p in o.data.polygons: p.use_smooth = True
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted()
    for m in list(o.modifiers): o.modifiers.remove(m)
    am = o.modifiers.new("Armature", "ARMATURE"); am.object = arm
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); o.data.materials.clear(); o.data.materials.append(mat)
    log("GARMENT", name, len(o.data.vertices), "verts", tris(o), "tris")
    return o
def surface_out(p, out, bvhs, lift=.002):
    # the outermost surface (skin or cloth) over p, looking in along -out
    best = None
    for bvh in bvhs:
        hit = bvh.ray_cast(p + out * .12, -out, .3)
        if hit[0] is not None and (best is None or (hit[0] - p).dot(out) > (best[0] - p).dot(out)): best = hit
    if best is None: return p
    n = best[1] if best[1].dot(out) > 0 else -best[1]
    return best[0] + n * lift
def ribbon(name, path, width, out_fn, bvhs, lift=.002):
    # a flat band of the given width along a path, lying on the outermost surface, facing out
    pts = [surface_out(p, out_fn(p), bvhs, lift) for p in path]
    verts, faces = [], []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized(); n = out_fn(p)
        side = t.cross(n).normalized() * width / 2
        verts += [p - side, p + side]
        if k: faces.append((2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: vi = me.loops[li].vertex_index; uvl.data[li].uv = (vi % 2, vi // 2 / max(1, len(pts) - 1))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def press(o, path, width, gap=.003):
    # cloth under a strap drawn in to lie just over the skin, fading out over a few centimetres either side
    for v in o.data.vertices:
        d = min(((v.co - (a + (b - a) * max(0, min(1, (v.co - a).dot(b - a) / max(1e-9, (b - a).length_squared))))).length for a, b in zip(path[:-1], path[1:])))
        w = ss(width * 4, width * .7, d)
        if w <= 0: continue
        loc, nrm, fi, dd = REST_BVH.find_nearest(v.co); s = (v.co - loc).dot(nrm)
        if s > gap: v.co = v.co - nrm * (s - gap) * w
def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name; return objs[0]
def polyline(ctrl, step=.01):
    out = []
    for a, b in zip(ctrl[:-1], ctrl[1:]):
        n = max(1, int((b - a).length / step))
        out += [a.lerp(b, k / n) for k in range(n)]
    return out + [ctrl[-1]]

# ---------- the arms, as the game's clips move them ----------
# Simulated in the rest pose (arms out), the clothes have no idea the arms hang at the sides in the clips: the skirt
# stood where the hands go. Every sampled pose's upper arm, forearm and hand are taken as capsules, carried into the
# space the garment is in (the rest pose, relative to the hips, for a standing garment; the sitting pose for a seated
# one), and any cloth inside them that isn't the sleeve is moved in toward the body, under the arm, the way the arm
# presses it, the moves smoothed across the cloth.
import json
CONV = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
def m4(a): return Matrix([a[0:4], a[4:8], a[8:12], a[12:16]]).transposed()
CAP = (.045, .038, .045)  # upper arm, forearm, hand: radii (her own, measured below)
def arm_capsules(keys, space):
    if not POSES: return []
    P = json.load(open(POSES)); caps = []
    rest_pelvis = CONV @ m4(P["rest"]["Bip01_Pelvis"]) @ CONV.inverted()
    for key in keys:
        Q = P["poses"][key]; j = lambda n: (CONV @ m4(Q[n]) @ CONV.inverted())
        to = (rest_pelvis @ j("Bip01_Pelvis").inverted()) if space == "rest" else Matrix.Identity(4)
        for s in "LR":
            ua, fa, ha = ((to @ j(f"Bip01_{s}_{n}")).translation for n in ("UpperArm", "Forearm", "Hand"))
            tip = ha + (ha - fa).normalized() * .1
            caps += [(ua, fa, CAP[0]), (fa, ha, CAP[1]), (ha, tip, CAP[2])]
    return caps
def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / max(1e-9, ab.length_squared))); return (p - (a + ab * t)).length
def keep_arms_out(o, caps, sleeve, body_bvh, margin=None, steps=20):
    if margin is None: margin = .012 if o.name.endswith("_sit") else .01  # (seated, the arms rest on the cloth: a little more room)
    # sleeve(p): this cloth belongs on the arm (leave it); cloth inside any capsule moves in toward the body's axis
    if not caps: return 0
    CY = W("spine_02").y; move = {}
    for v in o.data.vertices:
        p = v.co
        if sleeve(p): continue
        loc = body_bvh.find_nearest(p)[0]
        if loc is None or (loc - p).length < 1e-4: continue
        d = (loc - p).normalized(); q = p.copy(); hit = False  # (toward the skin under it: in under a hanging arm, down under a forearm on the lap)
        for _ in range(steps):  # (8 cm at most)
            if all(seg_dist(q, a, b) > r + margin for a, b, r in caps): break
            hit = True; q = q + d * .004
        if hit: move[v.index] = q - p
    if not move: return 0
    # (smoothed across the cloth, so the dent is a soft fold, not a cut)
    nb = neighbours(o); D = {i: move.get(i, Vector()) for i in range(len(o.data.vertices))}; zone = set(move)
    for _ in range(10):  # (the dent spread over a hand's breadth round it, its edges soft; never less than the arm needs)
        zone |= {j for i in zone for j in nb[i]}
        new = {}
        for i in zone:
            c = D[i] * .5 + sum((D[j] for j in nb[i]), Vector()) * (.5 / max(1, len(nb[i])))
            new[i] = move[i] if i in move and c.length < move[i].length else c
        D.update(new)
    for i in zone: o.data.vertices[i].co += D[i]
    o["moved"] = list(zone)
    return len(move)
def relax(o, idx, bvh, it=4, k=.5):
    # the moved cloth relaxed among its neighbours and kept clear of the skin, so a dent is a soft fold (no creases
    # folded back on themselves)
    nb = neighbours(o); idx = set(idx); V = o.data.vertices
    for _ in range(it):
        new = {i: V[i].co * (1 - k) + sum((V[j].co for j in nb[i]), Vector()) * (k / max(1, len(nb[i]))) for i in idx if nb[i]}
        for i, c in new.items(): V[i].co = c
        for i in idx:
            loc, nrm, fi, d = bvh.find_nearest(V[i].co)
            if loc is not None and d < .06 and (V[i].co - loc).dot(nrm) < .004: V[i].co = loc + nrm * .004

def edge_band(o, name="band"):
    # a second texture space: how far each point is from the cloth's nearest cut edge (hem, neckline, sleeve), in
    # metres along the cloth, so the woven gold band follows every edge at its true width
    import heapq
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    D = [9.0] * len(bm.verts); q = []
    for v in bm.verts:
        if v.is_boundary: D[v.index] = 0.0; q.append((0.0, v.index))
    heapq.heapify(q)
    while q:
        d, i = heapq.heappop(q)
        if d > D[i] or d > .2: continue
        for e in bm.verts[i].link_edges:
            j = e.other_vert(bm.verts[i]).index; nd = d + e.calc_length()
            if nd < D[j]: D[j] = nd; heapq.heappush(q, (nd, j))
    uv = bm.loops.layers.uv.get(name) or bm.loops.layers.uv.new(name)
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (.5, 1 - min(D[l.vert.index], .2) / .2)  # (the glTF export flips v: in the game, 0 is the edge)
    bm.to_mesh(o.data); bm.free()
SEATED_CLIPS = ("sittable",)  # the seated clips whose arms the seated drape makes room for (Thea sits only at the wedding table)
def arm_radii():
    # the arm's thickness round each bone, from the skin (the 80th percentile of the distance from the bone's line)
    out = []
    for a_, b_ in (("upperarm_l", "lowerarm_l"), ("lowerarm_l", "hand_l")):
        A, B = W(a_), W(b_); ds = []
        for i, v in enumerate(body.data.vertices):
            if VW[i].get(a_, 0) < .7: continue
            ab = B - A; t = (v.co - A).dot(ab) / ab.length_squared
            if .2 < t < .8: ds.append((v.co - (A + ab * t)).length)
        ds.sort(); out.append(ds[int(len(ds) * .8)] if ds else .04)
    return (out[0], out[1], out[1] + .008)
def thea():
    belt_z, apex = sc["sew_belt_z"], sc["sew_apex"]
    ch_st, ch_si, ve_st, ve_si = (bpy.data.objects[n] for n in ("chiton_stand", "chiton_sit", "veil_stand", "veil_sit"))
    pelvis_z = W("pelvis").z; neck_z = W("neck_01").z; head_z = W("head").z
    if sc.get("sew_standpose"):
        # settled with the arms down (the idle pose): carried back to the rest pose through weights taken in that pose,
        # the sleeves on the arm bones by where they lie along the arm, the rest from the skin without the arms below the belt
        ID, ID_BVH = posed_body(F_STAND); sc.frame_set(F_STAND); bpy.context.view_layer.update()
        PB = lambda n: (arm.matrix_world @ arm.pose.bones[n].head).copy()
        segs = {s_: (PB("upperarm_" + s_), PB("lowerarm_" + s_)) for s_ in "lr"}
        bz = PB("pelvis").z + belt_z - pelvis_z; sc.frame_set(1)
        def pre(p, acc, d):
            for s_, (a_, b_) in segs.items():
                ab = b_ - a_; t = (p - a_).dot(ab) / ab.length_squared
                if p.z > bz - .02 and -.05 < t < 1.2 and seg_dist(p, a_, b_) < .11 and seg_dist(p, a_, b_) < min(seg_dist(p, *segs["r" if s_ == "l" else "l"]), 9):
                    if d > .02 or any(k.startswith(("upperarm_", "lowerarm_")) for k in acc):
                        wf = ss(.85, 1.15, t); wc = ss(.2, -.05, t) * .6
                        return {"upperarm_" + s_: (1 - wf) * (1 - wc), "lowerarm_" + s_: wf * (1 - wc), "clavicle_" + s_: wc}
            acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
            return acc or None
        for o in (ch_st, ve_st):
            Wp = bind(o, ID, ID_BVH, pre, smooth_it=2); unpose(o, Wp, F_STAND)
        bpy.data.objects.remove(ID)
        log("standing garments carried from the idle pose to rest")
    CY = W("spine_02").y
    horiz = lambda p: Vector((p.x, p.y - CY, 0)).normalized() if abs(p.x) + abs(p.y - CY) > 1e-4 else Vector((0, -1, 0))
    # the gold straps: from the belt in front, crossing at the breastbone, over each shoulder just outside the second pin,
    # crossing between the shoulder blades, and down to the belt behind
    front = lambda x, z: REST_BVH.ray_cast(Vector((x, CY - .4, z)), Vector((0, 1, 0)), .8)[0]
    back = lambda x, z: REST_BVH.ray_cast(Vector((x, CY + .4, z)), Vector((0, -1, 0)), .8)[0]
    shoulder = lambda x: REST_BVH.ray_cast(Vector((x, W("clavicle_l").y + .005, neck_z + .2)), Vector((0, 0, -1)), .5)[0]
    # (the same paths the simulation caught the silk to, kept by sew.py)
    flat = list(sc["sew_straps"]); n = len(flat) // 6
    straps = [polyline([Vector(flat[(k * n + i) * 3:(k * n + i) * 3 + 3]) for i in range(n)]) for k in range(2)]
    for path in straps: press(ch_st, path, .012, .005)
    # weights. The gown: the skin's below it, but below the belt no hand or arm moves it, and from the hips down it
    # hangs more and more from the pelvis
    def gown_rule(p, acc, d):
        if p.z < belt_z + .01: acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
        if not acc: return None
        if p.z < pelvis_z:
            t = min(1, (pelvis_z - p.z) / .3) * .45; acc = {k: x * (1 - t) for k, x in acc.items()}; acc["pelvis"] = acc.get("pelvis", 0) + t
        return acc

    def gown_rule_sit(p, acc, d):
        if p.z < sit_belt + .01: acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
        return acc or None
    # The veil: the head where it lies on it; down the back the spine, then the pelvis, and the train on the floor the
    # skeleton's root, never an arm or a foot
    def veil_rule(p, acc, d):
        acc = {k: x for k, x in acc.items() if (d < .02 or not k.startswith(ARMS)) and not k.startswith(("calf_", "foot_", "ball_", "thigh_"))}  # (an arm only where it lies on one)
        if p.z > neck_z + .06 and d < .04: return acc or {"head": 1}
        h = ss(neck_z - .02, head_z + .02, p.z); low = ss(pelvis_z, .25, p.z)
        r = {"head": h, "spine_03": (1 - h) * (1 - ss(pelvis_z + .3, pelvis_z, p.z)), "pelvis": (1 - h) * ss(pelvis_z + .3, pelvis_z, p.z) * (1 - low), "Root": low * (1 - h)}
        near = ss(.06, .01, d) * (1 - low)
        out = {k: x * (1 - near) for k, x in r.items()}
        for k, x in acc.items(): out[k] = out.get(k, 0) + x * near
        return out
    # Seated, the bodice is the standing one carried into the seated pose by its weights (the straps and belt were laid
    # on it, and the simulated one had crumpled as she bent to sit); from the hips down, the seated simulation, which
    # drapes over the lap and the knees; blended across the hips
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    S = {pb.name: arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted() for pb in arm.pose.bones}
    sc.frame_set(1)
    for v_st, v_si in zip(ch_st.data.vertices, ch_si.data.vertices):
        f = ss(pelvis_z + .03, belt_z - .03, v_st.co.z)
        if f <= 0: continue
        acc, d = skin_weights(v_st.co, REST, REST_BVH); acc = gown_rule(v_st.co, acc, d) or gown_rule(v_st.co, trunk_weights(v_st.co, REST), d); acc = normalize(acc)
        M = Matrix(((0, 0, 0, 0),) * 4)
        for k, x in acc.items(): M = M + S[k] * x
        v_si.co = v_si.co.lerp(M @ v_st.co, f)
    smooth(ch_st, .25, 2); log("chiton standing: cleared", clear_of(ch_st, REST_BVH, .004))
    smooth(ve_st, .2, 1); log("veil standing: cleared", clear_of(ve_st, REST_BVH, .004))
    smooth(ch_si, .25, 2); log("chiton seated: cleared", clear_of(ch_si, SIT_BVH, .004))
    smooth(ve_si, .2, 1); log("veil seated: cleared", clear_of(ve_si, SIT_BVH, .004))
    # the bench (the wedding's, under the hips: 36 cm deep, its top 48.5 cm up): nothing seated passes into it
    for o in (ch_si, ve_si):
        for v in o.data.vertices:
            p = v.co
            if -.18 < p.y < .18 and p.z < .487:
                if p.z > .44: p.z = .487
                elif p.y > 0: p.y = .182
                else: p.y = -.182
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    sit_belt = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z + belt_z - pelvis_z  # (the belt, as high above the seated hips)
    sc.frame_set(1)
    # The open sleeves: the cloth outside the shoulder joint, above the belt. They ride the arm (bound to its bones, see
    # below), so they are never pushed about by it; the arms only push the skirt and the veil.
    # (the sleeve is the cloth lying along the upper arm, within 7 cm of its bone; the side of the bodice under the
    # armpit, just as far out but below the arm, stays with the trunk: bound to the arm it went into her ribs)
    def sleeve_zone(segs, bz):
        return lambda p: p.z > bz - .02 and any(seg_dist(p, a_, b_) < .07 and (p - a_).dot(b_ - a_) > -.01 for a_, b_ in segs)
    zone_st = sleeve_zone([(W("upperarm_" + s_), W("lowerarm_" + s_)) for s_ in "lr"], belt_z)
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    zone_si = sleeve_zone([((arm.matrix_world @ arm.pose.bones["upperarm_" + s_].head).copy(), (arm.matrix_world @ arm.pose.bones["lowerarm_" + s_].head).copy()) for s_ in "lr"], sit_belt)
    sc.frame_set(1)
    for o in (ch_st, ch_si, ve_st, ve_si): edge_band(o)
    # the arms where the clips put them: out of the skirt and the veil (not the sleeves, which ride on them)
    if POSES:
        global CAP; CAP = arm_radii(); log("arm radii", [round(r, 3) for r in CAP])
        keys = list(json.load(open(POSES))["poses"])
        rest_segs = [(W("upperarm_" + s), W("lowerarm_" + s)) for s in "lr"]  # (the sleeves reach the elbow; the forearms are bare)
        sc.frame_set(F_SIT); bpy.context.view_layer.update()
        PB = lambda n: arm.matrix_world @ arm.pose.bones[n].head
        sit_segs = [(PB("upperarm_" + s), PB("lowerarm_" + s)) for s in "lr"]
        sc.frame_set(1)
        st_caps = arm_capsules([k for k in keys if not k.startswith("sit")], "rest"); si_caps = arm_capsules([k for k in keys if k.startswith(SEATED_CLIPS)], "posed")
        RT, ST = trunk_bvh(REST), trunk_bvh(SIT)
        for o, caps, segs, bvh, tb in ((ch_st, st_caps, rest_segs, REST_BVH, RT), (ve_st, st_caps, rest_segs, REST_BVH, RT), (ch_si, si_caps, sit_segs, SIT_BVH, ST), (ve_si, si_caps, sit_segs, SIT_BVH, ST)):
            bz = sit_belt if o.name.endswith("_sit") else belt_z
            zn = zone_si if o.name.endswith("_sit") else zone_st
            n = keep_arms_out(o, caps, lambda p: zn(p) if o.name.startswith("chiton") else (p.z > bz and any(seg_dist(p, a, a.lerp(b, .8)) < .06 for a, b in segs)), tb)  # (the sleeves are not pushed)
            if n: relax(o, o["moved"], bvh)
            m = clear_of(o, bvh, .004); log(o.name, "moved out of the arms' way:", n, "then cleared", m)
    # the veil kept clear of the gown under it
    for st, vo in ((ch_st, ve_st), (ch_si, ve_si)):
        cb = BVHTree.FromObject(st, bpy.context.evaluated_depsgraph_get()); n = 0
        bb = REST_BVH if st is ch_st else SIT_BVH
        for v in vo.data.vertices:
            loc, nrm, fi, d = cb.find_nearest(v.co)
            if loc is None or d > .02: continue
            bl = bb.find_nearest(loc); out = (loc - bl[0]).normalized() if bl[0] is not None else nrm
            if nrm.dot(out) < 0: nrm = -nrm
            s = (v.co - loc).dot(nrm)
            if s < .004: v.co = v.co + nrm * (.004 - s); n += 1
        log("veil cleared of the gown", n)
    # within budget: the gown and veil, standing (one of each is drawn at a time)
    thin(ch_st, budget * .58); thin(ch_si, budget * .58); thin(ve_st, budget * .34); thin(ve_si, budget * .34)
    for o, bvh in ((ch_st, REST_BVH), (ve_st, REST_BVH), (ch_si, SIT_BVH), (ve_si, SIT_BVH)): clear_of(o, bvh, .004)  # (thinning moves points a little)
    # the bodice a little further off the skin than the rest: with the neckline open, the breast and ribs are drawn, and
    # 4 mm of silk over them dipped inside as she breathes and talks
    for v in ch_st.data.vertices:
        if v.co.z < belt_z - .01: continue
        loc, nrm, fi, d = REST_BVH.find_nearest(v.co)
        if loc is not None and d < .03 and (v.co - loc).dot(nrm) < .008: v.co = loc + nrm * .008
    if POSES:  # (and once more out of the arms' way, on the thinned cloth)
        for o, caps, segs, bvh, tb in ((ch_st, st_caps, rest_segs, REST_BVH, RT), (ve_st, st_caps, rest_segs, REST_BVH, RT), (ch_si, si_caps, sit_segs, SIT_BVH, ST)):
            bz = sit_belt if o.name.endswith("_sit") else belt_z; zn = zone_si if o.name.endswith("_sit") else zone_st
            n = keep_arms_out(o, caps, lambda p: zn(p) if o.name.startswith("chiton") else (p.z > bz and any(seg_dist(p, a, a.lerp(b, .8)) < .06 for a, b in segs)), tb)
            if n: relax(o, o["moved"], bvh, it=2, k=.3)
            clear_of(o, bvh, .004); log(o.name, "after thinning, moved", n)

    # the sleeves ride on the arm: each point bound to the arm's own bones by where it lies along the arm (the upper arm,
    # blending to the forearm past the elbow, and to the shoulder near the top), so it swings with the arm instead of
    # being pushed out of its way
    def sleeve_rule(base, zone, P):
        sh_l, el_l, wr_l, sh_r, el_r, wr_r = P
        def r(p, acc, d):
            if not zone(p): return base(p, acc, d)
            s_ = "l" if p.x > 0 else "r"; sh, el = (sh_l, el_l) if s_ == "l" else (sh_r, el_r)
            ab = el - sh; t = (p - sh).dot(ab) / ab.length_squared
            w_fore = ss(.85, 1.15, t); w_cl = ss(.25, -.05, t) * .6
            return {"upperarm_" + s_: (1 - w_fore) * (1 - w_cl), "lowerarm_" + s_: w_fore * (1 - w_cl), "clavicle_" + s_: w_cl}
        return r
    PR = [W(n) for n in ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")]
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    PS = [(arm.matrix_world @ arm.pose.bones[n].head).copy() for n in ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")]
    sc.frame_set(1)
    rule_st = lambda base: sleeve_rule(base, zone_st, PR); rule_si = lambda base: sleeve_rule(base, zone_si, PS)
    near_st, near_si = zone_st, zone_si
    Wst = bind(ch_st, REST, REST_BVH, rule_st(gown_rule), stick=near_st)
    bind(ve_st, REST, REST_BVH, veil_rule)
    Wsi = bind(ch_si, SIT, SIT_BVH, rule_si(gown_rule_sit), stick=near_si); unpose(ch_si, Wsi)
    Wvs = bind(ve_si, SIT, SIT_BVH, veil_rule); unpose(ve_si, Wvs)
    garments = [finish(ch_st, "thea_chiton"), finish(ch_si, "thea_chiton_sit"), finish(ve_st, "thea_veil"), finish(ve_si, "thea_veil_sit")]

    # the straps (1.2 cm gold braid) and the belt under the bust, on the settled gown; a small gold disc where the straps cross
    cb = BVHTree.FromObject(ch_st, bpy.context.evaluated_depsgraph_get())
    out_fn = lambda p: (REST_BVH.find_nearest(p)[1] or horiz(p))
    # (each strap tucked under the belt at its ends: over the gathers below the belt's top it only zigzagged)
    parts = [ribbon("strap", [p for p in path if p.z > belt_z + .004], .012, out_fn, [REST_BVH, cb], .0035) for path in straps]
    # the belt: round the outside of the gathered silk (the outermost fold within a few degrees either way, then
    # smoothed), so it is a clean band, not a zigzag
    rr = []
    for k in range(96):
        a = k / 96 * math.tau; d = Vector((math.cos(a), math.sin(a), 0))
        hit = cb.ray_cast(Vector((0, CY, belt_z)) + d * .4, -d, .4)
        rr.append(((hit[0] - Vector((0, CY, belt_z))).length if hit[0] is not None else .12))
    rr = [max(rr[(k + j) % 96] for j in range(-3, 4)) for k in range(96)]
    for _ in range(4): rr = [(rr[k - 1] + 2 * rr[k] + rr[(k + 1) % 96]) / 4 for k in range(96)]
    ring = [Vector((0, CY, belt_z)) + Vector((math.cos(k / 96 * math.tau), math.sin(k / 96 * math.tau), 0)) * (rr[k % 96] + .002) for k in range(97)]
    parts.append(ribbon("belt", ring, .012, horiz, [], 0))  # (round the outermost cloth, facing out; its width up and down)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.011, radius2=.011, depth=.003)
    disc = bpy.data.meshes.new("disc"); bm.to_mesh(disc); bm.free(); do = bpy.data.objects.new("disc", disc); sc.collection.objects.link(do)
    c = front(0, belt_z + .065); n = REST_BVH.find_nearest(c)[1]
    do.matrix_world = Matrix.Translation(surface_out(c, n, [REST_BVH, cb], .005)) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4(); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(do); me.transform(do.matrix_world); bpy.data.objects.remove(do); do = bpy.data.objects.new("disc", me); sc.collection.objects.link(do)
    uvl = do.data.uv_layers.new(name="UVMap")
    parts.append(do)
    gold = join(parts, "thea_straps")
    bind(gold, REST, REST_BVH, lambda p, acc, d: acc, smooth_it=0)  # (lying on the skin or the silk over it: moved exactly as the skin is)
    garments.append(finish(gold, "thea_straps"))

    # the sheer sleeves: cut from her own forearms and hands, knuckles to below the elbow, a breath off the skin
    keep = set()
    for side in ("l", "r"):
        el, wr = W("lowerarm_" + side), W("hand_" + side)
        for v in body.data.vertices:
            g = VW[v.index]; arm_w = g.get("lowerarm_" + side, 0) + g.get("hand_" + side, 0)
            fing = sum(x for k, x in g.items() if k.startswith(("thumb_", "index_", "middle_", "ring_", "pinky_")))
            p = v.co; t = (p - wr).dot((el - wr).normalized())
            if arm_w > .6 and fing < .25 and t < (el - wr).length - .045: keep.add(v.index)
    sl = body.copy(); sl.data = body.data.copy(); sc.collection.objects.link(sl)
    for m in list(sl.modifiers): sl.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(sl.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(v.index in keep for v in f.verts)], context="FACES")
    bm.normal_update()
    for v in bm.verts: v.co = v.co + v.normal * .0018
    # its own texture space: round the arm, and along it from the knuckles (0) to the elbow (1), for the embroidery
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co; side = "l" if p.x > 0 else "r"; el, wr = W("lowerarm_" + side), W("hand_" + side); ax = (el - wr).normalized()
            q = p - wr; t = q.dot(ax); r = q - ax * t; ref = Vector((0, 0, 1)) - ax * ax.z
            a = math.atan2(r.cross(ref).dot(ax), r.dot(ref)) / math.tau + .5
            l[uvl].uv = (a, (t + .09) / ((el - wr).length + .09))
        us = [l[uvl].uv.x for l in f.loops]
        if max(us) - min(us) > .5:
            for l in f.loops:
                if l[uvl].uv.x < .5: l[uvl].uv.x += 1
    bm.to_mesh(sl.data); bm.free()
    gi = {g.index: g.name for g in sl.vertex_groups}
    garments.append(finish(sl, "thea_gauntlets"))
    return garments

# ---------- Thea in the pin's cut (sew.py --pin): the gown, the shoulder drape, the forearm panels, a broad gold belt ----------
def thea_pin():
    global KEEP_EDGES; KEEP_EDGES = not os.environ.get("NOKEEP")
    belt_z = sc["sew_belt_z"]
    names = ("chiton", "drape", "wing_l", "wing_r")
    ST = {n: bpy.data.objects[n + "_stand"] for n in names}; SI = {n: bpy.data.objects[n + "_sit"] for n in names}
    pelvis_z = W("pelvis").z
    CY = W("spine_02").y
    horiz = lambda p: Vector((p.x, p.y - CY, 0)).normalized() if abs(p.x) + abs(p.y - CY) > 1e-4 else Vector((0, -1, 0))
    def gown_rule(p, acc, d):
        # below the belt no hand or arm moves it; from the hips down it hangs more and more from the pelvis
        if p.z < belt_z + .01: acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
        if not acc: return None
        if p.z < pelvis_z:
            t = min(1, (pelvis_z - p.z) / .3) * .45; acc = {k: x * (1 - t) for k, x in acc.items()}; acc["pelvis"] = acc.get("pelvis", 0) + t
        return acc
    def drape_rule(p, acc, d):
        # on the shoulder and across the bust, the skin under it (never an arm); below the hip it hangs from the pelvis
        acc = {k: x for k, x in acc.items() if not k.startswith(ARMS) and not k.startswith(("calf_", "foot_", "ball_"))}
        if not acc: return None
        if p.z < belt_z:
            t = ss(belt_z, belt_z - .35, p.z) * .7; acc = {k: x * (1 - t) for k, x in acc.items()}; acc["pelvis"] = acc.get("pelvis", 0) + t
        return acc
    def wing_rule(side, top_z, low_z):
        # the top on the forearm it hangs from, fading down the panel to the pelvis: the arm carries it, the hem trails
        def r(p, acc, d):
            t = ss(top_z, low_z, p.z)
            return {"lowerarm_" + side: (1 - t) * .85, "upperarm_" + side: (1 - t) * .15, "pelvis": t}
        return r
    def wing_span(o):
        zs = [v.co.z for v in o.data.vertices]; return max(zs), min(zs)
    if sc.get("sew_standpose"):
        # settled with the arms down (her idle): carried back to the rest pose through weights taken in that pose
        ID, ID_BVH = posed_body(F_STAND)
        for n, rule in (("chiton", gown_rule), ("drape", drape_rule)):
            Wp = bind(ST[n], ID, ID_BVH, rule, smooth_it=2); unpose(ST[n], Wp, F_STAND)
        for s_ in "lr":
            o = ST["wing_" + s_]; top, low = wing_span(o)
            Wp = bind(o, ID, ID_BVH, wing_rule(s_, top - .05, top - .45), smooth_it=2); unpose(o, Wp, F_STAND)
        bpy.data.objects.remove(ID)
        log("standing pieces carried from the idle pose to rest")
    # The bodice fitted (Karnika's "fix everything", 17 December): the simulation left the shoulder straps as crumpled
    # flaps and pressed a dent into the back of the left shoulder that her skin showed through. The pin's bodice is
    # fitted, so above the belt the gown is laid on the trunk (the body without its arms) at an even 9 mm, then smoothed
    # while kept there: inner points among all their neighbours, edge points (armholes, neckline) only along their own
    # edge, so each edge becomes one clean line. Fading in over 6 cm at the belt; the skirt keeps its simulated folds.
    def fit_bodice(o, src, bvh, bz, gap=.011, arm_gap=.016, it=14):
        tb = trunk_bvh(src); V = o.data.vertices; nb = neighbours(o)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        edge = [v.is_boundary for v in bm.verts]
        enb = [[e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts]; bm.free()
        w = [ss(bz - .03, bz + .03, v.co.z) for v in V]
        def onto(p):
            loc, nrm, fi, d = tb.find_nearest(p)
            if loc is not None: p = loc + nrm * gap
            # (and clear of the whole body, arms included: at the armholes the arm is nearer than the trunk)
            loc, nrm, fi, d = bvh.find_nearest(p)
            if loc is not None and (p - loc).dot(nrm) < arm_gap and fi is not None:
                if any(sum(x for k, x in VW[i].items() if k.startswith(ARMS)) >= .5 for i in src.data.polygons[fi].vertices):
                    p = loc + nrm * arm_gap
            return p
        for i, v in enumerate(V):
            if w[i] > 0: v.co = v.co.lerp(onto(v.co), w[i])
        for _ in range(it):
            new = {}
            for i, v in enumerate(V):
                ns = enb[i] if edge[i] else nb[i]
                if w[i] <= 0 or not ns: continue
                c = sum((V[j].co for j in ns), Vector()) / len(ns); new[i] = v.co.lerp(c, .5 * w[i])
            for i, c in new.items(): V[i].co = c.lerp(onto(c), w[i])
        log(o.name, "bodice fitted:", sum(1 for x in w if x > 0), "points")
    # (off unless FITBODICE=1: measured on 17 December, laying the bodice on the trunk made 11 of 20 clips clip
    # instead of 8, the arms passing into it; the shoulder notch it was for was the thinning's doing, fixed in thin())
    if os.environ.get("FITBODICE"): fit_bodice(ST["chiton"], REST, REST_BVH, belt_z)
    # seated: the bodice is the standing one carried into the seated pose (the simulated one crumples as she bends);
    # from the hips down, the seated simulation, which drapes over the lap; blended across the hips
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    S = {pb.name: arm.matrix_world @ pb.matrix @ arm.data.bones[pb.name].matrix_local.inverted() @ arm.matrix_world.inverted() for pb in arm.pose.bones}
    sit_belt = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z + belt_z - pelvis_z
    sc.frame_set(1)
    if len(ST["chiton"].data.vertices) == len(SI["chiton"].data.vertices):
        for v_st, v_si in zip(ST["chiton"].data.vertices, SI["chiton"].data.vertices):
            f = ss(pelvis_z + .03, belt_z - .03, v_st.co.z)
            if f <= 0: continue
            acc, d = skin_weights(v_st.co, REST, REST_BVH); acc = normalize(gown_rule(v_st.co, acc, d) or gown_rule(v_st.co, trunk_weights(v_st.co, REST), d))
            M = Matrix(((0, 0, 0, 0),) * 4)
            for k, x in acc.items(): M = M + S[k] * x
            v_si.co = v_si.co.lerp(M @ v_st.co, f)
    # the drape over the bodice smoothed (the simulation crumpled it over the bust, and the candlelight caught every
    # crease as white flecks): above the belt, smoothed among its neighbours (its edges along themselves) while kept
    # at least 8 mm over the fitted gown, fading out over 6 cm at the belt so the skirt's folds stay
    def smooth_over(o, gown, bz, body, it=10, gap=.008, skin=.014):
        gb = BVHTree.FromObject(gown, bpy.context.evaluated_depsgraph_get()); V = o.data.vertices; nb = neighbours(o)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        edge = [v.is_boundary for v in bm.verts]; enb = [[e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts]; bm.free()
        w = [ss(bz - .03, bz + .03, v.co.z) * .6 for v in V]
        for _ in range(it):
            new = {}
            for i, v in enumerate(V):
                ns = enb[i] if edge[i] else nb[i]
                if w[i] <= 0 or not ns: continue
                new[i] = v.co.lerp(sum((V[j].co for j in ns), Vector()) / len(ns), w[i])
            for i, c in new.items():
                loc, nrm, fi, d = gb.find_nearest(c)
                if loc is not None and d < .05:
                    out = (c - loc); s_ = out.dot(nrm)
                    if nrm.dot(c - Vector((0, CY, c.z))) < 0: nrm = -nrm; s_ = (c - loc).dot(nrm)
                    if s_ < gap: c = c + nrm * (gap - s_)
                loc, nrm, fi, d = body.find_nearest(c)  # (and off the skin where no gown lies under it: over the collarbone)
                if loc is not None and d < .05 and (c - loc).dot(nrm) < skin: c = loc + nrm * skin
                V[i].co = c
        log(o.name, "smoothed over the gown above the belt")
    if not os.environ.get("NODRAPE"):
        smooth_over(ST["drape"], ST["chiton"], belt_z, REST_BVH); smooth_over(SI["drape"], SI["chiton"], sit_belt, SIT_BVH)
    for n in names:
        smooth(ST[n], .25, 2); smooth(SI[n], .25, 2)
        log(n, "cleared standing", clear_of(ST[n], REST_BVH, .004), "seated", clear_of(SI[n], SIT_BVH, .004))
    # the bench under the hips (36 cm deep, its top 48.5 cm up): nothing seated passes into it
    for n in names:
        for v in SI[n].data.vertices:
            p = v.co
            if -.18 < p.y < .18 and p.z < .487:
                if p.z > .44: p.z = .487
                elif p.y > 0: p.y = .182
                else: p.y = -.182
    for o in list(ST.values()) + list(SI.values()): edge_band(o)
    # the arms where the clips put them: out of the skirt and the drape (the panels hang from the arms: not pushed)
    if POSES:
        global CAP; CAP = arm_radii(); log("arm radii", [round(r, 3) for r in CAP])
        keys = list(json.load(open(POSES))["poses"])
        st_caps = arm_capsules([k for k in keys if not k.startswith("sit")], "rest"); si_caps = arm_capsules([k for k in keys if k.startswith(SEATED_CLIPS)], "posed")
        RT, STB = trunk_bvh(REST), trunk_bvh(SIT)
        for o, caps, bvh, tb in ((ST["chiton"], st_caps, REST_BVH, RT), (ST["drape"], st_caps, REST_BVH, RT), (SI["chiton"], si_caps, SIT_BVH, STB), (SI["drape"], si_caps, SIT_BVH, STB)):
            n = keep_arms_out(o, caps, lambda p: False, tb)
            if n: relax(o, o["moved"], bvh)
            log(o.name, "moved out of the arms' way:", n, "then cleared", clear_of(o, bvh, .004))
    # the drape and panels kept clear of the gown under them
    for gown, bb, outer in ((ST["chiton"], REST_BVH, [ST["drape"], ST["wing_l"], ST["wing_r"]]), (SI["chiton"], SIT_BVH, [SI["drape"], SI["wing_l"], SI["wing_r"]])):
        cb = BVHTree.FromObject(gown, bpy.context.evaluated_depsgraph_get())
        for vo in outer:
            n = 0
            for v in vo.data.vertices:
                loc, nrm, fi, d = cb.find_nearest(v.co)
                if loc is None or d > .02: continue
                bl = bb.find_nearest(loc); out = (loc - bl[0]).normalized() if bl[0] is not None else nrm
                if nrm.dot(out) < 0: nrm = -nrm
                s_ = (v.co - loc).dot(nrm)
                if s_ < .004: v.co = v.co + nrm * (.004 - s_); n += 1
            log(vo.name, "cleared of the gown", n)
    # within budget (one of standing or seated drawn at a time): the gown half, the drape a quarter, each panel an eighth
    share = {"chiton": .485, "drape": .26, "wing_l": .1, "wing_r": .1}  # (the gown .485, not .5: Thea under 35,000 triangles in all; the drape thinner tore)
    for n in names:
        thin(ST[n], budget * share[n]); thin(SI[n], budget * share[n])
        clear_of(ST[n], REST_BVH, .004); clear_of(SI[n], SIT_BVH, .004)
    # the bodice and the drape over it further off the skin than the rest: the V neck leaves the breast's skin drawn
    # round its edge, and 4 mm of silk over it showed the skin through as she breathed and walked
    # (measured from the torso as well as from the nearest skin: by the armpit the nearest skin is the upper arm's, and
    # cloth clear of the arm was left inside the side of the breast)
    TB = {REST.name: trunk_bvh(REST), SIT.name: trunk_bvh(SIT)}
    for objs, bvh, tb, bz in (((ST["chiton"], ST["drape"]), REST_BVH, TB[REST.name], belt_z), ((SI["chiton"], SI["drape"]), SIT_BVH, TB[SIT.name], sit_belt)):
        for o, gap in zip(objs, (.011, .02)):
            for v in o.data.vertices:
                if v.co.z < bz - .01: continue
                for b in ((bvh, tb) if os.environ.get("TUCK") else (bvh,)):
                    loc, nrm, fi, d = b.find_nearest(v.co)
                    if loc is not None and d < .04 and (v.co - loc).dot(nrm) < gap: v.co = loc + nrm * gap
    # the gown tucked under the drape wherever the drape lies over it (above the belt): the clasp gathered the strap
    # into spiky folds during the simulation, and they stood out through the drape at the shoulder. A gown point that
    # is less than 12 mm under the drape over it is pulled 12 mm under (never nearer the skin than 4 mm: both are
    # thinned to flat facets, which over the bust's curve cut a few millimetres into whatever lies just under them); points
    # beside the drape (its nearest point on the drape's edge, off to one side) are left alone
    # (off by default, TUCK=1 to try: it cleans the bust in a close-up but left the bodice blotchy at the game's distance)
    for gown, drape, bvh, bz in ((ST["chiton"], ST["drape"], TB[REST.name], belt_z), (SI["chiton"], SI["drape"], TB[SIT.name], sit_belt)) if os.environ.get("TUCK") else ():
        db = BVHTree.FromObject(drape, bpy.context.evaluated_depsgraph_get()); n = 0
        for v in gown.data.vertices:
            if v.co.z < bz - .01: continue
            loc, nrm, fi, d = db.find_nearest(v.co)
            if loc is None or d > .05: continue
            sk = bvh.find_nearest(loc)
            if sk[0] is None: continue
            out = (loc - sk[0]).normalized()
            if nrm.dot(out) < 0: nrm = -nrm
            off = v.co - loc; s_ = off.dot(nrm)
            if s_ < -.012 or (off - nrm * s_).length > .6 * abs(s_) + .006: continue
            q = loc - nrm * .012; sq = bvh.find_nearest(q)
            if sq[0] is not None and (q - sq[0]).dot(sq[1]) < .004: q = sq[0] + sq[1] * .004
            v.co = q; n += 1
        log(gown.name, "tucked under the drape", n)
        # and where the drape lies too near the skin for that, the drape lifted 8 mm clear of the gown instead
        gb = BVHTree.FromObject(gown, bpy.context.evaluated_depsgraph_get()); m = 0
        for v in drape.data.vertices:
            if v.co.z < bz - .03: continue
            loc, nrm, fi, d = gb.find_nearest(v.co)
            if loc is None or d > .03: continue
            sk = bvh.find_nearest(loc); out = (loc - sk[0]).normalized() if sk[0] is not None else nrm
            if nrm.dot(out) < 0: nrm = -nrm
            s_ = (v.co - loc).dot(nrm)
            if s_ < .008: v.co = v.co + nrm * (.008 - s_); m += 1
        smooth(drape, .2, 1); log(drape.name, "lifted clear of the gown", m)
        # and the gown under the drape above the belt cut away: it can't be seen there, and its thinned facets kept
        # finding a way out through the drape's. A gown point is under it when a ray out from the skin through it meets
        # the drape within 5 cm; a ring of points in from the drape's edge is kept, so no edge shows a gap
        db = BVHTree.FromObject(drape, bpy.context.evaluated_depsgraph_get())
        under = []
        for v in gown.data.vertices:
            if v.co.z < bz + .045: under.append(False); continue
            sk = bvh.find_nearest(v.co); out = (v.co - sk[0]).normalized() if sk[0] is not None else Vector((0, -1, 0))
            hit = db.ray_cast(v.co - out * .01, out, .06); under.append(hit[0] is not None)
        nb = neighbours(gown); log(gown.name, "points under the drape", sum(under))
        for _ in range(1): under = [u and all(under[j] for j in nb[i]) for i, u in enumerate(under)]
        log(gown.name, "less one ring in from its edge", sum(under))
        bm = bmesh.new(); bm.from_mesh(gown.data); bm.verts.ensure_lookup_table()
        cut = [f for f in bm.faces if all(under[v.index] for v in f.verts)]
        bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(gown.data); bm.free(); log(gown.name, "cut away under the drape", len(cut), "faces")
    # weights for the game. Over the bodice the drape takes the gown's own weights (the gown under it moves partly with
    # the shoulder and the arm, the drape by its rule only with the body: as her arms came down into her stance the gown
    # swung out through the drape at the shoulder); fading back to its own rule 1.5 to 4 cm off the gown and at the belt
    def share(drape, Wd, gown, Wg, bz):
        if not os.environ.get("SHARE"): return Wd  # (off by default, SHARE=1 to try: the drape crumpled with the gown at the shoulder)
        gb = BVHTree.FromObject(gown, bpy.context.evaluated_depsgraph_get()); n = 0
        for i, v in enumerate(drape.data.vertices):
            t = ss(bz - .02, bz + .02, v.co.z)
            if t <= 0: continue
            loc, nrm, fi, d = gb.find_nearest(v.co)
            if loc is None or d > .04: continue
            t *= ss(.04, .015, d)
            poly = gown.data.polygons[fi]; ws = [1 / ((loc - gown.data.vertices[j].co).length + 1e-4) for j in poly.vertices]; tw = sum(ws)
            acc = {k: x * (1 - t) for k, x in Wd[i].items()}
            for j, w in zip(poly.vertices, ws):
                for k, x in Wg[j].items(): acc[k] = acc.get(k, 0) + x * t * w / tw
            Wd[i] = normalize(acc); n += 1
        set_weights(drape, Wd); log(drape.name, "shares the gown's weights at", n, "points"); return Wd
    Wg = bind(ST["chiton"], REST, REST_BVH, gown_rule)
    share(ST["drape"], bind(ST["drape"], REST, REST_BVH, drape_rule), ST["chiton"], Wg, belt_z)
    Wgs = bind(SI["chiton"], SIT, SIT_BVH, gown_rule)
    Wds = share(SI["drape"], bind(SI["drape"], SIT, SIT_BVH, drape_rule), SI["chiton"], Wgs, sit_belt)
    unpose(SI["chiton"], Wgs); unpose(SI["drape"], Wds)
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    for s_ in "lr":
        o = ST["wing_" + s_]; top, low = wing_span(o); bind(o, REST, REST_BVH, wing_rule(s_, top - .05, top - .45))
        o = SI["wing_" + s_]; top, low = wing_span(o); Wsi = bind(o, SIT, SIT_BVH, wing_rule(s_, top - .05, top - .45)); unpose(o, Wsi)
    sc.frame_set(1)
    if os.environ.get("PROBE"):
        P0 = Vector((.019, -.158, 1.222))
        for o in (ST["drape"], ST["chiton"]):
            best = min(o.data.vertices, key=lambda v: (v.co - P0).length)
            loc, nrm, fi, d = REST_BVH.find_nearest(best.co)
            log("PROBE", o.name, "nearest vert", [round(x, 3) for x in best.co], "to skin", round((best.co - loc).dot(nrm), 4), "skin at", [round(x, 3) for x in loc])
        loc, nrm, fi, d = REST_BVH.find_nearest(P0); log("PROBE skin nearest to probe", [round(x, 3) for x in loc], "normal", [round(x, 2) for x in nrm])
    garments = []
    for n in names: garments += [finish(ST[n], "thea_" + n), finish(SI[n], "thea_" + n + "_sit")]
    # the belt: 7 cm of gold round the outside of the gathered silk at the high waist (as the pin's), a clean band
    cb = BVHTree.FromObject(ST["chiton"], bpy.context.evaluated_depsgraph_get()); db = BVHTree.FromObject(ST["drape"], bpy.context.evaluated_depsgraph_get())
    rr = []
    for k in range(96):
        a = k / 96 * math.tau; d = Vector((math.cos(a), math.sin(a), 0)); best = .12
        for bvh in (cb, db):
            hit = bvh.ray_cast(Vector((0, CY, belt_z)) + d * .4, -d, .4)
            if hit[0] is not None: best = max(best if best != .12 else 0, (hit[0] - Vector((0, CY, belt_z))).length)
        rr.append(best)
    rr = [max(rr[(k + j) % 96] for j in range(-3, 4)) for k in range(96)]
    for _ in range(4): rr = [(rr[k - 1] + 2 * rr[k] + rr[(k + 1) % 96]) / 4 for k in range(96)]
    ring = [Vector((0, CY, belt_z)) + Vector((math.cos(k / 96 * math.tau), math.sin(k / 96 * math.tau), 0)) * (rr[k % 96] + .003) for k in range(97)]
    belt = ribbon("belt", ring, .07, horiz, [], 0)
    bind(belt, REST, REST_BVH, lambda p, acc, d: {k: x for k, x in acc.items() if not k.startswith(ARMS)} or {"spine_01": 1.0}, smooth_it=0)
    garments.append(finish(belt, "thea_belt"))
    return garments

def body_part(name, test, lift):
    # a copy of the skin's own faces where test(vertex index) holds, a breath off it, moving exactly as the skin does
    o = body.copy(); o.data = body.data.copy(); sc.collection.objects.link(o)
    for m in list(o.modifiers): o.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(test(v.index) for v in f.verts)], context="FACES")
    bm.normal_update()
    for v in bm.verts: v.co = v.co + v.normal * lift
    bm.to_mesh(o.data); bm.free(); o.name = name; return o
def tube(name, pts, r, closed=False):
    # a round cord along a path (a curve with a bevel, made a mesh)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 0; cu.resolution_u = 1
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for k, p in enumerate(pts): sp.points[k].co = (p.x, p.y, p.z, 1)
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    m = bpy.data.objects.new(name, me); sc.collection.objects.link(m); m.data.uv_layers.new(name="UVMap"); return m

def mikon():
    global SEATED_CLIPS; SEATED_CLIPS = ("sittable", "choke")  # (he sits at the table; he chokes there)
    belt_z = sc["sew_belt_z"]
    ch_st, ch_si, hm_st, hm_si = (bpy.data.objects[n] for n in ("chiton_stand", "chiton_sit", "himation_stand", "himation_sit"))
    pelvis_z = W("pelvis").z; CY = W("spine_02").y
    horiz = lambda p: Vector((p.x, p.y - CY, 0)).normalized() if abs(p.x) + abs(p.y - CY) > 1e-4 else Vector((0, -1, 0))
    sc.frame_set(F_SIT); bpy.context.view_layer.update()
    sit_belt = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z + belt_z - pelvis_z
    sc.frame_set(1)
    # weights. The chiton: below the belt no hand moves it, and below the hips it hangs from the pelvis at 0.7 (he walks
    # a lot: the hem swings, it doesn't split); the cap sleeves ride the upper arms
    def chiton_rule(p, acc, d):
        if p.z < belt_z + .01: acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
        if not acc: return None
        if p.z < pelvis_z:
            t = min(1, (pelvis_z - p.z) / .25) * .7; acc = {k: x * (1 - t) for k, x in acc.items()}; acc["pelvis"] = acc.get("pelvis", 0) + t
        return acc
    def chiton_rule_sit(p, acc, d):
        if p.z < sit_belt + .01: acc = {k: x for k, x in acc.items() if not k.startswith(ARMS)}
        return acc or None
    # the himation: the skin's own weights where it lies on him (an arm only where it lies on one: the end over the
    # left forearm), never a leg or foot; below the hips, the pelvis
    def mantle_rule(p, acc, d, low_z):
        acc = {k: x for k, x in acc.items() if (d < .03 or not k.startswith(ARMS)) and not k.startswith(("calf_", "foot_", "ball_"))}
        if not acc: return None
        if p.z < low_z:
            t = min(1, (low_z - p.z) / .25) * .7; acc = {k: x * (1 - t) for k, x in acc.items()}; acc["pelvis"] = acc.get("pelvis", 0) + t
        return acc
    smooth(ch_st, .2, 2); smooth(ch_si, .2, 2); smooth(hm_st, .25, 2); smooth(hm_si, .25, 2)
    for o, b in ((ch_st, REST_BVH), (hm_st, REST_BVH), (ch_si, SIT_BVH), (hm_si, SIT_BVH)): log(o.name, "cleared", clear_of(o, b, .004))
    for o in (ch_si, hm_si):  # the wedding bench under him
        for v in o.data.vertices:
            p = v.co
            if -.18 < p.y < .18 and p.z < .487:
                if p.z > .44: p.z = .487
                elif p.y > 0: p.y = .182
                else: p.y = -.182
    # the round of the hips settled standing out from him like a hoop (heavy wool, held stiff by its own folds): drawn in
    # to hang within a few centimetres of the chiton under it, the folds kept, softly
    RT0 = trunk_bvh(REST)
    def tame(o, bvh, zmax, gap=.06):
        moved = []
        for v in o.data.vertices:
            if v.co.z > zmax: continue
            loc, nrm, fi, d = bvh.find_nearest(v.co)
            if loc is None or d <= gap: continue
            k = ss(zmax, zmax - .1, v.co.z); v.co = v.co + (loc - v.co).normalized() * (d - gap) * .8 * k; moved.append(v.index)
        if moved: relax(o, moved, REST_BVH, it=4, k=.4)
        return len(moved)
    log("himation drawn in:", tame(hm_st, RT0, belt_z + .02))
    caps = {}
    if POSES:
        global CAP; CAP = tuple(min(r, .05) for r in arm_radii()); log("arm radii", [round(r, 3) for r in CAP])  # (his soft upper arm measured 7 cm round the bone, the armpit with it)
        keys = list(json.load(open(POSES))["poses"])
        seated = lambda k: k.startswith(SEATED_CLIPS) or k.startswith("sit")
        rest_segs = [(W("upperarm_" + s), W("lowerarm_" + s)) for s in "lr"]
        sc.frame_set(F_SIT); bpy.context.view_layer.update(); PB = lambda n: arm.matrix_world @ arm.pose.bones[n].head
        sit_segs = [(PB("upperarm_" + s), PB("lowerarm_" + s)) for s in "lr"]; sc.frame_set(1)
        st_caps = arm_capsules([k for k in keys if not seated(k)], "rest"); si_caps = arm_capsules([k for k in keys if k.startswith(SEATED_CLIPS)], "posed")
        RT, ST = trunk_bvh(REST), trunk_bvh(SIT)
        # (the himation's end lies over the left forearm: there it rides the arm, so it isn't moved off it)
        fa_st = (W("lowerarm_l"), W("hand_l"))
        sc.frame_set(F_SIT); bpy.context.view_layer.update(); fa_si = (PB("lowerarm_l"), PB("hand_l")); sc.frame_set(1)
        jobs = [(ch_st, st_caps, rest_segs, REST_BVH, RT, belt_z, None), (hm_st, st_caps, rest_segs, REST_BVH, RT, belt_z, fa_st),
                (ch_si, si_caps, sit_segs, SIT_BVH, ST, sit_belt, None), (hm_si, si_caps, sit_segs, SIT_BVH, ST, sit_belt, fa_si)]
        def arms_pass(it, k):
            for o, cps, segs, bvh, tb, bz, fa in jobs:
                n = keep_arms_out(o, cps, lambda p: (p.z > bz and any(seg_dist(p, a, a.lerp(b, .8)) < .06 for a, b in segs)) or (fa and seg_dist(p, *fa) < .07), tb, steps=16)
                if n: relax(o, o["moved"], bvh, it=it, k=k)
                log(o.name, "out of the arms' way:", n, "cleared", clear_of(o, bvh, .004, .12))
        arms_pass(4, .5)
    thin(ch_st, budget * .5); thin(ch_si, budget * .5); thin(hm_st, budget * .43); thin(hm_si, budget * .43)
    for o, b in ((ch_st, REST_BVH), (hm_st, REST_BVH), (ch_si, SIT_BVH), (hm_si, SIT_BVH)): clear_of(o, b, .004)
    if POSES: arms_pass(2, .3)
    # the mantle kept clear of the chiton under it
    for st, mo, bb in ((ch_st, hm_st, REST_BVH), (ch_si, hm_si, SIT_BVH)):
        cb = BVHTree.FromObject(st, bpy.context.evaluated_depsgraph_get()); n = 0
        for v in mo.data.vertices:
            loc, nrm, fi, d = cb.find_nearest(v.co)
            if loc is None or d > .02: continue
            bl = bb.find_nearest(loc); out = (loc - bl[0]).normalized() if bl[0] is not None else nrm
            if nrm.dot(out) < 0: nrm = -nrm
            sd = (v.co - loc).dot(nrm)
            if sd < .009: v.co = v.co + nrm * (.009 - sd); n += 1
        log("himation cleared of the chiton", n)
    sleeve = lambda segs, bz: (lambda p: p.z > bz and min(seg_dist(p, a, b) for a, b in segs) < .07)
    up_rest = [(W("upperarm_" + s), W("lowerarm_" + s)) for s in "lr"]
    sc.frame_set(F_SIT); bpy.context.view_layer.update(); up_sit = [((arm.matrix_world @ arm.pose.bones["upperarm_" + s].head).copy(), (arm.matrix_world @ arm.pose.bones["lowerarm_" + s].head).copy()) for s in "lr"]; sc.frame_set(1)
    sit_pelvis = sit_belt - (belt_z - pelvis_z)
    def arm_only(rule, near):  # (the cap sleeves: upper arm and shoulder weights only, so they ride the arm as it comes down)
        def r(p, acc, d):
            acc = rule(p, acc, d)
            if acc and near(p):
                a = {k: x for k, x in acc.items() if k.startswith(("upperarm_", "clavicle_"))}
                if sum(a.values()) > .15: return a
            return acc
        return r
    Wst = bind(ch_st, REST, REST_BVH, arm_only(chiton_rule, sleeve(up_rest, belt_z)), stick=sleeve(up_rest, belt_z))
    bind(hm_st, REST, REST_BVH, lambda p, a, d: mantle_rule(p, a, d, pelvis_z))
    Wsi = bind(ch_si, SIT, SIT_BVH, arm_only(chiton_rule_sit, sleeve(up_sit, sit_belt)), stick=sleeve(up_sit, sit_belt)); unpose(ch_si, Wsi)
    Whs = bind(hm_si, SIT, SIT_BVH, lambda p, a, d: mantle_rule(p, a, d, sit_pelvis - .2)); unpose(hm_si, Whs)
    garments = [finish(ch_st, "mikon_chiton"), finish(ch_si, "mikon_chiton_sit"), finish(hm_st, "mikon_himation"), finish(hm_si, "mikon_himation_sit")]

    # the cord belt: dark wool, 1.5 cm thick, twice round the outside of the bloused chiton, knotted at the front left
    # with two ends hanging to mid-thigh; it takes the weights of the chiton under it, so it moves with the cloth
    cb = BVHTree.FromObject(ch_st, bpy.context.evaluated_depsgraph_get())
    def ring_at(z, extra):
        rr = []
        for k in range(64):
            a = k / 64 * math.tau; d = Vector((math.cos(a), math.sin(a), 0)); hit = cb.ray_cast(Vector((0, CY, z)) + d * .5, -d, .5)
            rr.append((hit[0] - Vector((0, CY, z))).length if hit[0] is not None else .17)
        rr = [max(rr[(k + j) % 64] for j in range(-2, 3)) for k in range(64)]
        for _ in range(3): rr = [(rr[k - 1] + 2 * rr[k] + rr[(k + 1) % 64]) / 4 for k in range(64)]
        return [Vector((0, CY, z)) + Vector((math.cos(k / 64 * math.tau), math.sin(k / 64 * math.tau), 0)) * (rr[k] + extra) for k in range(64)]
    parts = [tube("cord1", ring_at(belt_z + .006, .0085), .0075, True), tube("cord2", ring_at(belt_z - .008, .0085), .0075, True)]
    a = -math.pi / 2 + .45; knot = Vector((0, CY, belt_z)) + Vector((math.cos(a), math.sin(a), 0)) * .01
    kp = cb.ray_cast(Vector((knot.x, knot.y, belt_z)) + Vector((math.cos(a), math.sin(a), 0)) * .5, -Vector((math.cos(a), math.sin(a), 0)), .5)[0] or knot
    kn = horiz(kp); kp = kp + kn * .02
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.016); km = bpy.data.meshes.new("knot"); bm.to_mesh(km); bm.free()
    ko = bpy.data.objects.new("knot", km); sc.collection.objects.link(ko); km.transform(Matrix.Translation(kp)); ko.data.uv_layers.new(name="UVMap"); parts.append(ko)
    for dx in (-.012, .014):  # the two ends, down over the chiton to mid-thigh
        pts = []
        for k in range(9):
            z = belt_z - .4 * k / 8; q = Vector((kp.x + dx, kp.y, z)); hit = cb.ray_cast(q + kn * .3, -kn, .5)[0]
            pts.append((hit or q) + kn * .009)
        parts.append(tube("end", pts, .006))
    # the two dull bronze-gold disc pins on the shoulders, where the brooches hold it (the 17 cm pins)
    for side in (1, -1):
        x = side * (abs(W("upperarm_l").x) * .55 + .02); top = REST_BVH.ray_cast(Vector((x, W("clavicle_l").y - .02, W("head").z + .3)), Vector((0, 0, -1)), 1)[0]
        hit = cb.ray_cast(top + Vector((0, 0, .2)), Vector((0, 0, -1)), .3)[0] or top
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=.012, radius2=.012, depth=.004); dm = bpy.data.meshes.new("pin"); bm.to_mesh(dm); bm.free()
        dm.transform(Matrix.Translation(hit + Vector((0, -.01, .006))) @ Vector((0, -.3, 1)).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4())
        po = bpy.data.objects.new("pin", dm); sc.collection.objects.link(po); po.data.uv_layers.new(name="UVMap"); parts.append(po)
    cord = join(parts[:-2], "mikon_cord"); pins = join(parts[-2:], "mikon_pins")
    cw = {v.index: {ch_st.vertex_groups[g.group].name: g.weight for g in v.groups} for v in ch_st.data.vertices}
    def from_cloth(o):
        # each point takes the weights of the nearest chiton point
        Wt = []
        for v in o.data.vertices:
            loc, nrm, fi, d = cb.find_nearest(v.co); poly = ch_st.data.polygons[fi]
            j = min(poly.vertices, key=lambda i: (ch_st.data.vertices[i].co - loc).length); Wt.append(normalize(cw[j]))
        set_weights(o, Wt)
    from_cloth(cord); from_cloth(pins)
    garments += [finish(cord, "mikon_cord"), finish(pins, "mikon_pins")]
    # worn brown sandals: a sole under each foot, a strap round the ankle and one over the instep, cut from his own feet
    ft = {}
    for s_ in "lr": ft[s_] = (W("foot_" + s_), W("ball_" + s_))
    def sandal(i):
        g = VW[i]; fw = sum(x for k, x in g.items() if k.startswith(("foot_", "ball_", "calf_")))
        if fw < .5: return False
        p = body.data.vertices[i].co; side = "l" if p.x > 0 else "r"; ank, ball = ft[side]
        if p.z < .012: return True                                             # the sole
        if abs(p.z - (ank.z + .005)) < .011 and g.get("calf_" + side, 0) + g.get("foot_" + side, 0) > .5: return True   # round the ankle
        mid = ank.lerp(ball, .55); return abs((p - mid).dot((ball - ank).normalized())) < .011 and p.z < ank.z  # over the instep
    sa = body_part("mikon_sandals", sandal, .0022)
    garments.append(finish(sa, "mikon_sandals"))
    return garments

def preview(objs, tag, frame):
    sc.frame_set(frame)
    sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
    sc.render.resolution_x, sc.render.resolution_y = 520, 760
    cam = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.lens = 50
    for o in sc.objects:
        if o.type == "MESH": o.hide_render = not (o in objs or o is body or o is hair)
    body.color = (.85, .7, .62, 1)
    for o in objs: o.color = (.95, .65, .2, 1) if "veil" in o.name else (.95, .8, .3, 1) if ("straps" in o.name or "belt" in o.name) else (.55, .72, .74, 1) if ("drape" in o.name or "wing" in o.name) else (.95, .9, .78, 1)
    for t, pos in (("front", (0, -4.2, .9)), ("side", (4.2, 0, .9)), ("back", (0, 4.2, .9))):
        cam.location = pos; d = Vector((0, 0, .85)) - Vector(pos); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = "%s_%s_%s.png" % (PREVIEW, tag, t); bpy.ops.render.render(write_still=True)

garments = (thea_pin if WHO == "thea" and "drape_stand" in bpy.data.objects else {"thea": thea, "mikon": mikon}[WHO])()
for o in (REST, SIT): bpy.data.objects.remove(o)
if PREVIEW:
    stand = [o for o in garments if not o.name.endswith("_sit")]; sit = [o for o in garments if o.name.endswith("_sit") or not any(o.name.endswith(x) for x in ("chiton", "veil", "himation", "drape", "wing_l", "wing_r"))]
    preview(stand, "final_stand", 1); preview(sit, "final_sit", F_SIT)
sc.frame_set(1)
for o in sc.objects: o.select_set(False)
arm.select_set(True)
for o in garments: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_skins=True, export_animations=False, export_morph=False,
                          export_apply=False, export_yup=True, export_image_format="NONE")
log("EXPORTED", OUT, sum(tris(o) for o in garments), "triangles in all")
