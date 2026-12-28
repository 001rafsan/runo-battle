# The whole square of Nilgonj. Run inside Blender:
#   blender -b --factory-startup -P square.py -- build|preview|bake
import bpy, sys, os, json, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kit import *
import kit, houses, props
from props import *
import os; HOME = os.path.expanduser('~').replace('\\', '/')
REF = os.environ.get('BT_REF', HOME + '/.runo/ref/bt/'); WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/')
rng = random.Random(11)
SUN = Vector((.2556, .8913, .3746)).normalized()
letters = json.load(open(WORK + 'art/letters.json'))
px = lambda x, y, w, h: (x / 2048, 1 - (y + h) / 2048, (x + w) / 2048, 1 - y / 2048)
SIGN = [px(i % 2 * 1024 + 4, 222 + (i >> 1) * 148 + 3, 1016, 140) for i in range(12)]
PIC = dict(board=px(4, 4, 2040, 210), poster0=px(2, 1124, 636, 804), poster1=px(646, 1124, 636, 804)); BILL = [px(1290 + i % 2 * 379 + 2, 1122 + (i >> 1) * 400 + 2, 372, 392) for i in range(4)]
OUT = dict(fires=[], lamps=[], bulbs=[], boxes=[], glows=[], spawns=[], cover=[], pickups=[])


def solid(x, y, w, d, h, r=0, mat='stone', z=0): OUT['boxes'].append([round(v, 3) for v in (x, y, w, d, h, r, z)] + [mat])


# --- ground: gentle hollows for puddles, a mound of rubble on the west side
MOUND = (-16.6, -4.6, 4.6, 2.3)


def mound(x, y):
    cx, cy, R, H = MOUND; r = math.hypot((x - cx) * .92, y - cy) / R
    return 0 if r >= 1 else max(0, H * (1 - r * r) ** 1.35 * (.45 + 1.1 * fbm(x * .55, y * .55, 3)) + .28 * (fbm(x * 1.9, y * 1.9, 6) - .5) * min(1, (1 - r) * 4))


def ground(x, y): return .07 * (fbm(x * .16 + 3, y * .16 + 8, 1) - .5) + .012 * (fbm(x * 1.1, y * 1.1, 5) - .5)


KERB = .14
def pave(x, y):
    """Pavement in front of the houses."""
    if abs(y) < 20 and x < -17.3 and not -2.6 < y < 4.6: return KERB
    if abs(y) < 20 and x > 17.3 and not -4.6 < y < 2.6: return KERB
    if y < -18.3 and abs(x) < 19: return KERB
    return 0


def base():
    g = Pen('ground', Matrix.Identity(4), 0)
    def slab(x0, y0, x1, y1, s=1.0, layer='ground', z=0):
        nx, ny = max(1, round((x1 - x0) / s)), max(1, round((y1 - y0) / s))
        g.sheet(layer, nx, ny, lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + ground(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v)), uv=lambda u, v: ((x0 + (x1 - x0) * u) / 2, (y0 + (y1 - y0) * v) / 2))
    slab(-17.3, -18.3, 17.3, 20.6, .9); slab(-42, -2.2, -17.3, 4.2, 1.4); slab(9, 20.6, 15, 58, 1.4); slab(-15, 20.6, -9, 46, 1.4); slab(17.3, -4.2, 32, 2.2, 1.4)
    slab(-19, -2.6, -17.3, -2.2, .85); 
    for x0, y0, x1, y1 in ((-19, 4.2, -17.3, 20), (-19, -20, -17.3, -2.6), (17.3, 2.2, 19, 20), (17.3, -20, 19, -4.2), (-17.3, -20, 17.3, -18.3)):
        slab(x0, y0, x1, y1, .85, 'pave', KERB)
        k = Pen('ground', Matrix.Identity(4), .3)
        if x1 - x0 < 3:
            x = x1 if x0 < 0 else x0; n = round((y1 - y0) / .9)
            for i in range(n): a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n; k.box('concrete', x - .09, a + .008, -.05, x + .09, b - .008, KERB + .025 + rng.uniform(-.008, .01), skip='u')
        else:
            n = round((x1 - x0) / .9)
            for i in range(n): a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; k.box('concrete', a + .008, y1 - .09, -.05, b - .008, y1 + .09, KERB + .025 + rng.uniform(-.008, .01), skip='u')
    for x, y0, y1 in ((-19, -2.6, -2.6), ): pass
    # the mound
    cx, cy, R, H = MOUND; m = Pen('ground', Matrix.Identity(4), .8)
    m.sheet('debris', 44, 44, lambda u, v: (cx + (u * 2 - 1) * R * 1.12, cy + (v * 2 - 1) * R * 1.05, mound(cx + (u * 2 - 1) * R * 1.12, cy + (v * 2 - 1) * R * 1.05) - .03 + .05 * (fbm(u * 22, v * 22, 9) - .5) * (1 if mound(cx + (u * 2 - 1) * R * 1.12, cy + (v * 2 - 1) * R * 1.05) > 0 else 0)))
    b = Pen('props1', Matrix.Identity(4), .8); scatter_bricks(b.at(cx, cy), 620, 4.7, rng, z=lambda x, y: mound(cx + x, cy + y))
    for i in range(46):
        a, r = rng.random() * TAU, rng.uniform(.3, 4.2); x, y = cx + r * math.cos(a), cy + r * math.sin(a); w, d = rng.uniform(.25, 1.0), rng.uniform(.2, .6)
        b.at(x, y, mound(x, y) + .03, rz=rng.random() * 6, rx=rng.uniform(-.5, .5), ry=rng.uniform(-.5, .5)).box(rng.choice(['blue', 'concrete', 'rawbrick', 'rawbrick']), -w / 2, -d / 2, -.08, w / 2, d / 2, .1)
    for i in range(11): x, y = cx + rng.uniform(-2.6, 2.6), cy + rng.uniform(-2.6, 2.6); a = rng.random() * TAU; L = rng.uniform(1.6, 3.0); b.beam('planks', (x, y, mound(x, y) - .1), (x + L * math.cos(a), y + L * math.sin(a), mound(x, y) + rng.uniform(.4, 1.3)), .14, .16)


def town():
    r = lambda s: random.Random(s)
    Y = dict(wall='yellow', trim='concrete', shutter='green', frame='peel', pil=True, base='yellow'); M = dict(wall='moss', trim='concrete', shutter='peel', frame='peel', arch=True, base='moss')
    B = dict(wall='blue', trim='concrete', shutter='shutter', frame='peel', pil=True, base='moss'); R = dict(wall='red', trim='concrete', shutter='green', frame='green', arch=True, pil=True, base='red'); K = dict(wall='pink', trim='concrete', shutter='green', frame='peel', arch=True, base='pink')
    H = houses.house; S = SIGN
    H(Pen('west', place(-19, 4, 0, math.pi / 2)), 16, Y, ['poDsp', 'wdwdw', 'wwdww'], [3.9, 3.7, 3.4], r(1), [S[0], S[1], S[2], S[3]], sides='')
    H(Pen('west', place(-19, -20, 0, math.pi / 2), .5), 18, B, ['sopsp.', 'dwdwxx', 'wdwdxx'], [3.8, 3.6, 3.4], r(2), [S[4], S[5], S[6], S[7]], sides='', broken=lambda x, z: x > 14.6 - (z - 4.5) * .75 + 1.1 * math.sin(z * 2.1) and z > 3.6)
    H(Pen('east', place(19, 20, 0, -math.pi / 2)), 18, M, ['soDps', 'wadaw'.replace('a', 'w'), 'wwdww', 'wwwww'], [3.8, 3.5, 3.3, 3.0], r(3), [S[8], S[9], S[10], S[11]], sides='r')
    H(Pen('east', place(19, -4, 0, -math.pi / 2)), 16, R, ['pDos', 'dwwd', 'wddw'], [4.0, 3.7, 3.5], r(4), [S[2], S[9], S[5]])
    H(Pen('south', place(19, -20, 0, math.pi)), 18, K, ['spDos', 'wdwdw', 'wwdww'], [3.9, 3.6, 3.4], r(5), [S[1], S[3], S[0], S[8]], sides='')
    H(Pen('south', place(1, -20, 0, math.pi)), 20, Y, ['osDpso', 'wdwwdw', 'dwwwwd', 'wwwwww'], [3.9, 3.5, 3.3, 3.0], r(6), [S[6], S[10], S[7], S[11]], sides='')
    # the gate house over the eastern passage
    g = Pen('east', place(19, 2, 0, -math.pi / 2), .5)
    houses.cell(g, 'moss', 0, 6, 0, 5.4, (.9, 5.1, 0, 2.5), depth=4.5, rise=2.0, reveal='rawbrick'); g.extrude('concrete', [(0, 5.2), (-.15, 5.26), (-.22, 5.4), (0, 5.5)], 0, 6)
    H(Pen('east', place(19, 2, 5.4, -math.pi / 2)), 6, M, ['ww', 'dd'], [3.4, 3.2], r(7), depth=5)
    H(Pen('far', place(31, 3, 0, -math.pi / 2)), 8, B, ['Dp', 'ww', 'ww'], [3.8, 3.5, 3.3], r(8), sides=''); 
    for y, a in ((2.2, 0), (-4.2, math.pi)): Pen('far', place(23.4 if a == 0 else 31, y, 0, a), .6).wall('rawbrick', 0, 0, 8, 5)
    # side streets
    H(Pen('far', place(-42, 4, 0, 0)), 23, R, ['spospD', 'wdwwdw', 'wwwwww'], [3.8, 3.6, 3.4], r(9), [S[3], S[5], S[8]], sides=''); H(Pen('far', place(-19, -2, 0, math.pi)), 23, M, ['psDsop', 'wwdwww', 'wdwwdw'], [3.8, 3.6, 3.4], r(10), [S[0], S[11], S[4]], sides=''); H(Pen('far', place(-42, -2.5, 0, math.pi / 2)), 7, K, ['sD', 'ww', 'dw'], [3.8, 3.6, 3.4], r(11), sides='')
    H(Pen('north', place(15, 20, 0, 0)), 5, K, ['p', 'w', 'd'], [3.9, 3.6, 3.4], r(12), sides=''); H(Pen('north', place(15, 46, 0, -math.pi / 2)), 26, K, ['spsDops', 'wwdwwdw', 'wdwwwww'], [3.9, 3.6, 3.4], r(13), [S[7], S[2], S[9]], sides='l')
    H(Pen('north', place(-20, 20, 0, 0)), 5, R, ['s', 'd', 'w'], [3.9, 3.7, 3.4], r(14), [S[10]], sides=''); H(Pen('north', place(-15, 20, 0, math.pi / 2)), 26, R, ['pDspsos', 'wdwwdww', 'wwwdwww'], [3.9, 3.7, 3.4], r(15), [S[6], S[1], S[8]], sides='r')
    H(Pen('north', place(9, 35, 0, math.pi / 2)), 11, Y, ['ps', 'ww', 'dw'], [3.8, 3.5, 3.3], r(16), sides='r'); H(Pen('north', place(-9, 46, 0, -math.pi / 2)), 11, B, ['sp', 'ww', 'wd'], [3.8, 3.5, 3.3], r(17), sides='l'); H(Pen('north', place(-15.5, 46, 0, 0)), 7, Y, ['Ds', 'wd', 'ww'], [3.8, 3.5, 3.3], r(18), sides='')
    bulbs = houses.cinema(Pen('cinema', place(0, 20), .55), letters, PIC, r(20)); OUT['bulbs'] += [(x, y + 20, z) for x, y, z in bulbs]
    # walls that hold the player in
    for q in ((-24, 12, 10, 16, 12), (-24, -11, 10, 18, 12), (24, 11, 10, 18, 12), (24, -12, 10, 16, 12), (0, -25, 60, 10, 12), (0, 28.2, 18, 15, 12), (-20, 33, 10, 26, 12), (20, 33, 10, 26, 12), (-31, 9, 24, 10, 12), (-31, -7, 24, 10, 12), (-47, 0, 10, 20, 12), (-12, 51, 10, 10, 12), (27, 7.2, 14, 10, 12), (27, -9.2, 14, 10, 12), (36, 0, 10, 14, 12)): solid(*q, mat='wall')
    for i in range(4): solid(0, 18.6 + i * .18 + .4, 11.2 - i * .2, 2.4 - i * .36, (i + 1) * .15, mat='stone')
    # bills pasted on the walls
    for k, (x, y, z, a, s) in enumerate(((-18.96, 5.2, 1.5, math.pi / 2, .8), (-18.96, 6.0, 1.45, math.pi / 2, .8), (18.96, -5.0, 1.5, -math.pi / 2, .8), (8.2, 19.94, 1.6, 0, .0), (-1.0, -19.95, 1.5, math.pi, .8), (.2, -19.95, 1.55, math.pi, .8))):
        if s: u0, v0, u1, v1 = BILL[k % 4]; Pen('signs', place(x, y, z, a + 0)).at(ry=rng.uniform(-.05, .05)).poly('signs', ((-.32, -.012, -.33), (.32, -.012, -.33), (.32, -.012, .33), (-.32, -.012, .33)), uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


LIB = {}
SLOTS = []


def lib(name, tris, only=None, tex=512, scale=1, skip=()):
    """Fetch a Poly Haven model once: arrays plus a slot in the shared picture pages."""
    key = name + str(only)
    if key in LIB: return LIB[key]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=REF + f'm/{name}/{name}.gltf'); new = [o for o in bpy.data.objects if o not in before]; objs = [o for o in new if o.type == 'MESH' and (not only or any(k in o.name for k in only)) and not any(k in o.name for k in skip)]
    total = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons); V, N, U, F, S = [], [], [], [], []; at = 0
    for o in objs:
        if total > tris * 1.1: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / total
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.loops); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); no = np.empty(n * 3); me.corner_normals.foreach_get('vector', no); uv = np.empty(n * 2); me.uv_layers[0].data.foreach_get('uv', uv); tl = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('material_index', tm)
        M = np.array(o.matrix_world); co = co.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3]; no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9; uv = uv.reshape(-1, 2)
        sl = np.zeros(n, int); tl = tl.reshape(-1, 3)
        for i, m in enumerate(me.materials):
            s = slot(name, m, tex); sl[tl[tm == i].ravel()] = s
        # weld equal corners
        k = np.round(np.concatenate([co * 2000, no * 60, uv * 4000, sl[:, None]], 1)).astype(np.int64); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        V.append(co[first] * scale); N.append(no[first]); U.append(uv[first]); S.append(sl[first]); F.append(inv[tl][:, ::-1 if np.linalg.det(M[:3, :3]) < 0 else 1] + at); at += len(first)
        e.to_mesh_clear()
    for o in new: bpy.data.objects.remove(o)
    r = LIB[key] = dict(v=np.concatenate(V), n=np.concatenate(N), uv=np.concatenate(U), s=np.concatenate(S), f=np.concatenate(F)); lo = r['v'].min(0); hi = r['v'].max(0); r['lo'], r['hi'] = lo, hi; print('lib', key, len(r['f']), np.round(hi - lo, 2), flush=True)
    return r


def slot(name, mat, tex):
    def img(sock):
        s = mat.node_tree.nodes.get('Principled BSDF').inputs[sock]; q = [l.from_node for l in s.links]
        while q:
            n = q.pop()
            if n.type == 'TEX_IMAGE': return bpy.path.abspath(n.image.filepath)
            q += [l.from_node for i in n.inputs for l in i.links]
    d = img('Base Color'); n = img('Normal'); a = img('Roughness'); key = (d, n, a)
    for i, s in enumerate(SLOTS):
        if s['key'] == key: return i
    SLOTS.append(dict(key=key, name=name, size=tex)); return len(SLOTS) - 1


def put(section, L, m, wear=.2, tint=0):
    """Copy a library model into a section; layer 'page' uses slot numbers."""
    b = kit.P.buf(section, 'page'); b.setdefault('s', []); i0 = len(b['v']); R = np.array(m.to_3x3()); s = abs(m.to_scale().x); t = np.array(m.translation)
    b['v'] += [tuple(p) for p in L['v'] @ R.T + t]; b['n'] += [tuple(p) for p in L['n'] @ R.T / s]; b['uv'] += [tuple(p) for p in L['uv']]; b['s'] += L['s'].tolist(); b['w'] += [wear] * len(L['v']); b['c'] += [(-1, 0, 0)] * len(L['v']); b['f'] += [tuple(q) for q in (L['f'] + i0).tolist()]


def dress():
    A, C = Pen('props0', Matrix.Identity(4), .3), Pen('props1', Matrix.Identity(4), .3); I = Matrix.Identity(4)
    side = lambda x: 'props0' if x < 0 else 'props1'
    def model(name, x, y, r=0, s=1, z=None, tris=900, h=None, mat='wood', rx=0, ry=0, body=True, only=None, tex=512, skip=()):
        L = lib(name, tris, only, tex, skip=skip); z0 = ground(x, y) + pave(x, y) if z is None else z
        m = place(x, y, z0, r) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(s, 4) @ Matrix.Translation(-Vector((*(L['lo'][:2] + L['hi'][:2]) / 2, L['lo'][2])))
        put(side(x), L, m); w, d, hh = (L['hi'] - L['lo']) * s
        if body: solid(x, y, w, d, hh, r, mat, z0 if z0 > .3 else 0)
        return hh
    # breastworks
    for x, y, r, L, n in ((-6.4, 2.6, .12, 4.2, 6), (6.6, 4.2, -.2, 4.0, 6), (.2, -6.6, .03, 3.5, 5), (-10.8, -8.6, 1.45, 3.0, 6), (12.0, -8.2, 1.7, 3.2, 6), (-1.0, 13.8, .0, 3.4, 5)):
        bagwall(Pen(side(x), place(x, y, ground(x, y) - .02, r), .4), L, n, rng); solid(x, y, L + .1, .8, n * .175 + .06, r, 'sand'); OUT['cover'].append([x, y, r, L])
    # boxes
    B = lambda *a, **k: model('wooden_crate_02', *a, tris=520, **k)
    h = B(-9.6, -1.0, .3, 1.35); B(-9.3, .55, .35, 1.3); B(-9.5, -.5, 1.8, 1.2, z=h + ground(-9.6, -1)); B(9.9, -1.8, 1.2, 1.35); B(10.9, -.7, 1.35, 1.3); h = B(4.0, -11.5, .5, 1.3); B(4.2, -11.4, .8, 1.1, z=h); B(-4.8, -12.6, -.4, 1.35); B(14.6, 9.2, .2, 1.35); B(-13.6, 14.6, 1.4, 1.35); h = B(-7.2, 16.6, .1, 1.3); B(7.4, 15.4, 1.5, 1.3)
    m1 = lambda *a, **k: model('wooden_crate_01', *a, tris=700, **k)
    m1(-8.3, -1.6, .9, 1.25); m1(11.2, -2.3, .4, 1.3); m1(3.0, -12.2, 1.7, 1.2); m1(-5.9, -11.8, .7, 1.2); m1(13.6, 8.2, 1.2, 1.2)
    model('wooden_military_crate', 8.6, -10.9, .5, 1.1, tris=1100); model('wooden_military_crate', -14.7, 6.4, 1.7, 1.1, tris=1100)
    for x, y in ((-13.7, 1.2), (13.2, 4.6), (2.9, 11.2)): model('barrel_stove', x, y, rng.random() * 6, 1.05, tris=1400, mat='metal'); OUT['fires'].append([x, y, .8 + ground(x, y), .55, 'barrel'])
    for x, y, r in ((-12.9, 1.9, 1), (12.4, 5.3, 2), (-3.2, -10.6, 2), (15.0, -10.3, 1), (14.4, -10.9, 0), (-15.2, 12.6, 0), (8.2, -4.6, 0)): model('barrel_03', x, y, r, 1.05, tris=700, mat='metal')
    model('barrel_03', -2.2, -10.2, .5, 1.05, tris=700, mat='metal', rx=math.pi / 2, z=.02)
    for x, y, r in ((10.6, 19.4, .1), (12.3, 19.7, -.05), (14.0, 19.3, .12), (-10.6, 19.6, 0), (-12.4, 19.3, .1), (-13.9, 19.8, -.1), (-18.2, -.6, 1.6), (-18.5, 2.3, 1.5), (18.2, -2.8, 1.5)): model('concrete_road_barrier_02', x, y, r, 1.0, tris=900, mat='stone')
    for x, y, r in ((-15.9, 11.2, 0), (15.9, 12.4, 0), (-15.9, -12.6, 0), (15.9, -5.6, 0), (-7.4, 18.0, 0), (7.4, 18.0, 0), (-6.4, -17.4, 0), (7.6, -17.4, 0)):
        model('street_lamp_01', x, y, r, 1.0, tris=1700, mat='metal', body=False); solid(x, y, .22, .22, 3.8, 0, 'metal'); OUT['lamps'].append([x, y, 3.42 + ground(x, y)])
    model('painted_wooden_bench', -16.4, 15.0, math.pi / 2, 1.2, tris=600); model('painted_wooden_bench', 16.3, 6.2, -math.pi / 2, 1.2, tris=600); model('painted_wooden_bench', -.9, -17.2, 2.7, 1.2, tris=600)
    for i, (x, y, r, rx) in enumerate(((3.6, 1.0, .4, 0), (-3.4, -3.6, 2, 1.57), (14.9, -2.7, 1, 0), (-15.8, -9.4, 2.2, 0), (-16.6, -8.8, .2, 0))): model('painted_wooden_chair_01', x, y, r, 1.0, tris=600, body=False, rx=rx, z=.03 if rx else None)
    model('hand_truck', 9.0, -3.4, 2.1, 1.0, tris=1400, body=False); model('utility_box_02', 17.9, 15.2, -math.pi / 2, 1.0, tris=700, mat='metal'); model('utility_box_02', -17.9, -18.2, math.pi / 2, 1.0, tris=700, mat='metal')
    for x, y, s in ((16.9, -16.2, 1.2), (17.5, -15.5, 1.05), (-17.4, 9.0, 1.2), (6.0, 18.6, 1.1), (-18.0, 17.7, 1.2)): model('trashbag', x, y, rng.random() * 6, s, tris=700, body=False, mat='sand')
    for x, y, z, rx in ((-6.0, 7.6, .07, 1.57), (9.4, 1.6, .07, 1.57), (9.6, 1.7, .22, 1.5), (-13.4, 15.9, .0, .2), (.9, -14.6, .07, 1.57)): model('old_tyre', x, y, rng.random() * 6, 1.05, z=z, rx=rx, tris=700, body=False)
    model('wooden_ladder', -17.6, 14.0, 1.4, 1.5, tris=700, body=False); model('metal_jerrycan', 9.2, -11.6, .4, 1, tris=700, body=False); model('metal_jerrycan', -12.2, 1.0, 1.4, 1, tris=700, body=False); model('wooden_bucket_01', -15.2, -9.9, 0, 1, tris=600, body=False); model('wooden_bucket_01', 4.9, -12.6, 0, 1, tris=600, body=False)
    model('wooden_stool_01', 15.2, -4.0, 0, 1, tris=500, body=False); model('wooden_stool_01', -14.7, -9.7, 0, 1, tris=500, body=False); model('ammo_box', 4.3, -12.9, 1.2, 1.5, tris=500, body=False); model('ammo_box', -6.7, 1.5, .3, 1.5, tris=500, body=False)
    # local things
    rickshaw(Pen('props0', place(-12.4, 9.0, .28, .7) @ Matrix.Translation((0, .1, 0)) @ Matrix.Rotation(1.38, 4, 'X')), rng); solid(-12.4, 9.0, 2.6, 1.5, 1.1, .7, 'metal')
    rickshaw(Pen('props1', place(16.2, -12.8, ground(16.2, -12.8), 1.9)), rng); solid(16.2, -12.8, 2.3, 1.0, 1.5, 1.9, 'metal'); rickshaw(Pen('props0', place(-16.2, -15.6, ground(-16.2, -15.6), 1.4)), rng); solid(-16.2, -15.6, 2.3, 1.0, 1.5, 1.4, 'metal')
    handcart(Pen('props1', place(3.2, 7.8, ground(3.2, 7.8), .5)), rng); solid(3.2, 7.8, 2.8, 1.25, .72, .5, 'wood'); handcart(Pen('props0', place(-1.8, -1.6, .55, 2.5) @ Matrix.Rotation(1.2, 4, 'X')), rng); solid(-1.8, -1.6, 2.7, .7, 1.25, 2.5, 'wood')
    stall(Pen('props1', place(15.6, -2.0 - 4.9 + 5.6, ground(15.6, -1.3), -math.pi / 2)), rng, SIGN[5]); solid(15.6, -1.3, 2.3, 1.3, 2.2, -math.pi / 2, 'wood'); stall(Pen('props0', place(-14.0, -11.4, ground(-14, -11.4), math.pi * .62)), rng, SIGN[9]); solid(-14.0, -11.4, 2.3, 1.3, 2.2, math.pi * .62, 'wood')
    fountain(Pen('props0', place(-2.6, 7.6, ground(-2.6, 7.6)), .5), rng); solid(-2.6, 7.6, 3.4, 2.6, .62, 0, 'stone'); solid(-2.6, 7.6, 2.6, 3.4, .62, 0, 'stone'); solid(-2.6, 7.6, .7, .7, 2.0, 0, 'stone')
    for x, y, r, a, b, c in ((8.4, 9.6, .4, 7, 5, 11), (6.9, 10.3, 1.9, 5, 4, 8), (-9.6, 12.2, .2, 6, 5, 10), (1.9, -3.4, 1.2, 5, 5, 9), (12.6, -14.6, .1, 6, 5, 11), (-8.8, -15.6, .3, 6, 4, 9)):
        bricks(Pen(side(x), place(x, y, ground(x, y), r)), a, b, c, rng); solid(x, y, a * .245, b * .12, c * .075, r, 'stone'); scatter_bricks(Pen(side(x), place(x, y, ground(x, y))), 14, 1.5, rng)
    for x, y in ((15.0, 15.4), (-11.0, 5.6)): bonfire(Pen(side(x), place(x, y, ground(x, y))), rng); OUT['fires'].append([x, y, .25, 1.15, 'bonfire']); solid(x, y, 1.5, 1.5, .55, 0, 'wood')
    for x, y, r in ((-17.2, 4.6, 0), (17.0, 3.4, 0), (-17.2, -16.8, 0), (17.0, -17.0, 0), (8.6, 21.0 - 1.6, 0)): pole(Pen(side(x), place(x, y, 0, r)), rng); solid(x, y, .28, .28, 6.8, 0, 'wood')
    W = Pen('wires', I)
    P0, P1, P2, P3, P4 = (-17.2, 4.6), (17.0, 3.4), (-17.2, -16.8), (17.0, -17.0), (8.6, 19.4)
    for a, b in ((P0, P1), (P0, P2), (P1, P3), (P1, P4), (P2, P3)):
        for k in range(4): wire(W, (a[0] + (k % 2 - .5) * .9, a[1] + .1 * k, 6.6 - .35 * (k // 2)), (b[0] + (k % 2 - .5) * .9, b[1], 6.6 - .35 * (k // 2)), rng.uniform(.5, 1.0))
    for a in ((P0, (-18.9, 9, 6.3)), (P0, (-18.9, 1.0, 6.4)), (P1, (18.9, 8, 7)), (P2, (-12, -19.8, 6.3)), (P3, (12, -19.8, 6.8)), (P1, (18.9, -6, 6.2))): wire(W, (*a[0], 6.4), a[1], .35)
    flags(W, (-5.8, 17.2, 4.5), (-15.9, 11.2, 3.9), 26, rng); flags(W, (5.8, 17.2, 4.5), (15.9, 12.4, 3.9), 26, rng); flags(W, (-15.9, -12.6, 3.9), (-6.4, -17.4, 3.9), 16, rng, .6); flags(W, (15.9, -5.6, 3.9), (15.9, 12.4, 3.9), 14, rng, .7, lamps=OUT['bulbs']); flags(W, (-18.8, 13.5, 6.2), (-6.5, 20.6, 7.6), 14, rng, 1.0, lamps=OUT['bulbs'])
    bus(Pen('north', place(-12.7, 25.6, ground(-12.7, 25.6) - .03, -1.42)), rng); solid(-12.7, 25.6, 7.4, 2.3, 2.7, -1.42, 'metal'); OUT['fires'].append([-12.9, 27.2, 1.0, .9, 'street'])
    for x, y, s in ((14.6, 17.4, 7.2), (-17.9, -10.4 + 17.6, 6.0)): deadtree(Pen(side(x), place(x, y, ground(x, y) + pave(x, y))), rng, s); solid(x, y, .4, .4, 4, 0, 'wood')
    # wreckage under everything: loose bricks and boards all over the square
    for _ in range(26): x, y = rng.uniform(-15, 15), rng.uniform(-16, 17); scatter_bricks(Pen(side(x), place(x, y, ground(x, y))), rng.randrange(2, 8), rng.uniform(.4, 1.3), rng)
    for _ in range(34): x, y = rng.uniform(-16, 16), rng.uniform(-17, 18); a = rng.random() * TAU; L = rng.uniform(.4, 1.3); z = ground(x, y) + .025; Pen(side(x), place(x, y, z, a)).box(rng.choice(['planks', 'peel', 'green']), 0, 0, -.01, L, rng.uniform(.06, .16), .022, turn=True)
    OUT['fires'] += [[-17.9, 15.8, 6.3, 1.0, 'window'], [18.0, 8.4, 7.4, 1.0, 'window'], [-7.0, 24.0, 9.4, 1.5, 'roof'], [-13.0, 33, .3, 1.6, 'street'], [13.8, 36, .3, 1.2, 'street'], [-33, 1.5, .3, 1.5, 'street']]
    OUT['spawns'] += [[12, 33, 'ne'], [-12, 34, 'nw'], [-31, 1, 'w'], [26, -1, 'e'], [0, 21.4, 'hall']]
    OUT['pickups'] += [[-7.6, -4.4, 'ammo'], [10.6, 1.4, 'ammo'], [-8.4, 10.6, 'ammo'], [1.8, 15.0, 'med'], [6.4, -14.6, 'med'], [-3.6, 4.2, 'gren'], [13.8, -6.0, 'gren']]


def pole(p, rng):
    p.lathe('planks', [(.13, 0), (.12, 3), (.095, 7.2), (.001, 7.22)], seg=9); 
    for z in (6.55, 6.2): p.beam('planks', (-.75, 0, z), (.75, 0, z), .09, .1)
    for z in (6.62, 6.27):
        for x in (-.6, -.3, .3, .6): p.at(x, 0, z).lathe('glass', [(.001, 0), (.03, 0), (.045, .04), (.03, .07), (.045, .1), (.001, .13)], seg=7)
    p.box('metal', -.2, -.32, 4.2, .2, -.12, 4.8); p.tube('dark', [(0, -.2, 4.8), (.1, -.18, 5.6), (.3, 0, 6.2)], .014, seg=4)


base(); town(); dress()
# --- report
tot = 0
for (s, l), b in sorted(kit.P.part.items()): tot += len(b['f'])
sec = {}
for (s, l), b in kit.P.part.items(): sec[s] = sec.get(s, 0) + len(b['f'])
print('TRIS', tot, sec, 'slots', len(SLOTS), 'boxes', len(OUT['boxes']), flush=True)
mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
import finish
finish.run(mode, kit.P, SLOTS, OUT, dict(ground=ground, mound=mound, pave=pave), SUN)
