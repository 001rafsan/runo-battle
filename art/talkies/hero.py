# The still behind the menu: the last guard, seen from behind, looking over the burning square.
#   blender -b --factory-startup -P square.py -- hero        (people alone, quickly:  blender -b --factory-startup -P hero.py)
import bpy, os, math, glob, random, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
import os; HOME = os.path.expanduser('~').replace('\\', '/')
RB = HOME + '/.runo/ref/bt/rbx/'; PH = HOME + '/.runo/ref/bt/m/'; WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/')


def tex(mat, sock, path, data=False, normal=False, strength=1.0, f=None):
    t = mat.node_tree; n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True); b = t.nodes['Principled BSDF']; out = n.outputs[0]
    if data: n.image.colorspace_settings.name = 'Non-Color'
    if normal: m = t.nodes.new('ShaderNodeNormalMap'); m.inputs[0].default_value = strength; t.links.new(n.outputs[0], m.inputs[1]); out = m.outputs[0]
    if f: out = f(t, out)
    t.links.new(out, b.inputs[sock]); return n


def person(src, anim, frame, at, turn, tint=None):
    before = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.fbx(filepath=RB + f'anim/{anim}.fbx'); act = next(a for a in bpy.data.actions if a not in acts); rig0 = [o for o in bpy.data.objects if o not in before]
    before2 = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=RB + f'{src}/{src}.fbx'); new = [o for o in bpy.data.objects if o not in before2]; arm = next(o for o in new if o.type == 'ARMATURE'); mesh = next(o for o in new if o.type == 'MESH'); src_arm = next(o for o in rig0 if o.type == 'ARMATURE')
    sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update(); P = {p.name: p.matrix.copy() for p in src_arm.pose.bones}; RS = {b.name: b.matrix_local.copy() for b in src_arm.data.bones}
    # every bone turned as in the recording, on this body's own lengths
    for p in arm.pose.bones:
        if p.name not in P: continue
        rest = arm.data.bones[p.name].matrix_local; m = P[p.name].to_quaternion().to_matrix().to_4x4(); m.translation = p.matrix.translation if p.parent else rest.translation + (P[p.name].translation - RS[p.name].translation); p.matrix = m; bpy.context.view_layer.update()
    for o in rig0: bpy.data.objects.remove(o)
    for o in new: o.animation_data_clear()
    root = arm
    while root.parent: root = root.parent
    root.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, 'Z') @ root.matrix_world
    for m in mesh.data.materials:
        m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); b = t.nodes.new('ShaderNodeBsdfPrincipled'); b.name = 'Principled BSDF'; t.links.new(b.outputs[0], o.inputs[0]); k = next((k for k in ('head', 'opacity', 'body') if k in m.name.lower()), 'body'); f = sorted(glob.glob(RB + f'{src}/*{k}*color*')); c = f[0]; b.inputs['Roughness'].default_value = .72; b.inputs['Specular IOR Level'].default_value = .3
        def shade(t, out, k=k):
            if tint and k == 'body': x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(out, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); return x.outputs[2]
            return out
        n = tex(m, 'Base Color', c, f=shade); g = sorted(glob.glob(RB + f'{src}/*{k}*normal*'))
        if g: tex(m, 'Normal', g[0], data=True, normal=True, strength=.9)
        if k == 'opacity': t.links.new(n.outputs[1], b.inputs['Alpha'])
    bpy.context.view_layer.update(); return arm, mesh


def bone(arm, n): return arm.matrix_world @ next(p for p in arm.pose.bones if p.name.endswith(n)).matrix


def model(name, M, scale=1, only=None):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=glob.glob(PH + name + '/*.gltf')[0]); new = [o for o in bpy.data.objects if o not in before]; drop = [o for o in new if only and o.name not in only]; [(new.remove(o), bpy.data.objects.remove(o)) for o in drop]; e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
    e.matrix_world = M @ Matrix.Scale(scale, 4); bpy.context.view_layer.update(); return e, [o for o in new if o.type == 'MESH']


def ribbon(name, pts, side, w, mat, thick=.004, n=60, folds=.012, seed=1):
    # a strip of cloth along a curve: pts centre line, side = direction of its width at each point
    r = random.Random(seed); P = [Vector(p) for p in pts]; S = [Vector(s) for s in side]
    def cr(L, t): i = min(int(t), len(L) - 2); f = t - i; a, b, c, d = L[max(i - 1, 0)], L[i], L[i + 1], L[min(i + 2, len(L) - 1)]; return .5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
    V, F, U = [], [], []; K = 18; ph = [r.uniform(0, 6) for _ in range(6)]; L = 0; last = None
    for i in range(n + 1):
        t = i / n * (len(P) - 1); c = cr(P, t); s = cr(S, t).normalized(); d = (cr(P, min(t + .02, len(P) - 1)) - cr(P, max(t - .02, 0))).normalized(); u = d.cross(s).normalized(); L += (c - last).length if last else 0; last = c; ww = w[0] + (w[1] - w[0]) * i / n if isinstance(w, tuple) else w
        for j in range(K + 1): a = j / K * 2 - 1; q = sum(math.sin(a * f + ph[k] + t * g) * h for k, (f, g, h) in enumerate(((4.5, .8, 1), (9, 1.7, .5), (17, 2.3, .25)))); V.append(c + s * a * ww / 2 * (1 - .06 * abs(q)) + u * folds * q); U.append((a * .5 + .5, L))
    for i in range(n):
        for j in range(K): k = i * (K + 1) + j; F.append((k, k + 1, k + K + 2, k + K + 1))
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); uv = m.uv_layers.new(); [setattr(uv.data[l.index], 'uv', (U[l.vertex_index][0] * (w[0] if isinstance(w, tuple) else w), U[l.vertex_index][1])) for l in m.loops]; m.materials.append(mat); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); [setattr(p, 'use_smooth', True) for p in m.polygons]; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; s.offset = 0; o.modifiers.new('u', 'SUBSURF').render_levels = 1; return o


def gamcha():
    # red cotton with cream lines both ways, woven: drawn here, thread by thread
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n; rng = np.random.default_rng(2); red, cream, dark = np.array((.52, .035, .03)), np.array((.78, .70, .58)), np.array((.10, .012, .02)); c = np.ones((n, n, 3)) * red
    for ax, v in ((0, x), (1, y)):
        for a, b, col, k in ((.0, .10, cream, .62), (.16, .19, cream, .7), (.24, .26, dark, .6), (.5, .60, cream, .62), (.66, .69, cream, .7), (.74, .76, dark, .6)): q = ((v > a) & (v < b))[..., None] * k; c = c * (1 - q) + col * q
    th = .88 + .12 * np.sin(x * 2 * math.pi * 170) * np.sin(y * 2 * math.pi * 170); c = np.clip(c * th[..., None] * (1 + rng.normal(0, .05, (n, n, 1))), 0, 1); im = bpy.data.images.new('gamcha', n, n); im.pixels[:] = np.dstack([c ** (1 / 2.2), np.ones((n, n, 1))]).astype(np.float32).ravel(); im.pack()
    m = bpy.data.materials.new('gamcha'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = im; mp = t.nodes.new('ShaderNodeMapping'); uv = t.nodes.new('ShaderNodeTexCoord'); mp.inputs['Scale'].default_value = (4.2, 4.2, 1); t.links.new(uv.outputs['UV'], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0]); t.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9; tr = t.nodes.new('ShaderNodeBsdfTranslucent'); t.links.new(i.outputs[0], tr.inputs[0]); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .30; t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], t.nodes['Material Output'].inputs[0]); return m


def plain(name, col, rough=.7): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m


def guard(at, turn):
    arm, mesh = person('Male_Adult_07', 'idle_breathe_01', 20, at, turn); G = gamcha(); R = Matrix.Rotation(turn, 3, 'Z'); back, right, up = R @ Vector((0, 1, 0)), R @ Vector((-1, 0, 0)), Vector((0, 0, 1)); nk = bone(arm, 'Neck').translation; hd = bone(arm, 'Head').translation; sp = bone(arm, 'Spine2').translation; print('-- neck', nk, 'head', hd, flush=True)
    # the cloth round the neck: a thick loose ring and two ends, one blown by the wind
    ring = []; side = []
    for i in range(15): a = i / 14 * 2 * math.pi * 1.06 - .5; ring.append(nk + right * math.cos(a) * .098 + back * (math.sin(a) * .098 - .005) + up * (.012 + .022 * math.sin(a) + .010 * math.sin(a * 3))); side.append((up * 1.0 + (right * math.cos(a) + back * math.sin(a)) * .55).normalized())
    ribbon('ring', ring, side, .125, G, folds=.013, seed=3); ring2 = [p + (p - nk).normalized() * .020 + up * -.028 for p in ring]; ribbon('ring2', ring2, side, .12, G, folds=.015, seed=8)
    s = nk + right * -.05 + back * .10; ribbon('tail', [s + up * .02, s + back * .06 + up * -.03 + right * -.05, s + back * .16 + up * -.05 + right * -.17, s + back * .24 + up * -.02 + right * -.32, s + back * .27 + up * -.06 + right * -.47, s + back * .33 + up * -.02 + right * -.60], [up, up + right * .2, up + back * .3, up + right * .3, up - back * .3, up], (.13, .20), G, folds=.022, seed=5, n=80)
    s = nk + right * .05 + back * .115; ribbon('tail2', [s + up * .02, s + up * -.08 + back * .02, s + up * -.20 + back * .022, s + up * -.33 + back * .012 + right * .02, s + up * -.42 + back * .03 + right * .01], [right, right, right + back * .2, right, right], (.10, .17), G, folds=.014, seed=6)
    # the rifle hangs across the back, muzzle over the left shoulder... its strap over the chest
    c = sp + back * .185 + up * .02; ax = (up * .86 + right * .50).normalized(); z = (back * .97 + up * .05).normalized(); y = z.cross(ax).normalized(); z = ax.cross(y); M = Matrix((ax, z, y)).transposed().to_4x4(); M.translation = c; g = 'bolt_action_rifle_7_62'; r, ms = model(g, M, only=(g, g + '_bolt_a', g + '_bolt_b', g + '_trigger'))
    bb = [o.matrix_world @ Vector(q) for o in ms for q in o.bound_box]; print('-- rifle', [round(min(p[i] for p in bb), 2) for i in range(3)], [round(max(p[i] for p in bb), 2) for i in range(3)], flush=True)
    st = plain('strap', (.10, .055, .025), .55); a, b = c + ax * -.36 + back * -.02, c + ax * .34 + back * -.02; ribbon('strap', [a, a + back * -.06 + right * -.05, sp + up * -.16 + right * -.17 + back * .03, sp + up * -.10 + right * -.16 + back * -.10], [up, up, up, up], .034, st, folds=0, thick=.004); top = Vector((nk.x, nk.y, nk.z)) + right * .135; ribbon('strap2', [c + ax * .10 + back * -.02, top + back * .10 + up * -.075, top + back * .02 + up * -.022, top + back * -.08 + up * -.07, top + back * -.13 + up * -.20], [right] * 5, .034, st, folds=0, thick=.004)
    for o in ms:
        for m in o.data.materials:
            for q in m.node_tree.nodes:
                if q.type == 'TEX_IMAGE' and q.image:
                    k = q.image.name.lower()
                    if 'diff' in k: q.image = bpy.data.images.load(WORK + 'hero/gund.png', check_existing=True)
                    elif 'nor' in k: q.image = bpy.data.images.load(WORK + 'hero/gunn.png', check_existing=True); q.image.colorspace_settings.name = 'Non-Color'
    return arm, mesh


def run(OUT, SUN, render, ground):
    # called by finish.py once the square stands: the guard alone, in the light of the square. What lies behind is the game's own picture (still.py)
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'VOLUME'): o.visible_camera = False
    guard((1.14, -16.3, ground(1.14, -16.3)), math.pi - .10)
    # the low sun comes over the roofs from the front and draws a line of light round him; a fire burns on his left
    def lamp(name, at, to, size, e, col): l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.color = col; l.size = size; o = bpy.data.objects.new(name, l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; bpy.context.scene.collection.objects.link(o)
    lamp('rim', (3.0, -12.6, 3.6), (1.1, -16.3, 1.45), .8, 420, (1, .66, .34)); lamp('glow', (-1.9, -14.0, 1.2), (1.1, -16.3, 1.3), 1.0, 150, (1, .42, .13)); lamp('back', (-1.6, -20.5, 2.6), (1.1, -16.3, 1.2), 2.0, 34, (.62, .74, 1))
    sc = bpy.context.scene; sc.render.film_transparent = True; w, h = map(int, os.environ.get('RES', '960x540').split('x')); c = Vector((.6, -19.4, 1.35)); a = math.radians(5.8); d = Vector((-math.sin(a), math.cos(a), math.tan(math.radians(4)))); render(WORK + 'hero/guard.png', c, c + d * 10, size=(w, h), spp=int(os.environ.get('SPP', '32')), lens=32, kind='PNG')


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .7, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5
    guard((0, 0, 0), math.pi); l = bpy.data.lights.new('s', 'SUN'); l.energy = 4; l.color = (1, .7, .4); o = bpy.data.objects.new('s', l); o.rotation_euler = (math.radians(-50), 0, math.radians(-20)); sc.collection.objects.link(o); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 50; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 640, 720
    for k, p in (('a', (.6, -2.3, 1.55)), ('b', (-1.6, -1.7, 1.6))): c.location = p; c.rotation_euler = (Vector((0, 0, 1.35)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = WORK + f'hero/{k}.png'; bpy.ops.render.render(write_still=True)
