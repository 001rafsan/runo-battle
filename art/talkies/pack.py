# Packs the baked square for the web:  python pack.py fill | world | tex
import sys, os, json, gzip, numpy as np
from PIL import Image
import os; HOME = os.path.expanduser('~').replace('\\', '/')
WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/'); REF = HOME + '/.runo/ref/bt/'; TO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/np/'); os.makedirs(TO + 't', exist_ok=True)
SIZE = 2048; SUN_E = 9.0 / np.pi
PBR = ['ground', 'pave', 'moss', 'pink', 'brick', 'yellow', 'blue', 'red', 'rawbrick', 'green', 'peel', 'planks', 'tin', 'roller', 'debris', 'sack', 'concrete', 'shutter']; MAT = PBR + ['page0', 'page1', 'page2', 'page3', 'page4', 'glow', 'cloth', 'metal', 'dark', 'glass', 'neon', 'signs']
FILE = dict(ground='herringbone_brick', pave='worn_brick_floor', moss='worn_mossy_plasterwall', pink='damaged_plaster', brick='red_brick_plaster_patch_02', yellow='yellow_plaster', blue='blue_plaster_weathered', red='red_plaster_weathered', rawbrick='broken_brick_wall', green='green_rough_planks', peel='wood_peeling_paint_weathered', planks='weathered_planks', tin='rusty_corrugated_iron', roller='rusted_shutter', debris='concrete_debris', sack='hessian_230', concrete='concrete_wall_008', shutter='wood_shutter')


def fill():
    """Spread the light of every chart into the gaps, so that cleaning sees no black."""
    import cv2
    g, z = np.load(WORK + 'geo.npz'), np.load(WORK + 'light.npz'); m = np.zeros((SIZE, SIZE), np.uint8); t = g['L1'][g['F1']] * SIZE - .5
    cv2.fillPoly(m, [np.round(q * 16).astype(np.int32) for q in t], 1, shift=4) if False else [cv2.fillConvexPoly(m, np.round(q * 16).astype(np.int32), 1, shift=4) for q in t]
    big = lambda a: np.maximum(a, 0).astype(np.float32); A, S, F, N = big(z['A']), big(z['S'])[..., 0], big(z['F'])[..., 0], big(z['N'])[..., 0]; out = {}
    for k, a in dict(A=A, S=S, F=F, N=N).items():
        w = (m > 0).astype(np.float32); b = a * (w[..., None] if a.ndim == 3 else w)
        # push-pull: coarser and coarser averages behind the holes
        def pull(b, w):
            if b.shape[0] <= 4: return b / np.maximum(w, 1e-6)[(...,) + (None,) * (b.ndim - 2)]
            h = b.shape[0] // 2; d = b.reshape(h, 2, h, 2, *b.shape[2:]).sum((1, 3)); e = w.reshape(h, 2, h, 2).sum((1, 3)); s = np.minimum(1, 1 / np.maximum(e, 1e-6)); low = pull(d * s[(...,) + (None,) * (b.ndim - 2)], e * s); up = cv2.resize(low, (h * 2, h * 2), interpolation=cv2.INTER_LINEAR); W = w[(...,) + (None,) * (b.ndim - 2)]; return b + up * (1 - np.minimum(W, 1))
        out[k] = pull(b, w).astype(np.float32); print(k, a.mean(), out[k].mean(), out[k].max())
    np.savez(WORK + 'fill.npz', **out); np.save(WORK + 'mask.npy', m)


enc = lambda a, top: np.clip(np.sqrt(np.maximum(a, 0) / top) * 255 + .5, 0, 255).astype(np.uint8)
TOP = dict(A=4.0, F=6.0, N=4.0)


def world():
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    g, z, c, J = np.load(WORK + 'geo.npz'), np.load(WORK + 'light.npz'), np.load(WORK + 'clean.npz'), json.load(open(WORK + 'square.json')); sun = np.array(J['sun']); nv = int(z['nv']); secs = {}
    order = ['ground', 'props0', 'props1', 'cinema', 'neon', 'west', 'east', 'south', 'north', 'far', 'signs', 'wires']
    for m in (1, 0):
        F = g[f'F{m}']; lo = F.min(1)
        for p in J['parts']:
            if p['m'] != m: continue
            a, b = p['at'], p['at'] + p['n']; f = F[(lo >= a) & (lo < b)] - a; V, N, U, W, S, L = (g[f'{k}{m}'][a:b] for k in 'VNUWSL'); n = len(V); lay = p['lay']; U = U.copy()
            mid = np.full(n, MAT.index('page0') + 0 if lay == 'page' else MAT.index(lay))
            if lay == 'page': mid = mid + S // 4; q = S % 4; pad = 6 / 1024; U = U % 1.00001 if (U.min() < -.01 or U.max() > 1.01) else U; U = np.stack([(q % 2 + pad * 2 + np.clip(U[:, 0], 0, 1) * (1 - pad * 4)) / 2, (q // 2 + pad * 2 + np.clip(U[:, 1], 0, 1) * (1 - pad * 4)) / 2], 1)
            elif lay in ('ground', 'pave', 'debris') and p['sec'] == 'ground': U[:] = 15.99 # marks: laid out from its place
            else:
                e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]]); k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
                mn = np.full((k, 2), 1e9); np.minimum.at(mn, lab, U); U = U - np.floor(mn)[lab]
                if U.max() > 16: print('wide', p['sec'], lay, U.max())
            if m: l0 = np.stack([np.round(np.clip(L[:, i], 0, 1) * 65535).astype(np.uint16) for i in (0, 1)], 1); L0 = np.stack([l0[:, 0] & 255, l0[:, 0] >> 8, l0[:, 1] & 255, l0[:, 1] >> 8], 1).astype(np.uint8); L1 = np.zeros((n, 4), np.uint8)
            else:
                at = slice(a, b); cos = np.clip(N @ sun, 0, 1); vis = np.where(cos > .02, z['vS'][at, 0] / SUN_E / np.maximum(cos, .06), 0); L0 = np.concatenate([enc(z['vA'][at], TOP['A']), np.clip(vis * 255, 0, 255).astype(np.uint8)[:, None]], 1); L1 = np.stack([enc(z['vF'][at, 0], TOP['F']), enc(z['vN'][at, 0], TOP['N']), np.zeros(n, np.uint8), np.full(n, 255, np.uint8)], 1)
            secs.setdefault(p['sec'], []).append((V, N, U, W, mid, L0, L1, f))
    st = {k: [] for k in ('pos', 'nor', 'uv', 'l0', 'l1', 'idx')}; info = []; at = i0 = 0
    for s in order:
        v0, q0 = at, i0; bb = [np.full(3, 1e9), np.full(3, -1e9)]
        for V, N, U, W, mid, L0, L1, f in secs[s]:
            T = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); M = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1); bb = [np.minimum(bb[0], T.min(0)), np.maximum(bb[1], T.max(0))]
            st['pos'].append(np.concatenate([np.round(T * 512), mid[:, None]], 1).astype(np.int16)); st['nor'].append(np.round(np.concatenate([M, np.clip(W, 0, 1)[:, None]], 1) * 127).astype(np.int8)); st['uv'].append(np.round(np.clip(U, 0, 15.99) * 4096).astype(np.uint16)); st['l0'].append(L0); st['l1'].append(L1); st['idx'].append((f + at).astype(np.int32).ravel()); at += len(V); i0 += f.size
        info.append(dict(n=s, i=q0, c=i0 - q0, lo=bb[0].round(2).tolist(), hi=bb[1].round(2).tolist()))
    st = {k: np.concatenate(v) for k, v in st.items()}; blob = []
    # planes of byte-wise differences pack far better than the plain numbers
    for k in ('pos', 'nor', 'uv', 'l0', 'l1', 'idx'):
        a = st[k].reshape(len(st[k]), -1)
        for i in range(a.shape[1]):
            d = np.diff(a[:, i].astype(np.int64), prepend=0)
            if a.dtype.itemsize == 1: blob.append((d & 255).astype(np.uint8).tobytes())
            else: d = (d << 1) ^ (d >> 63); blob += [((d >> (8 * b)) & 255).astype(np.uint8).tobytes() for b in range(4 if k == 'idx' else 3)]
    P = {k: z['v' + k][nv:].reshape(-1, 3, 3).mean(1) for k in 'ASFN'}; X = np.concatenate([enc(P['A'], TOP['A']), np.clip(P['S'][:, :1] / SUN_E * 255, 0, 255).astype(np.uint8), enc(P['F'][:, :1], TOP['F']), enc(P['N'][:, :1], TOP['N'])], 1); blob.append(X.tobytes()); Hm = np.array(J['height']); blob.append(np.round(Hm * 1000).astype(np.int16).tobytes())
    head = json.dumps(dict(v=at, i=i0, sec=info, mat=MAT, top=TOP, grid=z['grid'].tolist(), hm=[Hm.shape[1], Hm.shape[0]], sun=J['sun'], out=J['out']), separators=(',', ':')).encode(); raw = len(head).to_bytes(4, 'little') + head + b''.join(blob); open(TO + 'world.bin', 'wb').write(gzip.compress(raw, 9)); print('verts', at, 'tris', i0 // 3, 'raw', len(raw) >> 10, 'KB packed', os.path.getsize(TO + 'world.bin') >> 10, 'KB')
    # light pictures
    n1 = g['N1']; cosmap = np.zeros((SIZE, SIZE), np.float32); import cv2
    cs = np.clip(n1 @ sun, 0, 1); t = g['L1'][g['F1']] * SIZE - .5
    for q, k in zip(t, g['F1'][:, 0]): cv2.fillConvexPoly(cosmap, np.round(q * 16).astype(np.int32), float(cs[k]), shift=4, lineType=8)
    cosmap = np.maximum(cosmap, cv2.dilate(cosmap, np.ones((7, 7)))) if False else np.where(np.load(WORK + 'mask.npy') > 0, cosmap, cv2.dilate(cosmap, np.ones((7, 7)))); vis = np.where(cosmap > .02, c['S'] / SUN_E / np.maximum(cosmap, .06), 0)
    A = enc(c['A'], TOP['A']); B = np.stack([np.clip(vis * 255, 0, 255).astype(np.uint8), enc(c['F'], TOP['F']), enc(c['N'], TOP['N'])], -1)
    for n, im in (('la', A), ('lb', B)): im = Image.fromarray(im[::-1]); im.save(TO + n + '.avif', quality=82, subsampling='4:4:4', speed=4); im.resize((1024, 1024), Image.BOX).save(TO + n + '_s.avif', quality=80, subsampling='4:4:4', speed=4); print(n, os.path.getsize(TO + n + '.avif') >> 10, os.path.getsize(TO + n + '_s.avif') >> 10)


def tex():
    J = json.load(open(WORK + 'square.json')); op = lambda p, s: Image.open(p).convert('RGB').resize((s, s), Image.LANCZOS); lin = lambda a: (a / 255.) ** 2.2; tot = 0
    def save(i, col, nrm):
        nonlocal tot
        for tag, s1, s2, q in (('', 1024, 512, 62), ('_s', 512, 256, 58)): Image.fromarray(col).resize((s1, s1), Image.LANCZOS).save(TO + f't/{i}d{tag}.avif', quality=q, speed=4); Image.fromarray(nrm).resize((s2, s2), Image.BOX).save(TO + f't/{i}n{tag}.avif', quality=q + 8, subsampling='4:4:4', speed=4); tot += os.path.getsize(TO + f't/{i}d{tag}.avif') + os.path.getsize(TO + f't/{i}n{tag}.avif') if not tag else 0
    def pair(d, n, a, s): D, N, A = (np.array(op(p, s)).astype(np.float32) if p else None for p in (d, n, a)); D = D if D is not None else np.full((s, s, 3), 128.); A = A if A is not None else np.full((s, s, 3), 200.); N = N if N is not None else np.full((s, s, 3), 128.); ao = .35 + .65 * A[..., :1] / 255; col = np.clip((lin(D) * ao) ** (1 / 2.2) * 255, 0, 255).astype(np.uint8); nr = np.concatenate([N[..., :2], A[..., 1:2]], -1).astype(np.uint8); return col, nr
    for i, m in enumerate(PBR): f = REF + f't/{FILE[m]}_'; save(i, *pair(f + 'd.jpg', f + 'n.jpg', f + 'a.jpg', 1024))
    for k in range(5):
        C, N = np.zeros((1024, 1024, 3), np.uint8), np.full((1024, 1024, 3), (128, 128, 200), np.uint8)
        for q in range(4):
            if k * 4 + q >= len(J['slots']): continue
            c, n = pair(*J['slots'][k * 4 + q]['key'], 512); y, x = (1 - q // 2) * 512, q % 2 * 512; C[y:y + 512, x:x + 512] = c; N[y:y + 512, x:x + 512] = n
        save(18 + k, C, N)
    flat = np.full((1024, 1024, 3), (128, 128, 210), np.uint8)
    for k, n in ((23, 'glow'), (24, 'cloth')): save(k, np.array(op(WORK + f'art/{n}.png', 1024)), flat)
    s = Image.open(WORK + 'art/signs.png').convert('RGB'); s.save(TO + 't/signs.avif', quality=66, speed=4); s.resize((1024, 1024), Image.LANCZOS).save(TO + 't/signs_s.avif', quality=62, speed=4); h = Image.open(REF + 't/herringbone_brick_h.jpg').convert('L').resize((1024, 1024), Image.LANCZOS); h.save(TO + 't/gh.avif', quality=60, speed=4); h.resize((512, 512)).save(TO + 't/gh_s.avif', quality=60, speed=4); print('pictures', tot >> 10, 'KB', 'phone', sum(os.path.getsize(TO + 't/' + f) for f in os.listdir(TO + 't') if '_s.' in f) >> 10)


for a in sys.argv[1:]: dict(fill=fill, world=world, tex=tex)[a]()
