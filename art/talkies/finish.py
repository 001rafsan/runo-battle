# Turns the drawn square into Blender objects: preview pictures, baked light, export.
import bpy, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix
from numpy.lib.stride_tricks import sliding_window_view
import kit
import os; HOME = os.path.expanduser('~').replace('\\', '/')
REF = os.environ.get('BT_REF', HOME + '/.runo/ref/bt/'); WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/')
TEX = dict(ground='herringbone_brick', pave='worn_brick_floor', moss='worn_mossy_plasterwall', pink='damaged_plaster', brick='red_brick_plaster_patch_02', yellow='yellow_plaster', blue='blue_plaster_weathered', red='red_plaster_weathered', rawbrick='broken_brick_wall', green='green_rough_planks', peel='wood_peeling_paint_weathered', planks='weathered_planks', tin='rusty_corrugated_iron', roller='rusted_shutter', debris='concrete_debris', sack='hessian_230', concrete='concrete_wall_008', shutter='wood_shutter')
SIZE = 2048
say = lambda *a: print('--', time.strftime('%H:%M:%S'), *a, flush=True)


def material(name, d=None, n=None, a=None, col=(.05, .05, .05), rough=.6, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Base Color'].default_value = (*col, 1)
    def im(p, data):
        i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(p, check_existing=True); i.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i
    if d: c = im(d, 0); t.links.new(c.outputs[0], b.inputs['Base Color'])
    if a: r = im(a, 1); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(r.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness'])
    if n: g = im(n, 1); q = t.nodes.new('ShaderNodeNormalMap'); q.uv_map = 'UVMap'; t.links.new(g.outputs[0], q.inputs['Color']); t.links.new(q.outputs[0], b.inputs['Normal'])
    if emit:
        if d: t.links.new(c.outputs[0], b.inputs['Emission Color'])
        else: b.inputs['Emission Color'].default_value = (*col, 1)
        b.inputs['Emission Strength'].default_value = emit
    m.use_backface_culling = False; return m


MATS = {}
def mats(slots):
    for l, t in TEX.items(): MATS[l] = material(l, *(REF + f't/{t}_{k}.jpg' for k in 'dna'))
    MATS['metal'] = material('metal', col=(.045, .04, .036), rough=.55); MATS['dark'] = material('dark', col=(.012, .011, .010), rough=.8); MATS['glass'] = material('glass', col=(.012, .016, .02), rough=.08)
    MATS['glow'] = material('glow', d=WORK + 'art/glow.png', emit=3.0); MATS['cloth'] = material('cloth', d=WORK + 'art/cloth.png', rough=.9); MATS['signs'] = material('signs', d=WORK + 'art/signs.png', rough=.7); MATS['neon'] = material('neon', col=(1, .16, .06), emit=26)
    for i, s in enumerate(slots): MATS[f'page{i}'] = material(f'page{i}', *s['key'])


def mesh(name, v, n, uv, f, mi, names, lm=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(f) * 3); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3, dtype=np.int32))
    for k in names: me.materials.append(MATS[k])
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv[f.ravel()].astype(np.float32).ravel())
    if lm is not None: w = me.uv_layers.new(name='LM'); w.data.foreach_set('uv', lm[f.ravel()].astype(np.float32).ravel())
    me.update(); me.shade_smooth(); me.normals_split_custom_set_from_vertices(n.astype(np.float32)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def gather(P):
    """Everything as arrays, split into light-mapped (M) and corner-lit (V) parts."""
    names = sorted({l for _, l in P.part if l != 'page'}); out = []
    for (sec, lay), b in sorted(P.part.items()):
        v, n, uv, f, w, c = (np.array(b[k], float) for k in ('v', 'n', 'uv', 'f', 'w', 'c')); f = f.astype(int)
        s = np.array(b['s']) if lay == 'page' else np.full(len(v), -1); out.append(dict(sec=sec, lay=lay, v=v, n=n, uv=uv, f=f, w=w, c=c, s=s))
    return out


def charts(parts, density):
    """Give every light-mapped triangle its place in one square picture."""
    polys = {}
    for k, p in enumerate(parts):
        ch = p['c'][:, 0].astype(int); on = np.where(ch[p['f'][:, 0]] >= 0)[0]; p['mapped'] = ch[p['f'][:, 0]] >= 0; p['lm'] = np.zeros((len(p['v']), 2))
        for t in on: polys.setdefault(ch[p['f'][t, 0]], []).append((k, t))
    rects = []
    for c, tl in polys.items():
        bb = []
        for k, t in tl: q = parts[k]['c'][parts[k]['f'][t], 1:]; bb.append((*q.min(0), *q.max(0)))
        bb = np.array(bb); group = np.arange(len(bb)); sheet = False
        # join boxes that touch
        order = np.argsort(bb[:, 0]); root = list(range(len(bb)))
        def find(i):
            while root[i] != i: root[i] = root[root[i]]; i = root[i]
            return i
        act = []
        for i in order:
            act = [j for j in act if bb[j, 2] >= bb[i, 0] - .03]
            for j in act:
                if bb[j, 1] <= bb[i, 3] + .03 and bb[j, 3] >= bb[i, 1] - .03: root[find(i)] = find(j)
            act.append(i)
        g = {}
        for i in range(len(bb)): g.setdefault(find(i), []).append(i)
        for ids in g.values():
            lo, hi = bb[ids, :2].min(0), bb[ids, 2:].max(0); k, t = tl[ids[0]]; p = parts[k]; z = p['v'][p['f'][t]][:, 2].mean(); up = p['n'][p['f'][t, 0]][2]; d = density(p['sec'], p['lay'], p['v'][p['f'][t]].mean(0), up)
            rects.append(dict(lo=lo, wh=hi - lo, d=d, tris=[tl[i] for i in ids]))
    scale = 1.4
    while True:
        for r in rects: r['px'] = np.maximum(np.ceil(r['wh'] * r['d'] * scale), 1).astype(int) + 5
        rects.sort(key=lambda r: (-max(r['px']), -min(r['px']))); line = np.zeros(SIZE, int); ok = True
        for r in rects:
            w, q = r['px']
            if w > SIZE: ok = False; break
            top = line.copy() if w == 1 else sliding_window_view(line, w).max(1); x = int(top.argmin()); y = int(top[x])
            if y + q > SIZE: ok = False; break
            r['at'] = (x, y); line[x:x + w] = y + q
        if ok: break
        scale *= .97
    say('charts', len(rects), 'scale', round(scale, 3), 'filled', round(sum(r['px'][0] * r['px'][1] for r in rects) / SIZE ** 2, 3))
    for r in rects:
        k0 = np.array(r['at']) + 2.5
        for k, t in r['tris']: p = parts[k]; i = p['f'][t]; p['lm'][i] = (k0 + (p['c'][i, 1:] - r['lo']) / np.maximum(r['wh'], 1e-6) * (r['px'] - 5)) / SIZE


def objects(parts):
    """The two visible objects."""
    res = []
    for want in (True, False):
        V, N, U, F, L, MI, names = [], [], [], [], [], [], []; at = 0; ref = []
        for k, p in enumerate(parts):
            f = p['f'][p['mapped'] == want]
            if not len(f): continue
            ids = np.unique(f); new = np.full(len(p['v']), -1); new[ids] = np.arange(len(ids)); V.append(p['v'][ids]); N.append(p['n'][ids]); U.append(p['uv'][ids]); L.append(p['lm'][ids]); F.append(new[f] + at); at += len(ids); ref.append((k, ids))
            if p['lay'] == 'page':
                s = p['s'][f[:, 0]]; m = np.zeros(len(f), int)
                for q in np.unique(s):
                    if f'page{q}' not in names: names.append(f'page{q}')
                    m[s == q] = names.index(f'page{q}')
                MI.append(m)
            else:
                if p['lay'] not in names: names.append(p['lay'])
                MI.append(np.full(len(f), names.index(p['lay'])))
        V, N, U, F, L, MI = map(np.concatenate, (V, N, U, F, L, MI)); o = mesh('mapped' if want else 'corner', V, N, U, F, MI, names, L if want else None); res.append((o, V, N, F, ref)); say(o.name, 'verts', len(V), 'tris', len(F))
    return res


def sky(SUN, strength=.55):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(WORK + 'art/sky.hdr'); mp = t.nodes.new('ShaderNodeMapping'); tc = t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); mp.inputs['Rotation'].default_value[2] = float(os.environ.get('SKYROT', '0')); t.links.new(e.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = strength; return w


def lights(OUT, SUN, on=('sun', 'fire', 'lamp')):
    made = {}
    def add(kind, typ, loc, energy, col, size):
        l = bpy.data.lights.new(kind, typ); l.energy = energy; l.color = col; o = bpy.data.objects.new(kind, l); o.location = loc; bpy.context.scene.collection.objects.link(o)
        if typ == 'SUN': l.angle = size
        else: l.shadow_soft_size = size
        made.setdefault(kind, []).append(o); return o
    s = add('sun', 'SUN', (0, 0, 20), 9.0, (1, .66, .34), math.radians(1.2)); s.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
    for x, y, z, r, k in OUT['fires']: add('fire', 'POINT', (x, y, z + .55 * r + .25), 420 * r * r * (2.2 if k in ('street', 'roof', 'window') else 1), (1, .42, .12), .28 * r)
    for x, y, z in OUT['lamps']: add('lamp', 'POINT', (x, y, z + .02), 95, (1, .74, .42), .09)
    for x in range(-4, 5, 2): add('lamp', 'POINT', (x, 18.2, 3.55), 60, (1, .72, .38), .12)
    for x, y in ((-3, 23), (3, 23), (0, 22)): add('lamp', 'POINT', (x, y, 3.8), 110, (1, .75, .45), .2)
    for x in (-3.6, -1.2, 1.2, 3.6): add('neon', 'POINT', (x, 17.2, 5.6), 75, (1, .2, .08), .5)
    return made


def render(path, cam, look, size=(960, 540), spp=48, lens=22, kind='JPEG'):
    sc = bpy.context.scene; c = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    if c.name not in sc.collection.objects: sc.collection.objects.link(c)
    c.data.lens = lens; c.location = cam; c.rotation_euler = (Vector(look) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = size; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = float(os.environ.get('EXPO', '0')); sc.render.image_settings.file_format = kind; sc.render.image_settings.color_mode = 'RGB' if kind == 'JPEG' else 'RGBA'; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def setup():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.use_adaptive_sampling = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 10


DENS = dict(ground=26, cinema=20, west=16, east=16, south=16, north=10, far=7, wires=4)
def density(sec, lay, c, up):
    if up > .7 and c[2] > 4.6 or up < -.7 and c[2] > 8: return 2
    d = DENS.get(sec, 14)
    if sec == 'ground' and (abs(c[0]) > 20 or c[1] > 21): return 12
    if sec in ('west', 'east', 'south') and c[2] > 7.5: return 10
    if sec == 'north' and c[1] > 34: return 6
    return d


def run(mode, P, SLOTS, OUT, G, SUN):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    mats(SLOTS); parts = gather(P); charts(parts, density); setup(); res = objects(parts)
    if mode == 'preview':
        sky(SUN); lights(OUT, SUN); shots = dict(w=((-8, 4, 1.7), (-19, 12, 6)), x=((-6, -6, 1.7), (-19, -8, 5)), a=((0, -16.5, 1.65), (.6, 10, 3.0)), b=((9, -13, 1.65), (-14, 4, 3.4)), c=((-9, 12, 1.65), (10, -14, 3)), d=((0, 6, 1.65), (0, 22, 4.2)), n=((-7, 14, 1.65), (-14, 30, 2.6)), t=((0, -38, 40), (0, 4, 0)))
        for k in os.environ.get('SHOTS', 'a').split(','): render(WORK + f'p_{k}.jpg', *shots[k], size=tuple(map(int, os.environ.get('RES', '960x540').split('x'))), spp=int(os.environ.get('SPP', '40')), lens=20 if k != 't' else 30); say('shot', k)
    if mode == 'hero':
        sky(SUN); lights(OUT, SUN); import hero; hero.run(OUT, SUN, render, lambda x, y: G['ground'](x, y))
    if mode == 'bake':
        import bake; bake.run(parts, res, SLOTS, OUT, G, SUN, dict(sky=sky, lights=lights, say=say, MATS=MATS, mesh=mesh, SIZE=SIZE))
