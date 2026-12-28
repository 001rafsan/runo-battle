# Light for the square: Cycles bakes five kinds of light one after the other,
# into a picture for the large faces and at the corners of everything small.
import bpy, json, math, os
import numpy as np
from mathutils import Vector
import os; HOME = os.path.expanduser('~').replace('\\', '/')
WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/'); Q = float(os.environ.get('Q', '1'))
PX, PY, PS = (-22, 21), (-20, 32), 1.0  # probes for people and weapons
SIDES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def run(parts, res, SLOTS, OUT, G, SUN, h):
    say, MATS, SIZE = h['say'], h['MATS'], h['SIZE']; sc = bpy.context.scene; world = h['sky'](SUN, .8); L = h['lights'](OUT, SUN)
    (mo, *_), (co, V, N, F, ref) = res
    # a skin just above the small things, turned slightly inwards, takes the samples
    cen = V[F].mean(1); acc = np.zeros_like(V); cnt = np.zeros(len(V))
    for i in range(3): np.add.at(acc, F[:, i], cen); np.add.at(cnt, F[:, i], 1)
    mid = acc / np.maximum(cnt, 1)[:, None]; d = mid - V; far = np.linalg.norm(d, axis=1, keepdims=True); pull = np.minimum(.2, .06 / np.maximum(far, 1e-6)); skin = V + d * pull + N * .012
    gx, gy = np.arange(PX[0], PX[1] + .1, PS), np.arange(PY[0], PY[1] + .1, PS); pv, pn, pf = [], [], []
    for y in gy:
        for x in gx:
            z = 1.15 + G['ground'](x, y) + max(G['mound'](x, y), G['pave'](x, y))
            for s in SIDES:
                n = np.array(s, float); a = np.cross(n, (0, 0, 1) if abs(n[2]) < .5 else (1, 0, 0)); b = np.cross(n, a); i = len(pv); c = np.array((x, y, z)) + n * .1; pv += [c + a * .06, c + b * .06, c - a * .06 - b * .06]; pn += [n] * 3; pf.append((i, i + 1, i + 2))
    pv, pn, pf = np.array(pv), np.array(pn), np.array(pf); W = np.concatenate([skin, pv]); WN = np.concatenate([N, pn]); WF = np.concatenate([F, pf + len(V)])
    MATS['skin'] = m = bpy.data.materials.new('skin'); m.use_nodes = True; sk = h['mesh']('skin', W, WN, np.zeros((len(W), 2)), WF, np.zeros(len(WF)), ['skin'])
    for k in ('camera', 'diffuse', 'glossy', 'transmission', 'shadow'): setattr(sk, 'visible_' + k, False)
    at = sk.data.color_attributes.new('light', 'FLOAT_COLOR', 'POINT'); sk.data.color_attributes.active_color = at
    img = bpy.data.images.new('lm', SIZE, SIZE, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    for m in mo.data.materials: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
    bg = world.node_tree.nodes['Background'].inputs[1]; glow = MATS['glow'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; neon = MATS['neon'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; B = sc.render.bake; B.use_pass_color = False; B.margin = 3; B.margin_type = 'EXTEND'; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
    mo.data.uv_layers.active = mo.data.uv_layers['LM']
    def bake(tag, on, sky, gl, ne, direct, indirect, spp):
        for k, l in L.items():
            for o in l: o.hide_render = k not in on
        bg.default_value, glow.default_value, neon.default_value = sky, gl, ne; B.use_pass_direct, B.use_pass_indirect = direct, indirect; r = []
        for o, tgt, s in ((mo, 'IMAGE_TEXTURES', spp), (sk, 'VERTEX_COLORS', spp * 3)):
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; B.target = tgt; sc.cycles.samples = max(4, int(s * Q)); bpy.ops.object.bake(type='DIFFUSE', use_clear=True)
            if tgt[0] == 'I': a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a); r.append(a.reshape(SIZE, SIZE, 4)[..., :3].copy())
            else: a = np.empty(len(W) * 4, np.float32); at2 = sk.data.color_attributes['light']; at2.data.foreach_get('color', a); r.append(a.reshape(-1, 4)[:, :3].copy())
        say('baked', tag, [round(float(x.mean()), 4) for x in r], [round(float(np.percentile(x, 99.5)), 3) for x in r]); return r
    a = bake('sky', ('lamp',), .8, 3.0, 0, True, True, 160); b = bake('bounce', ('sun',), 0, 0, 0, False, True, 96); s = bake('sun', ('sun',), 0, 0, 0, True, False, 24); f = bake('fire', ('fire',), 0, 0, 0, True, True, 96); n = bake('neon', ('neon',), 0, 0, 26, True, True, 96)
    np.savez(WORK + 'light.npz', A=a[0] + b[0], S=s[0], F=f[0], N=n[0], vA=a[1] + b[1], vS=s[1], vF=f[1], vN=n[1], nv=len(V), grid=np.array([PX[0], PY[0], PS, len(gx), len(gy)]))
    # geometry
    np.savez(WORK + 'corner.npz', V=V, N=N, F=F); out = []
    for want, (o, V2, N2, F2, rf) in zip((1, 0), res):
        at = 0
        for k, ids in rf: p = parts[k]; out.append(dict(m=want, sec=p['sec'], lay=p['lay'], at=at, n=len(ids))); at += len(ids)
    arr = {}
    for i, (want, (o, V2, N2, F2, rf)) in enumerate(zip((1, 0), res)):
        arr[f'V{want}'], arr[f'N{want}'], arr[f'F{want}'] = V2, N2, F2; arr[f'U{want}'] = np.concatenate([parts[k]['uv'][ids] for k, ids in rf]); arr[f'W{want}'] = np.concatenate([parts[k]['w'][ids] for k, ids in rf]); arr[f'S{want}'] = np.concatenate([parts[k]['s'][ids] for k, ids in rf]); arr[f'L{want}'] = np.concatenate([parts[k]['lm'][ids] for k, ids in rf])
    np.savez(WORK + 'geo.npz', **arr); H = [[round(G['ground'](x, y) + max(G['mound'](x, y), G['pave'](x, y)), 3) for x in np.arange(-20, 20.01, .25)] for y in np.arange(-20, 22.01, .25)]
    json.dump(dict(parts=out, slots=SLOTS, out=OUT, sun=list(SUN), height=H), open(WORK + 'square.json', 'w')); say('saved')
