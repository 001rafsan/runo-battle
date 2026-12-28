# Takes weapons and boxes from Poly Haven models (CC0):  blender -b --factory-startup -P arms.py
import bpy, os, glob, numpy as np
import os; HOME = os.path.expanduser('~').replace('\\', '/')
R = os.environ.get('BT_REF', HOME + '/.runo/ref/bt/') + 'm/'; OUT = os.environ.get('PPL', HOME + '/.runo/lab/bt/ppl/')
G = 'bolt_action_rifle_7_62'; d = {}
# name: file, objects, triangles, move to origin
WANT = dict(gun=(G, [G], 0), bolta=(G, [G + '_bolt_a'], 0), boltb=(G, [G + '_bolt_b'], 0), trig=(G, [G + '_trigger'], 0), round=(G, [G + '_bullet_54mm'], 300), npcgun=(G, [G, G + '_bolt_a', G + '_bolt_b'], 1100), machete=('machete', ['machete'], 700), pistol=('service_pistol', ['service_pistol_pistol_a', 'service_pistol_slide_a'], 900), grenade=('stick_grenade', ['stick_grenade'], 1500), ammo=('ammo_box', ['ammo_box', 'ammo_box_handle', 'ammo_box_latch'], 1300), med=('medical_box', ['medical_box', 'medical_box_handle', 'medical_box_latch', 'medical_box_lid'], 1500))
for k, (f, obs, want) in WANT.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glob.glob(R + f + '/*.gltf')[0]); V, N, U, F = [], [], [], []; at = 0; L = [bpy.data.objects[o] for o in obs]; tot = 0
    for o in L: o.data.calc_loop_triangles(); tot += len(o.data.loop_triangles)
    for o in L:
        if want and tot > want: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = want / tot
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); n = len(me.loops); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); no = np.empty(n * 3); me.corner_normals.foreach_get('vector', no); uv = np.empty(n * 2); me.uv_layers.active.data.foreach_get('uv', uv); tl = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tl); A = np.array(o.matrix_world); co = co.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]; no = no.reshape(-1, 3) @ np.linalg.inv(A[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; uv = uv.reshape(-1, 2)
        key = np.round(np.concatenate([vi[:, None] * 1., no * 50, uv * 8192], 1)).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); V.append(co[vi[first]]); N.append(no[first]); U.append(uv[first]); F.append(inv[tl].reshape(-1, 3) + at); at += len(first)
        d[k + '_o'] = np.array(o.matrix_world.translation)
    d[k + '_v'], d[k + '_n'], d[k + '_u'], d[k + '_f'] = map(np.concatenate, (V, N, U, F)); print('--', k, at, len(d[k + '_f']))
np.savez(OUT + 'arms.npz', **d)
