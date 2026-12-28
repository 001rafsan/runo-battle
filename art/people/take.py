# Takes the Microsoft Rocketbox people (MIT) apart into plain arrays:
#   blender -b --factory-startup -P take.py
import bpy, os, json, numpy as np
from mathutils import Matrix, Quaternion
import os; HOME = os.path.expanduser('~').replace('\\', '/')
R = os.environ.get('RBX', HOME + '/.runo/ref/bt/rbx/'); OUT = os.environ.get('PPL', HOME + '/.runo/lab/bt/ppl/')
B = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{s} {n}' for s in 'LR' for n in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Thigh', 'Calf', 'Foot', 'Toe0')]
FING = [f'{s} Finger{i}{j}' for s in 'LR' for i in range(5) for j in ('', '1', '2')]
WHO = dict(Military_Male_01=('gunner', [9000, 2600]), Military_Male_04=('rifle', [9000, 2400]), Police_Male_01=('chief', [7600, 2400]), Male_Adult_18=('rusher', [6400, 2000]), Male_Adult_07=('hero', [7500]))


def load(f): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)


REST = None
for src, (name, lods) in WHO.items():
    load(R + f'{src}/{src}.fbx'); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); ob = next(o for o in bpy.data.objects if o.type == 'MESH'); W = arm.matrix_world; names = B + FING
    par = {b.name[6:]: (b.parent.name[6:] if b.parent else '') for b in arm.data.bones}; rest = {b.name[6:]: W @ b.matrix_local for b in arm.data.bones}; tail = {b.name[6:]: W @ b.tail_local for b in arm.data.bones}
    if REST is None: REST = {k: rest[k].to_quaternion() for k in B}
    d = dict(bones=np.array([rest[k].translation for k in names]), parent=np.array([names.index(par[k]) if par[k] in names else -1 for k in names]))
    for m in ob.modifiers: m.show_viewport = False
    for li, want in enumerate(lods + ([0] if name == 'hero' else [])):
        ob.data.calc_loop_triangles(); full = len(ob.data.loop_triangles); mod = ob.modifiers.new('d', 'DECIMATE'); mod.ratio = min(1, want / full) if want else 1
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); M = ob.matrix_world; n = len(me.loops); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); no = np.empty(n * 3); me.corner_normals.foreach_get('vector', no); uv = np.empty(n * 2); me.uv_layers.active.data.foreach_get('uv', uv); tl = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('material_index', tm)
        A = np.array(M); co = co.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]; no = no.reshape(-1, 3) @ np.linalg.inv(A[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; gi = [g.name[6:] for g in ob.vertex_groups]
        w = np.zeros((len(me.vertices), len(names)))
        for v in me.vertices:
            for g in v.groups:
                k = gi[g.group]
                while k not in names: k = par.get(k) or 'Pelvis'
                w[v.index, names.index(k)] += g.weight
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6); mi = np.zeros(n, int); mi[tl.reshape(-1, 3)] = tm[:, None]; key = np.round(np.concatenate([vi[:, None] * 1., np.round(no * 40), np.round(uv.reshape(-1, 2) * 4096), mi[:, None]], 1)).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); f = inv[tl].reshape(-1, 3)
        d.update({f'v{li}': co[vi[first]], f'n{li}': no[first], f'u{li}': uv.reshape(-1, 2)[first], f'm{li}': mi[first], f'w{li}': w[vi[first]], f'f{li}': f}); print('--', name, li, len(first), len(f), [m.name for m in me.materials]); ob.modifiers.remove(mod)
    if name == 'hero': # the arms alone, rounded once more, for the player's own view
        ob.data.calc_loop_triangles(); arm_i = [i for i, k in enumerate(names) if any(q in k for q in ('UpperArm', 'Forearm', 'Hand', 'Finger'))]; w0 = d['w1']; import bmesh; bm = bmesh.new(); bm.from_mesh(ob.data); dl = bm.verts.layers.deform.verify(); gi = [g.name[6:] for g in ob.vertex_groups]; ok = {v.index: sum(q for k, q in v[dl].items() if any(t in gi[k] for t in ('UpperArm', 'Forearm', 'Hand', 'Finger'))) > .45 for v in bm.verts}; bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(ok[v.index] for v in f.verts)], context='FACES'); bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=.7, angle_shape_threshold=.7, cmp_uvs=True, cmp_materials=True); bm.to_mesh(ob.data); bm.free(); mod = ob.modifiers.new('s', 'SUBSURF'); mod.levels = 1; mod.uv_smooth = 'PRESERVE_BOUNDARIES'
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); A = np.array(ob.matrix_world); n = len(me.loops); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); no = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', no); uv = np.empty(n * 2); me.uv_layers.active.data.foreach_get('uv', uv); tl = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tl); co = co.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]; no = no.reshape(-1, 3) @ np.linalg.inv(A[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; w = np.zeros((len(me.vertices), len(names)))
        for v in me.vertices:
            for g in v.groups:
                k = gi[g.group]
                while k not in names: k = par.get(k) or 'Pelvis'
                w[v.index, names.index(k)] += g.weight
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6); key = np.round(np.concatenate([vi[:, None] * 1., np.round(uv.reshape(-1, 2) * 8192)], 1)).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); d.update(av=co[vi[first]], an=no[vi[first]], au=uv.reshape(-1, 2)[first], aw=w[vi[first]], af=inv[tl].reshape(-1, 3)); print('-- arms', len(first), len(tl) // 3)
    np.savez(OUT + name + '.npz', **d); json.dump([m.name for m in ob.data.materials], open(OUT + name + '.json', 'w'))
# movements: how every bone is turned against the standing model, and where the hips are
CL = dict(idle=('idle_breathe_01', 1, 83, 5), look=('idle_look_around_01', 1, 140, 5), walk=('walk_fast_01', 1, 33, 2), stroll=('walk_neutral_01', 1, 37, 2), run=('run_neutral_01', 1, 23, 1), sprint=('run_fast_01', 1, 19, 1), limp=('run_injured', 1, 21, 1), crouch=('crouch_idle', 1, 90, 6)); clip = {}
for k, (f, a, b, st) in CL.items():
    load(R + f'anim/{f}.fbx'); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); sc = bpy.context.scene; q, pos = [], []
    for fr in list(range(a, b + 1, st)):
        sc.frame_set(fr); W = arm.matrix_world; row = []
        for n in B: p = arm.pose.bones['Bip01 ' + n]; row.append((W @ p.matrix).to_quaternion() @ REST[n].inverted())
        q.append([tuple(x) for x in row]); pos.append(tuple((W @ arm.pose.bones['Bip01 Pelvis'].matrix).translation))
    clip[k + '_q'] = np.array(q); clip[k + '_p'] = np.array(pos); clip[k + '_dt'] = st / 30; print('--', k, len(q), np.round(pos[0], 2), np.round(pos[-1], 2))
np.savez(OUT + 'clips.npz', names=np.array(B), **clip)
